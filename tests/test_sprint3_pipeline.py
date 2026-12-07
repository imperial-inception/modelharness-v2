"""ModelHarness v2 — Milestone 3A Tests (Layer 0 Quality Gate, 3-Store RAG, Dual-Provider LLM, Gate 1)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from openpyxl import Workbook

from core.schemas import (
    BaselineSignatureError,
    EntityClaim,
    InterfaceFlowClaim,
    RequirementRow,
)
from pipeline.extractor import extract_intent_bundle
from pipeline.human_gate import Gate1Session
from pipeline.llm_adapter import (
    DualProviderLLMAdapter,
    LLMConfig,
    SysMLBoundaryViolationError,
    assert_no_raw_sysml,
)
from pipeline.quality_gate import (
    load_requirements_file,
    screen_batch,
    screen_requirement,
)
from pipeline.retriever import ThreeStoreRetriever

REPO_ROOT = Path(__file__).resolve().parent.parent
MIXED_CSV = REPO_ROOT / "tests" / "inputs" / "demo_mixed_reqs.csv"
PILOT1_SYSML = REPO_ROOT / "tests" / "golden" / "pilot1_fmc_cas.sysml"


def test_layer0_quality_gate_mixed_csv_and_quarantine(tmp_path: Path) -> None:
    rows = load_requirements_file(MIXED_CSV)
    assert len(rows) == 7

    passed, quarantined = screen_batch(rows)
    passed_ids = [r.req_id for r in passed]
    quarantined_ids = [r.req_id for r in quarantined]

    assert passed_ids == [
        "SYS-ALERT-001",
        "REQ-FMC-001",
        "REQ-IMA-002",
        "REQ-IMA-003",
        "REQ-IMA-006",
    ]
    assert quarantined_ids == ["REQ-BAD-001", "REQ-BAD-002"]

    bad1 = next(r for r in quarantined if r.req_id == "REQ-BAD-001")
    assert "quickly" in bad1.vague_terms
    assert "safely" in bad1.vague_terms

    bad2 = next(r for r in quarantined if r.req_id == "REQ-BAD-002")
    assert "dal" in bad2.missing_fields
    assert "verification_method" in bad2.missing_fields
    assert "shall_imperative" in bad2.missing_fields
    assert any("minimize" in v for v in bad2.vague_terms)

    fmc_row = next(r for r in passed if r.req_id == "REQ-FMC-001")
    assert fmc_row.ears_pattern == "Event-Driven"
    assert fmc_row.is_compound is True

    # Also test Excel (.xlsx) ingestion path
    xlsx_path = tmp_path / "reqs.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(["req_id", "parent_req_id", "text", "dal", "verification_method", "owner"])
    ws.append([
        "REQ-XLSX-001",
        "",
        "When the FMC detects a sensor failure, the FMC shall transmit FailureAlert to CAS within 200 ms.",
        "DAL-A",
        "Test",
        "FMC_Team",
    ])
    wb.save(xlsx_path)
    xlsx_rows = load_requirements_file(xlsx_path)
    assert len(xlsx_rows) == 1
    assert screen_requirement(xlsx_rows[0]).status == "PASS"


def test_3_store_rag_bm25_and_hybrid_mmr_rrf() -> None:
    # 1. Pure BM25 default (zero-dependency) with active .sysml model indexed via sysml-sdk
    retriever = ThreeStoreRetriever(active_model_path=PILOT1_SYSML, embedding_model="")
    assert retriever.mode == "bm25"

    res = retriever.retrieve(
        "When the Flight Management Computer detects a sensor failure, transmit Failure Alert to CAS within 200 ms."
    )
    assert res.mode == "bm25"
    assert any(c.startswith("glossary:") for c in res.rag_citations)
    assert any(c.startswith("model:") for c in res.rag_citations)
    assert any(c.startswith("example:") for c in res.rag_citations)
    assert "glossary:FMC" in res.rag_citations
    assert "example:EX-01" in res.rag_citations

    # 2. Hybrid BM25 + ChromaDB MMR (RRF) with deterministic embedding callable
    def _toy_embed(texts: list[str]) -> list[list[float]]:
        vocab = ("fmc", "cas", "alert", "sensor", "rdc", "gpm", "acs", "latency", "200", "arinc664", "maintenance")
        vecs: list[list[float]] = []
        for t in texts:
            low = t.lower()
            v = [float(low.count(tok)) + 0.01 for tok in vocab]
            vecs.append(v)
        return vecs

    hybrid_retriever = ThreeStoreRetriever(
        active_model_path=PILOT1_SYSML,
        embed_fn=_toy_embed,
    )
    assert hybrid_retriever.mode == "hybrid_rrf"
    h_res = hybrid_retriever.retrieve("FMC transmits FailureAlert to CAS within 200 ms")
    assert h_res.mode == "hybrid_rrf"
    assert "glossary:FMC" in h_res.rag_citations
    assert "example:EX-01" in h_res.rag_citations

    # 3. Graceful fallback to BM25 if configured embedding model is unreachable
    fallback_ret = ThreeStoreRetriever(
        embedding_model="nonexistent-embed-model-xyz",
        llm_provider="ollama",
        llm_base_url="http://127.0.0.1:19999",
    )
    assert fallback_ret.mode == "bm25"


def test_openai_compat_adapter_mocked_and_sysml_boundary_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1. AI boundary rejects raw SysML v2 output
    with pytest.raises(SysMLBoundaryViolationError):
        assert_no_raw_sysml("package Evil { part def FMC; }")

    # 2. Mocked Enterprise OpenAI-compatible SDK client
    mock_json = json.dumps(
        {
            "entities": [
                {"claim_type": "entity", "name": "FMC", "role": "internal", "library_type": "LRU", "processing_latency_ms": 40.0},
                {"claim_type": "entity", "name": "CAS", "role": "internal", "library_type": "LRU", "processing_latency_ms": 60.0},
            ],
            "interface_flows": [
                {
                    "claim_type": "interface_flow",
                    "flow_id": "alertFlow",
                    "source_entity": "FMC",
                    "target_entity": "CAS",
                    "payload": "FailureAlert",
                    "verb": "transmit",
                    "dal": "DAL-A",
                    "channel_a_switch": "ACS_A",
                    "channel_b_switch": "ACS_B",
                }
            ],
            "behaviors": [
                {
                    "claim_type": "behavior_state",
                    "behavior_kind": "state",
                    "name": "SensorHealthState",
                    "allocated_to": "FMC",
                    "trigger_condition": "sensor failure",
                    "states": ["Normal", "SensorFailure"],
                }
            ],
            "constraints": [
                {
                    "claim_type": "constraint",
                    "name": "fmcToCasLatency",
                    "metric": "latency",
                    "operator": "<=",
                    "limit_value": 200.0,
                    "limit_unit": "ms",
                    "path_entities": ["FMC", "ACS_A", "CAS"],
                }
            ],
            "verifications": [
                {"claim_type": "verification", "verification_name": "VerifyFmcAlert", "method": "Test", "dal": "DAL-A"}
            ],
            "satisfied_by": "FMC",
            "confidence": 0.96,
            "ambiguity_flags": [],
        }
    )

    class _FakeCompletions:
        def create(self, **kwargs: object) -> object:
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=mock_json))]
            )

    class _FakeOpenAI:
        def __init__(self, base_url: str, api_key: str) -> None:
            self.base_url = base_url
            self.api_key = api_key
            self.chat = SimpleNamespace(completions=_FakeCompletions())

    import openai

    monkeypatch.setattr(openai, "OpenAI", _FakeOpenAI)

    cfg = LLMConfig(
        provider="openai_compat",
        base_url="https://enterprise-llm.internal/v1",
        api_key="test-token",
        model="enterprise-coder-v1",
    )
    adapter = DualProviderLLMAdapter(config=cfg)
    retriever = ThreeStoreRetriever(embedding_model="")

    screened = screen_requirement(
        RequirementRow(
            req_id="REQ-FMC-001",
            parent_req_id="SYS-ALERT-001",
            text="When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms.",
            dal="DAL-A",
            verification_method="Test",
            owner="FMC_Team",
        )
    )
    assert screened.status == "PASS"

    bundle = extract_intent_bundle(screened, retriever=retriever, adapter=adapter)
    assert bundle.req_id == "REQ-FMC-001"
    assert len(bundle.claims) == 6
    assert "glossary:FMC" in bundle.rag_citations
    assert len(bundle.source_spans) >= 1

    # Quarantined row MUST be refused by Layer 1
    bad_screened = screen_requirement(
        RequirementRow(
            req_id="REQ-BAD",
            text="The system shall respond quickly and safely.",
            dal="DAL-A",
            verification_method="Test",
            owner="Team",
        )
    )
    assert bad_screened.status == "QUARANTINE"
    with pytest.raises(ValueError, match="quarantined"):
        extract_intent_bundle(bad_screened, retriever=retriever, adapter=adapter)


def test_gate1_override_mandatory_rationale_and_sha256_sealing() -> None:
    # Build minimal bundle via Gate 1
    from core.parser_adapter import compute_requirement_hash
    from core.schemas import IntentBundle

    txt = "The FMC shall transmit FailureAlert to CAS."
    bundle = IntentBundle(
        req_id="REQ-G1-001",
        raw_text=txt,
        dal="DAL-A",
        verification_method="Test",
        owner="FMC_Team",
        source_text_hash=compute_requirement_hash(txt),
        claims=(
            EntityClaim(name="FMC", role="internal", library_type="LRU"),
            EntityClaim(name="CAS", role="internal", library_type="LRU"),
        ),
    )
    gate = Gate1Session.from_extraction(
        package_name="Gate1Demo",
        soi_name="AlertSystem",
        extracted_bundles=[bundle],
        layer0_quarantined_ids=["REQ-BAD-001"],
    )

    # Override without rationale MUST fail
    with pytest.raises(BaselineSignatureError, match="rationale"):
        gate.override_bundle_claims(
            "REQ-G1-001",
            [
                EntityClaim(name="FMC", role="internal", library_type="LRU", processing_latency_ms=40.0),
                EntityClaim(name="CAS", role="internal", library_type="LRU", processing_latency_ms=60.0),
                InterfaceFlowClaim(
                    flow_id="alertFlow",
                    source_entity="FMC",
                    target_entity="CAS",
                    payload="FailureAlert",
                    verb="transmit",
                    dal="DAL-A",
                    channel_a_switch="ACS_A",
                    channel_b_switch="ACS_B",
                ),
            ],
            rationale="   ",
        )

    # Override WITH rationale succeeds and seals with valid SHA-256
    gate.override_bundle_claims(
        "REQ-G1-001",
        [
            EntityClaim(name="FMC", role="internal", library_type="LRU", processing_latency_ms=40.0),
            EntityClaim(name="CAS", role="internal", library_type="LRU", processing_latency_ms=60.0),
            InterfaceFlowClaim(
                flow_id="alertFlow",
                source_entity="FMC",
                target_entity="CAS",
                payload="FailureAlert",
                verb="transmit",
                dal="DAL-A",
                channel_a_switch="ACS_A",
                channel_b_switch="ACS_B",
            ),
        ],
        rationale="Added DAL-A dual switch routing ACS_A/ACS_B per ICD.",
    )
    signed = gate.seal(reviewer_id="lead_sys_eng", rationale="Gate 1 review completed.")
    assert signed.verify_signature() is True
    assert signed.human_overridden is True
    assert "REQ-BAD-001" in signed.quarantined_ids
    assert "ACS_A/ACS_B" in signed.rationale


def test_live_local_ollama_extraction_smoke_pilot1() -> None:
    """Live local Ollama Layer 1 extraction smoke test on Pilot 1 (skips cleanly if Ollama offline)."""
    try:
        import ollama

        ollama.list()
    except Exception as exc:
        pytest.skip(f"Local Ollama daemon not reachable: {exc}")

    cfg = LLMConfig(
        provider="ollama",
        base_url="http://localhost:11434",
        model="qwen2.5-coder:14b",
        embedding_model="",
    )
    adapter = DualProviderLLMAdapter(config=cfg)
    retriever = ThreeStoreRetriever(embedding_model="")

    screened = screen_requirement(
        RequirementRow(
            req_id="REQ-FMC-001",
            parent_req_id="SYS-ALERT-001",
            text="When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms.",
            dal="DAL-A",
            verification_method="Test",
            owner="FMC_Team",
        )
    )
    bundle = extract_intent_bundle(screened, retriever=retriever, adapter=adapter)
    assert bundle.req_id == "REQ-FMC-001"
    assert len(bundle.claims) >= 2
    assert len(bundle.rag_citations) >= 3
    flow_claims = [c for c in bundle.claims if isinstance(c, InterfaceFlowClaim)]
    assert len(flow_claims) >= 1
    assert "fmc" in flow_claims[0].source_entity.lower() or "flight" in flow_claims[0].source_entity.lower()
    assert "cas" in flow_claims[0].target_entity.lower() or "crew" in flow_claims[0].target_entity.lower()
