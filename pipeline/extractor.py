"""ModelHarness v2.1 — Layer 1 Bounded Structured Intent Extractor (`MH-SYS-07`).

Converts Layer 0 PASS `QualityScreeningResult` records into strict frozen `IntentBundle`s
grounded by the 3-Store RAG retriever (`pipeline/retriever.py`) and cached in SQLite WAL
(`pipeline/extraction_cache.py`).
- Synthesizes per-pack constrained JSON schemas dynamically via `pydantic.create_model`.
- Runs deterministic post-decode `verify_slot_grounding()` flagging any ungrounded slot token.
- NEVER emits `.sysml` syntax; refuses to process QUARANTINE rows.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Literal, Sequence

from pydantic import BaseModel, ConfigDict, Field, create_model

from core.parser_adapter import compute_requirement_hash
from core.schemas import (
    BehaviorStateClaim,
    ConstraintClaim,
    DALLevel,
    EntityClaim,
    EntityMetricAssignment,
    IntentBundle,
    InterfaceFlowClaim,
    QualitativeSpecClaim,
    QualityScreeningResult,
    SlotAssignment,
    SlotBundleClaim,
    SourceSpan,
    VerificationClaim,
    VerificationMethod,
)
from pipeline.extraction_cache import ExtractionCache, compute_extraction_cache_key
from pipeline.llm_adapter import DualProviderLLMAdapter
from pipeline.retriever import ThreeStoreRetriever

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack

SYSTEM_PROMPT = """You are Layer 1 of ModelHarness — a strict Systems Engineering structured-JSON extractor.
RULES (NON-NEGOTIABLE):
1. Return ONLY valid JSON matching the provided JSON schema. NEVER emit SysML v2 code (`package`, `part def`, `port def`, `satisfy`, etc.).
2. Extract ALL entities, directed interface flows, states/actions, quantitative constraints, anatomy slots, and verification specs stated in the target requirement text. Use Store 1/2/3 grounding strictly for canonical entity IDs and schema structure — do not copy unrelated claims not mentioned in the target requirement.
3. Preserve ALL linked claims from compound requirements in one JSON object. Never collapse a compound requirement to a single verb.
4. Canonicalize component names using the Store 1 Glossary. Always use SHORT `library_type` names (never prefixed with `Package::`).
5. Mark external actors with role="external", library_type="ExternalActor", and is_boundary_crossing=true on boundary flows.
6. Set component numeric attributes (`processing_latency_ms`, `mass_kg`, `power_draw_w`) to `null` UNLESS a component-specific numeric budget is explicitly stated in the requirement text.
"""


class _LLMExtractionPayload(BaseModel):
    """Flat, LLM-friendly strict JSON response schema with required claim arrays."""

    model_config = ConfigDict(extra="ignore")

    entities: list[EntityClaim]
    interface_flows: list[InterfaceFlowClaim]
    behaviors: list[BehaviorStateClaim]
    constraints: list[ConstraintClaim]
    verifications: list[VerificationClaim]
    satisfied_by: str | None = None
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    ambiguity_flags: list[str]


def build_pack_extraction_model(pack: GovernancePack) -> type[BaseModel]:
    """Dynamically synthesize a constrained Pydantic v2 JSON Schema for `pack`'s categories and slots (`MH-SYS-07`)."""
    slot_fields: dict[str, Any] = {
        slot.slot_id: (str | None, Field(default=None, description=slot.description or slot.label))
        for slot in pack.slots
    }
    slots_submodel = create_model(
        f"PackSlots_{pack.pack_id}",
        __config__=ConfigDict(extra="forbid", strict=True),
        **slot_fields,
    )

    cat_ids = tuple(c.category_id for c in pack.categories) or ("functional",)
    cat_literal = Literal[cat_ids]  # type: ignore[valid-type]
    default_cat = pack.default_category or cat_ids[0]

    return create_model(
        f"PackExtractionPayload_{pack.pack_id}",
        __config__=ConfigDict(extra="forbid", strict=True),
        category=(cat_literal, Field(default=default_cat)),
        slots=(slots_submodel, Field(default_factory=slots_submodel)),
        entity_metrics=(list[EntityMetricAssignment], Field(default_factory=list)),
        qualitative_specs=(list[QualitativeSpecClaim], Field(default_factory=list)),
        entities=(list[EntityClaim], Field(default_factory=list)),
        interface_flows=(list[InterfaceFlowClaim], Field(default_factory=list)),
        behaviors=(list[BehaviorStateClaim], Field(default_factory=list)),
        constraints=(list[ConstraintClaim], Field(default_factory=list)),
        verifications=(list[VerificationClaim], Field(default_factory=list)),
        satisfied_by=(str | None, None),
        confidence=(float, Field(default=0.9, ge=0.0, le=1.0)),
        ambiguity_flags=(list[str], Field(default_factory=list)),
    )


