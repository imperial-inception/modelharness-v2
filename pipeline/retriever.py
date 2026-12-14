"""ModelHarness v2 — Layer 1 Purpose-Built 3-Store Hybrid RAG Retriever.

Strictly obeys Architectural Guardrail #10:
- Used ONLY in Layer 1 to ground structured Pydantic IntentBundle extraction.
- NEVER indexes raw OMG SysML v2 grammar PDFs.
- Indexes strictly 3 purpose-built stores:
    Store 1: Canonical System Glossary & Library Catalog (`domain_glossary.yaml` + `AvionicsLibrary.sysml`)
    Store 2: Dynamic Active Model Context Index (parsed via `sysml-sdk` from baseline `.sysml` + earlier batch bundles)
    Store 3: Approved Few-Shot Extraction Bank (`extraction_examples.yaml`)
- Uses zero-dependency `rank-bm25` by default; automatically upgrades to hybrid
  BM25 + ChromaDB MMR (Reciprocal Rank Fusion) when `EMBEDDING_MODEL` is configured and reachable.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Sequence

import yaml
from rank_bm25 import BM25Okapi
from sysml import MetadataDefinition

from core.parser_adapter import DEFAULT_LIBRARIES_DIR, _safe_getattr, load_sysml_model
from core.schemas import EntityClaim, IntentBundle, InterfaceFlowClaim, SlotBundleClaim

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack

DEFAULT_GLOSSARY_PATH = DEFAULT_LIBRARIES_DIR / "domain_glossary.yaml"
DEFAULT_LIBRARY_PATH = DEFAULT_LIBRARIES_DIR / "AvionicsLibrary.sysml"
DEFAULT_EXAMPLES_PATH = DEFAULT_LIBRARIES_DIR / "extraction_examples.yaml"


@dataclass(frozen=True)
class RAGDocument:
    citation_id: str  # e.g., "glossary:FMC", "library:ARINC664Port", "model:AlertPort", "example:EX-01"
    store: str  # "glossary" | "active_model" | "examples"
    title: str
    content: str
    search_text: str


@dataclass(frozen=True)
class RetrievalResult:
    query: str
    mode: str  # "bm25" | "hybrid_rrf"
    documents: tuple[RAGDocument, ...]
    rag_citations: tuple[str, ...]
    prompt_context: str


def _tokenize(text: str) -> list[str]:
    # Split camelCase & PascalCase tokens too so "FailureAlert" matches "failure alert"
    expanded = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return re.findall(r"[a-z0-9_]+", expanded.lower())


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _mmr_rerank(
    query_vec: list[float],
    candidates: list[tuple[RAGDocument, list[float]]],
    top_k: int,
    lambda_mult: float = 0.7,
) -> list[RAGDocument]:
    """Maximal Marginal Relevance reranking over dense candidate embeddings."""
    if not candidates or top_k <= 0:
        return []
    selected: list[tuple[RAGDocument, list[float]]] = []
    remaining = list(candidates)
    while remaining and len(selected) < top_k:
        best_idx = 0
        best_score = float("-inf")
        for idx, (doc, vec) in enumerate(remaining):
            rel = _cosine_similarity(query_vec, vec)
            if not selected:
                score = rel
            else:
                max_sim = max(_cosine_similarity(vec, s_vec) for _, s_vec in selected)
                score = lambda_mult * rel - (1.0 - lambda_mult) * max_sim
            if score > best_score:
                best_score = score
                best_idx = idx
        selected.append(remaining.pop(best_idx))
    return [doc for doc, _ in selected]


def _default_embed_fn(model_name: str, base_url: str, provider: str, api_key: str) -> Callable[[list[str]], list[list[float]]] | None:
    """Create a callable embedding function if an embedding model is configured and reachable."""
    if not model_name.strip():
        return None
    if provider == "ollama":
        try:
            import ollama

            client = ollama.Client(host=base_url) if base_url else ollama

            def _embed_ollama(texts: list[str]) -> list[list[float]]:
                resp = client.embed(model=model_name, input=texts)
                vecs = resp.get("embeddings") if isinstance(resp, dict) else getattr(resp, "embeddings", None)
                if not vecs:
                    raise RuntimeError("Empty embeddings returned from Ollama")
                return [list(map(float, v)) for v in vecs]

            # Quick probe to verify embedding weights are pulled & reachable
            _embed_ollama(["probe"])
            return _embed_ollama
        except Exception:
            return None

    if provider == "openai_compat" and base_url:
        try:
            from openai import OpenAI

            client = OpenAI(base_url=base_url, api_key=api_key or "not-needed")

            def _embed_openai(texts: list[str]) -> list[list[float]]:
                resp = client.embeddings.create(model=model_name, input=texts)
                return [list(map(float, item.embedding)) for item in resp.data]

            _embed_openai(["probe"])
            return _embed_openai
        except Exception:
            return None

    return None


class ThreeStoreRetriever:
    """Purpose-built 3-Store RAG Retriever for Layer 1 Extraction."""

    def __init__(
        self,
        *,
        glossary_path: Path = DEFAULT_GLOSSARY_PATH,
        library_path: Path = DEFAULT_LIBRARY_PATH,
        examples_path: Path = DEFAULT_EXAMPLES_PATH,
        pack: GovernancePack | None = None,
        active_model_path: str | Path | None = None,
        embedding_model: str | None = None,
        llm_provider: str | None = None,
        llm_base_url: str | None = None,
        llm_api_key: str | None = None,
        embed_fn: Callable[[list[str]], list[list[float]]] | None = None,
    ) -> None:
        self._store1_docs: list[RAGDocument] = []
        self._store2_docs: list[RAGDocument] = []
        self._store3_docs: list[RAGDocument] = []
        self._seen_store2_ids: set[str] = set()
        self.pack = pack

        eff_glossary = pack.glossary_path if pack is not None else glossary_path
        eff_examples = pack.examples_path if pack is not None else examples_path
        eff_lib_paths = pack.all_library_files if pack is not None else (library_path,)

        self._load_store1(eff_glossary, eff_lib_paths)
        self._load_store3(eff_examples)
        if active_model_path is not None:
            self.index_active_sysml_model(active_model_path)

        # Configure optional hybrid BM25 + ChromaDB MMR when embedding model is available
        emb_model = (embedding_model if embedding_model is not None else os.getenv("EMBEDDING_MODEL", "")).strip()
        prov = (llm_provider or os.getenv("LLM_PROVIDER", "ollama")).strip().lower()
        base_url = (llm_base_url or os.getenv("LLM_BASE_URL", "http://localhost:11434")).strip()
        api_key = (llm_api_key or os.getenv("LLM_API_KEY", "")).strip()

        self._embed_fn = embed_fn or _default_embed_fn(emb_model, base_url, prov, api_key)
        self._hybrid_enabled = self._embed_fn is not None

    @classmethod
    def from_pack(
        cls,
        pack: GovernancePack,
        *,
        active_model_path: str | Path | None = None,
        embedding_model: str | None = None,
        embed_fn: Callable[[list[str]], list[list[float]]] | None = None,
    ) -> ThreeStoreRetriever:
        return cls(
            pack=pack,
            active_model_path=active_model_path,
            embedding_model=embedding_model,
            embed_fn=embed_fn,
        )

    def store1_2_digest(self) -> str:
        """Compute deterministic SHA-256 digest of Store 1 + Store 2 context for cache invalidation (`SA-4`)."""
        items = sorted((d.citation_id, d.content) for d in [*self._store1_docs, *self._store2_docs])
        canonical = json.dumps(items, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @property
    def mode(self) -> str:
        return "hybrid_rrf" if self._hybrid_enabled else "bm25"

    @property
    def all_documents(self) -> list[RAGDocument]:
        return [*self._store1_docs, *self._store2_docs, *self._store3_docs]

    def _load_store1(self, glossary_path: Path, library_paths: Sequence[Path]) -> None:
        """Store 1: Canonical System Glossary & Pack Library Catalog (Part/Port/Item/Metadata Defs)."""
        seen_lib_ids: set[str] = set()
        if glossary_path.exists():
            data = yaml.safe_load(glossary_path.read_text(encoding="utf-8")) or {}
            for ent in data.get("entities", []):
                cid = str(ent["canonical_id"])
                aliases = ", ".join(ent.get("aliases", []))
                role = ent.get("role", "internal")
                lib_type_short = str(ent.get("library_type", "LRU")).split("::")[-1].strip()
                desc = ent.get("description", "")
                content = (
                    f"Canonical ID: {cid} | Role: {role} | LibraryType: {lib_type_short} | "
                    f"Aliases: [{aliases}] | {desc}"
                )
                self._store1_docs.append(
                    RAGDocument(
                        citation_id=f"glossary:{cid}",
                        store="glossary",
                        title=cid,
                        content=content,
                        search_text=f"{cid} {ent.get('full_name', '')} {aliases} {role} {lib_type_short} {desc}",
                    )
                )

        existing_libs = [p for p in library_paths if p.exists()]
        for idx, lib_path in enumerate(existing_libs):
            prior_libs = existing_libs[:idx]
            with load_sysml_model(
                lib_path,
                extra_library_files=prior_libs,
                include_workspace_libraries=True,
            ) as loaded_lib:
                pkg_label = lib_path.stem
                for part in loaded_lib.parts:
                    if not part.is_definition or not part.name:
                        continue
                    cid = f"library:{part.name}"
                    if cid in seen_lib_ids:
                        continue
                    seen_lib_ids.add(cid)
                    content = (
                        f"Library PartDef {pkg_label}::{part.name} "
                        f"(supertypes: {list(part.direct_supertypes or part.supertype_names)})"
                    )
                    self._store1_docs.append(
                        RAGDocument(
                            citation_id=cid,
                            store="glossary",
                            title=part.name,
                            content=content,
                            search_text=f"{pkg_label} {part.name} {' '.join(part.supertype_names)}",
                        )
                    )

                for pdef in loaded_lib.port_defs:
                    if not pdef.name:
                        continue
                    cid = f"library:{pdef.name}"
                    if cid in seen_lib_ids:
                        continue
                    seen_lib_ids.add(cid)
                    self._store1_docs.append(
                        RAGDocument(
                            citation_id=cid,
                            store="glossary",
                            title=pdef.name,
                            content=f"Library PortDef {pkg_label}::{pdef.name} (supertypes: {list(pdef.direct_supertypes)})",
                            search_text=f"{pkg_label} {pdef.name} port {' '.join(pdef.direct_supertypes)}",
                        )
                    )

                for idef in loaded_lib.item_defs:
                    if not idef.name:
                        continue
                    cid = f"library:{idef.name}"
                    if cid in seen_lib_ids:
                        continue
                    seen_lib_ids.add(cid)
                    self._store1_docs.append(
                        RAGDocument(
                            citation_id=cid,
                            store="glossary",
                            title=idef.name,
                            content=f"Library ItemDef {pkg_label}::{idef.name} (supertypes: {list(idef.direct_supertypes)})",
                            search_text=f"{pkg_label} {idef.name} item {' '.join(idef.direct_supertypes)}",
                        )
                    )

                if loaded_lib.model is not None:
                    for el in loaded_lib.model.all():
                        if isinstance(el, MetadataDefinition):
                            mname = str(_safe_getattr(el, "declaredName") or "")
                            if not mname or pkg_label not in str(_safe_getattr(el, "qualifiedName") or ""):
                                continue
                            cid = f"library:{mname}"
                            if cid in seen_lib_ids:
                                continue
                            seen_lib_ids.add(cid)
                            short = str(_safe_getattr(el, "declaredShortName") or "")
                            self._store1_docs.append(
                                RAGDocument(
                                    citation_id=cid,
                                    store="glossary",
                                    title=mname,
                                    content=f"Library MetadataDef {pkg_label}::{mname}" + (f" (<{short}>)" if short else ""),
                                    search_text=f"{pkg_label} {mname} {short} metadata stereotype",
                                )
                            )

    def _load_store3(self, examples_path: Path) -> None:
        """Store 3: Approved Few-Shot Extraction Bank."""
        if not examples_path.exists():
            return
        data = yaml.safe_load(examples_path.read_text(encoding="utf-8")) or {}
        for ex in data.get("examples", []):
            ex_id = str(ex["id"])
            req_text = str(ex["requirement"])
            claims_json = json.dumps(ex.get("claims", []), separators=(",", ":"))
            content = (
                f"Example {ex_id} ({ex.get('category', '')}, {ex.get('dal', '')}, {ex.get('verification_method', '')}):\n"
                f"Requirement: {req_text}\n"
                f"Expected Claims JSON: {claims_json}"
            )
            claim_terms: list[str] = []
            for cl in ex.get("claims", []):
                for field in ("name", "source_entity", "target_entity", "payload", "verb", "metric", "method"):
                    val = cl.get(field)
                    if val:
                        claim_terms.append(str(val))
            self._store3_docs.append(
                RAGDocument(
                    citation_id=f"example:{ex_id}",
                    store="examples",
                    title=ex_id,
                    content=content,
                    search_text=f"{ex_id} {ex.get('category', '')} {ex.get('dal', '')} {req_text} {' '.join(claim_terms)}",
                )
            )

    def index_active_sysml_model(self, sysml_path: str | Path) -> int:
        """Store 2: Dynamically index existing `.sysml` baseline via sysml-sdk (zero regex)."""
        extra_libs = self.pack.all_library_files if self.pack is not None else None
        with load_sysml_model(sysml_path, extra_library_files=extra_libs) as loaded:
            added = 0
            for part in loaded.parts:
                cid = f"model:{part.name}"
                if not part.name or cid in self._seen_store2_ids:
                    continue
                self._seen_store2_ids.add(cid)
                role = "external" if part.is_external else ("soi" if part.is_soi else "internal")
                content = (
                    f"Active Model Part '{part.name}' ({part.qualified_name}) | Role: {role} | "
                    f"Types: {list(part.type_names or part.supertype_names)}"
                )
                self._store2_docs.append(
                    RAGDocument(
                        citation_id=cid,
                        store="active_model",
                        title=part.name,
                        content=content,
                        search_text=f"{part.name} {part.qualified_name} {role} {' '.join(part.type_names)} {' '.join(part.supertype_names)}",
                    )
                )
                added += 1

            for port in loaded.ports:
                cid = f"model:{port.base_port_def_name or port.name}"
                if cid in self._seen_store2_ids:
                    continue
                self._seen_store2_ids.add(cid)
                item_desc = ", ".join(f"{i.name}:{','.join(i.item_type_names)}" for i in port.items)
                content = f"Active Model Port '{port.base_port_def_name}' (items: {item_desc})"
                self._store2_docs.append(
                    RAGDocument(
                        citation_id=cid,
                        store="active_model",
                        title=port.base_port_def_name or port.name,
                        content=content,
                        search_text=f"{port.name} {port.base_port_def_name or ''} {item_desc}",
                    )
                )
                added += 1
        return added

    def add_active_bundle(self, bundle: IntentBundle) -> int:
        """Store 2: Dynamically register entities/payloads from earlier requirements in the batch."""
        added = 0
        for claim in bundle.claims:
            if isinstance(claim, EntityClaim):
                cid = f"model:{claim.name}"
                if cid not in self._seen_store2_ids:
                    self._seen_store2_ids.add(cid)
                    self._store2_docs.append(
                        RAGDocument(
                            citation_id=cid,
                            store="active_model",
                            title=claim.name,
                            content=f"Batch Model Entity '{claim.name}' (role={claim.role}, lib={claim.library_type}, from {bundle.req_id})",
                            search_text=f"{claim.name} {claim.role} {claim.library_type} {bundle.req_id}",
                        )
                    )
                    added += 1
            elif isinstance(claim, InterfaceFlowClaim):
                cid = f"model:{claim.payload}"
                if cid not in self._seen_store2_ids:
                    self._seen_store2_ids.add(cid)
                    self._store2_docs.append(
                        RAGDocument(
                            citation_id=cid,
                            store="active_model",
                            title=claim.payload,
                            content=(
                                f"Batch Model Flow '{claim.flow_id}' payload '{claim.payload}' "
                                f"({claim.source_entity} -> {claim.target_entity}, {claim.dal}, from {bundle.req_id})"
                            ),
                            search_text=f"{claim.flow_id} {claim.payload} {claim.source_entity} {claim.target_entity} {claim.dal}",
                        )
                    )
                    added += 1
            elif isinstance(claim, SlotBundleClaim):
                for sa in claim.slots:
                    if sa.slot_id in ("subject_actor", "actor") and sa.value.strip():
                        cid = f"model:{sa.value.strip()}"
                        if cid not in self._seen_store2_ids:
                            self._seen_store2_ids.add(cid)
                            self._store2_docs.append(
                                RAGDocument(
                                    citation_id=cid,
                                    store="active_model",
                                    title=sa.value.strip(),
                                    content=f"Batch Slot Actor '{sa.value.strip()}' (from {bundle.req_id})",
                                    search_text=f"{sa.value.strip()} {bundle.req_id}",
                                )
                            )
                            added += 1
        return added

    def _bm25_rank(self, docs: list[RAGDocument], query: str, top_k: int) -> list[RAGDocument]:
        if not docs or top_k <= 0:
            return []
        tokenized_corpus = [_tokenize(d.search_text) for d in docs]
        query_tokens = _tokenize(query)
        if not query_tokens:
            return docs[:top_k]
        bm25 = BM25Okapi(tokenized_corpus)
        scores = bm25.get_scores(query_tokens)
        ranked_indices = sorted(range(len(docs)), key=lambda i: (-float(scores[i]), docs[i].citation_id))
        # Prefer positive matches; fall back to deterministic top entries if all scores <= 0
        positive = [docs[i] for i in ranked_indices if float(scores[i]) > 0.0]
        if positive:
            return positive[:top_k]
        return [docs[i] for i in ranked_indices[:top_k]]

    def _hybrid_rank(self, docs: list[RAGDocument], query: str, top_k: int) -> list[RAGDocument]:
        """Hybrid BM25 + ChromaDB MMR fused via Reciprocal Rank Fusion (RRF)."""
        bm25_ranked = self._bm25_rank(docs, query, top_k=min(len(docs), top_k * 3))
        if not self._hybrid_enabled or self._embed_fn is None or len(docs) <= 1:
            return bm25_ranked[:top_k]

        try:
            import chromadb

            texts = [d.search_text for d in docs]
            vectors = self._embed_fn([query, *texts])
            query_vec = vectors[0]
            doc_vecs = vectors[1:]

            client = chromadb.Client()
            col_name = f"mh_rag_{abs(hash((docs[0].store, len(docs)))) % 1000000}"
            try:
                client.delete_collection(col_name)
            except Exception:
                pass
            col = client.create_collection(name=col_name, metadata={"hnsw:space": "cosine"})
            col.add(
                ids=[d.citation_id for d in docs],
                documents=texts,
                embeddings=doc_vecs,
            )
            n_fetch = min(len(docs), max(top_k * 3, 6))
            res = col.query(query_embeddings=[query_vec], n_results=n_fetch)
            id_to_doc = {d.citation_id: (d, doc_vecs[i]) for i, d in enumerate(docs)}
            dense_candidates = [id_to_doc[cid] for cid in res["ids"][0] if cid in id_to_doc]
            mmr_ranked = _mmr_rerank(query_vec, dense_candidates, top_k=min(len(dense_candidates), top_k * 2))

            # Reciprocal Rank Fusion (k = 60)
            rrf_k = 60.0
            rrf_scores: dict[str, float] = {}
            doc_by_id = {d.citation_id: d for d in docs}
            for rank, d in enumerate(bm25_ranked, start=1):
                rrf_scores[d.citation_id] = rrf_scores.get(d.citation_id, 0.0) + 1.0 / (rrf_k + rank)
            for rank, d in enumerate(mmr_ranked, start=1):
                rrf_scores[d.citation_id] = rrf_scores.get(d.citation_id, 0.0) + 1.0 / (rrf_k + rank)

            fused_ids = sorted(rrf_scores, key=lambda cid: (-rrf_scores[cid], cid))
            return [doc_by_id[cid] for cid in fused_ids[:top_k]]
        except Exception:
            # Graceful fallback to zero-dependency BM25 (never crashes)
            return bm25_ranked[:top_k]

    def retrieve(
        self,
        query: str,
        *,
        k_glossary: int = 5,
        k_model: int = 4,
        k_examples: int = 3,
    ) -> RetrievalResult:
        """Retrieve grounded snippets from all 3 stores and return formatted context + citations."""
        ranker = self._hybrid_rank if self._hybrid_enabled else self._bm25_rank
        s1 = ranker(self._store1_docs, query, k_glossary)
        s2 = ranker(self._store2_docs, query, k_model) if self._store2_docs else []
        s3 = ranker(self._store3_docs, query, k_examples)

        selected = [*s1, *s2, *s3]
        citations = tuple(d.citation_id for d in selected)

        sections: list[str] = []
        if s1:
            sections.append(
                "### Store 1: Canonical Glossary & Library Catalog\n"
                + "\n".join(f"- [{d.citation_id}] {d.content}" for d in s1)
            )
        if s2:
            sections.append(
                "### Store 2: Active Model Context\n"
                + "\n".join(f"- [{d.citation_id}] {d.content}" for d in s2)
            )
        if s3:
            sections.append(
                "### Store 3: Approved Few-Shot Extraction Examples\n"
                + "\n".join(f"- [{d.citation_id}] {d.content}" for d in s3)
            )

        return RetrievalResult(
            query=query,
            mode=self.mode,
            documents=tuple(selected),
            rag_citations=citations,
            prompt_context="\n\n".join(sections),
        )