def build_pack_system_prompt(pack: GovernancePack | None) -> str:
    if pack is None:
        return SYSTEM_PROMPT
    cat_lines = "\n".join(
        f"  - {c.category_id}: required_slots={list(c.required_slots)}, co_required={list(c.co_required_groups)}"
        for c in pack.categories
    )
    slot_lines = "\n".join(
        f"  - {s.slot_id} ({s.universal_role}): {s.description or s.label}"
        for s in pack.slots
    )
    return (
        f"{SYSTEM_PROMPT}\n"
        f"ACTIVE GOVERNANCE PACK: {pack.name} ({pack.pack_id})\n"
        f"CATEGORIES:\n{cat_lines}\n"
        f"SLOTS:\n{slot_lines}\n"
    )


def verify_slot_grounding(
    raw_text: str,
    slot_claim: SlotBundleClaim,
    retriever: ThreeStoreRetriever | None = None,
) -> tuple[str, ...]:
    """Verify every extracted slot value grounds to `raw_text` spans or Store 1/2 dictionary entries (`MH-SYS-07`)."""
    lower_raw = raw_text.lower()
    raw_tokens = set(re.findall(r"[a-z0-9_]+", lower_raw))

    known_dict_tokens: set[str] = set()
    if retriever is not None:
        for doc in retriever.all_documents:
            if doc.store in ("glossary", "active_model"):
                known_dict_tokens.add(doc.title.lower())
                known_dict_tokens.update(re.findall(r"[a-z0-9_]+", doc.search_text.lower()))

    flags: list[str] = []
    for sa in slot_claim.slots:
        val = sa.value.strip()
        if not val:
            continue
        val_low = val.lower()
        if val_low in lower_raw or val_low in known_dict_tokens:
            continue
        val_tokens = [t for t in re.findall(r"[a-z0-9_]+", val_low) if len(t) > 1]
        if not val_tokens:
            continue
        matched = sum(1 for t in val_tokens if t in raw_tokens or t in known_dict_tokens)
        if matched / len(val_tokens) < 0.5:
            flags.append(f"UNGROUNDED_SLOT:{sa.slot_id}")
    return tuple(flags)


def _compute_source_spans(raw_text: str, claims: Sequence[object]) -> tuple[SourceSpan, ...]:
    """Compute best-effort character grounding spans linking claims back to raw requirement text."""
    spans: list[SourceSpan] = []
    lower_text = raw_text.lower()
    for idx, claim in enumerate(claims):
        candidates: list[str] = []
        if isinstance(claim, EntityClaim):
            candidates.append(claim.name)
        elif isinstance(claim, InterfaceFlowClaim):
            candidates.extend([claim.payload, claim.verb, claim.source_entity, claim.target_entity])
        elif isinstance(claim, BehaviorStateClaim):
            if claim.trigger_condition:
                candidates.append(claim.trigger_condition)
            candidates.append(claim.name)
        elif isinstance(claim, ConstraintClaim):
            num = f"{int(claim.limit_value)}" if float(claim.limit_value).is_integer() else f"{claim.limit_value:g}"
            candidates.extend([f"{num} {claim.limit_unit}", num])
        elif isinstance(claim, VerificationClaim):
            candidates.append(claim.method)
        elif isinstance(claim, SlotBundleClaim):
            candidates.extend(sa.value for sa in claim.slots if sa.value)
        elif isinstance(claim, QualitativeSpecClaim):
            candidates.append(claim.statement)

        for cand in candidates:
            if not cand:
                continue
            pos = lower_text.find(cand.lower())
            if pos >= 0:
                excerpt = raw_text[pos : pos + len(cand)]
                spans.append(SourceSpan(claim_index=idx, text_excerpt=excerpt, start_char=pos, end_char=pos + len(cand)))
                break
    return tuple(spans)


def extract_intent_bundle(
    screened: QualityScreeningResult,
    *,
    retriever: ThreeStoreRetriever | None = None,
    adapter: DualProviderLLMAdapter | None = None,
    pack: GovernancePack | None = None,
    cache: ExtractionCache | None = None,
    update_active_store: bool = True,
) -> IntentBundle:
    """Run Layer 1 RAG-grounded structured extraction (with optional SQLite WAL SHA-256 caching)."""
    if screened.status != "PASS":
        raise ValueError(
            f"Layer 1 refuses quarantined requirement '{screened.req_id}': {screened.quarantine_reasons}"
        )

    eff_pack = pack or (retriever.pack if retriever is not None else None)
    ret = retriever or (ThreeStoreRetriever.from_pack(eff_pack) if eff_pack is not None else ThreeStoreRetriever())

    cache_key: str | None = None
    if cache is not None:
        cache_key = compute_extraction_cache_key(
            screened,
            pack_id=eff_pack.pack_id if eff_pack is not None else "ears_incose_default",
            pack_sha256=eff_pack.pack_sha256 if eff_pack is not None else "",
            store1_2_digest=ret.store1_2_digest(),
        )
        cached_bundle = cache.get(cache_key)
        if cached_bundle is not None:
            if update_active_store:
                ret.add_active_bundle(cached_bundle)
            return cached_bundle

    llm = adapter or DualProviderLLMAdapter()
    retrieval = ret.retrieve(
        f"{screened.req_id} {screened.raw_text} {screened.dal} {screened.verification_method} {screened.inferred_category}"
    )

    user_prompt = (
        f"## Grounding Context (3-Store RAG, mode={retrieval.mode})\n"
        f"{retrieval.prompt_context}\n\n"
        f"## Requirement To Extract\n"
        f"- req_id: {screened.req_id}\n"
        f"- parent_req_id: {screened.parent_req_id or 'None'}\n"
        f"- dal: {screened.dal}\n"
        f"- verification_method: {screened.verification_method}\n"
        f"- owner: {screened.owner}\n"
        f"- inferred_category: {screened.inferred_category or 'default'}\n"
        f"- spec_level: {screened.spec_level or 'default'}\n"
        f"- ears_pattern: {screened.ears_pattern}\n"
        f"- is_compound: {screened.is_compound}\n"
        f"- text: {screened.raw_text}\n\n"
        f"Extract all linked claims as JSON matching the schema."
    )

    response_schema: type[BaseModel] = (
        build_pack_extraction_model(eff_pack) if eff_pack is not None else _LLMExtractionPayload
    )
    parsed: Any = llm.extract_structured(
        system_prompt=build_pack_system_prompt(eff_pack),
        user_prompt=user_prompt,
        response_model=response_schema,
    )

    dal_val: DALLevel = screened.dal
    ver_val: VerificationMethod = screened.verification_method

    norm_entities: list[EntityClaim] = []
    for ent in parsed.entities:
        if ent.library_type and "::" in ent.library_type:
            ent = ent.model_copy(update={"library_type": ent.library_type.split("::")[-1].strip()})
        norm_entities.append(ent)

    extra_flags = list(parsed.ambiguity_flags)
    valid_constraints: list[ConstraintClaim] = []
    for con in parsed.constraints:
        if not con.path_entities:
            extra_flags.append(
                f"Constraint '{con.name}' extracted with empty path_entities; specify path components at Gate 1."
            )
            continue
        valid_constraints.append(con)

    claims_list: list[Any] = []
    if eff_pack is not None and hasattr(parsed, "slots"):
        slots_obj = parsed.slots
        slot_assignments: list[SlotAssignment] = []
        for slot_spec in eff_pack.slots:
            raw_v = getattr(slots_obj, slot_spec.slot_id, None)
            if isinstance(raw_v, str) and raw_v.strip():
                val_clean = raw_v.strip()
                pos = screened.raw_text.lower().find(val_clean.lower())
                span_txt = screened.raw_text[pos : pos + len(val_clean)] if pos >= 0 else None
                slot_assignments.append(
                    SlotAssignment(slot_id=slot_spec.slot_id, value=val_clean, source_span=span_txt)
                )
        slot_claim = SlotBundleClaim(
            category=str(getattr(parsed, "category", "") or screened.inferred_category or eff_pack.default_category),
            spec_level=screened.spec_level,
            slots=tuple(slot_assignments),
            entity_metrics=tuple(getattr(parsed, "entity_metrics", []) or ()),
        )
        grounding_flags = verify_slot_grounding(screened.raw_text, slot_claim, retriever=ret)
        extra_flags.extend(grounding_flags)
        claims_list.append(slot_claim)

    if hasattr(parsed, "qualitative_specs") and parsed.qualitative_specs:
        claims_list.extend(parsed.qualitative_specs)

    claims_list.extend(
        [
            *norm_entities,
            *parsed.interface_flows,
            *parsed.behaviors,
            *valid_constraints,
            *parsed.verifications,
        ]
    )

    if not parsed.verifications:
        clean_id = "".join(ch for ch in screened.req_id.title() if ch.isalnum())
        claims_list.append(
            VerificationClaim(
                verification_name=f"Verify{clean_id}",
                method=ver_val,
                dal=dal_val,
            )
        )

    spans = _compute_source_spans(screened.raw_text, claims_list)

    bundle = IntentBundle(
        req_id=screened.req_id,
        parent_req_id=screened.parent_req_id,
        raw_text=screened.raw_text,
        dal=dal_val,
        verification_method=ver_val,
        owner=screened.owner,
        source_text_hash=compute_requirement_hash(screened.raw_text),
        claims=tuple(claims_list),
        rag_citations=retrieval.rag_citations,
        confidence=float(parsed.confidence),
        source_spans=spans,
        ambiguity_flags=tuple(dict.fromkeys(extra_flags)),
        satisfied_by=parsed.satisfied_by,
    )

    if cache is not None and cache_key is not None:
        cache.put(
            cache_key,
            bundle,
            pack_id=eff_pack.pack_id if eff_pack is not None else "ears_incose_default",
            pack_sha256=eff_pack.pack_sha256 if eff_pack is not None else "",
            model_name=getattr(getattr(llm, "config", None), "model", ""),
        )

    if update_active_store:
        ret.add_active_bundle(bundle)

    return bundle


def extract_batch(
    passed_reqs: Sequence[QualityScreeningResult],
    *,
    retriever: ThreeStoreRetriever | None = None,
    adapter: DualProviderLLMAdapter | None = None,
    pack: GovernancePack | None = None,
    cache: ExtractionCache | None = None,
) -> list[IntentBundle]:
    """Extract a batch sequentially so Store 2 dynamically accumulates cross-requirement context."""
    eff_pack = pack or (retriever.pack if retriever is not None else None)
    ret = retriever or (ThreeStoreRetriever.from_pack(eff_pack) if eff_pack is not None else ThreeStoreRetriever())
    llm = adapter or DualProviderLLMAdapter()
    return [
        extract_intent_bundle(
            req,
            retriever=ret,
            adapter=llm,
            pack=eff_pack,
            cache=cache,
            update_active_store=True,
        )
        for req in passed_reqs
    ]
