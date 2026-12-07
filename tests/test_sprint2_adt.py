"""ModelHarness v2 — Milestone 2A Verification Tests (Frozen Schemas & YAML -> zen-engine ADT)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from core.parser_adapter import compute_requirement_hash
from core.schemas import (
    BaselineSignatureError,
    BehaviorStateClaim,
    ConstraintClaim,
    EntityClaim,
    IntentBundle,
    InterfaceFlowClaim,
    SignedBaseline,
    VerificationClaim,
)
from pipeline.adt.compile_jdm import COMPILED_DIR, compile_all_rules
from pipeline.adt.engine import ADTEngine, UnmappedPatternError


def _sample_bundle() -> IntentBundle:
    text = "When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms."
    return IntentBundle(
        req_id="REQ-FMC-001",
        parent_req_id="SYS-ALERT-001",
        raw_text=text,
        dal="DAL-A",
        verification_method="Test",
        owner="FMC_Team",
        source_text_hash=compute_requirement_hash(text),
        claims=(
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
            BehaviorStateClaim(
                behavior_kind="state",
                name="SensorHealthState",
                allocated_to="FMC",
                trigger_condition="sensor failure",
                states=("Normal", "SensorFailure"),
            ),
            ConstraintClaim(
                name="fmcToCasLatency",
                metric="latency",
                operator="<=",
                limit_value=200.0,
                limit_unit="ms",
                path_entities=("FMC", "ACS_A", "CAS"),
            ),
            VerificationClaim(
                verification_name="VerifyFmcFailureAlert",
                method="Test",
                dal="DAL-A",
            ),
        ),
        rag_citations=("glossary:FMC", "glossary:CAS"),
        confidence=0.98,
    )


def test_schema_immutability_strictness_and_extra_forbid() -> None:
    bundle = _sample_bundle()
    # Frozen: cannot mutate attributes
    with pytest.raises(ValidationError):
        bundle.req_id = "TAMPERED"  # type: ignore[misc]

    # Extra forbid: rejects unknown keys
    with pytest.raises(ValidationError):
        EntityClaim(name="FMC", unknown_extra="nope")  # type: ignore[call-arg]

    # Strict: rejects int where float is required or invalid enum
    with pytest.raises(ValidationError):
        EntityClaim(name="FMC", role="invalid_role")  # type: ignore[arg-type]

    # JSON round-trip preserves exact fields with strict=True
    serialized = bundle.model_dump_json()
    restored = IntentBundle.model_validate_json(serialized)
    assert restored == bundle


def test_signed_baseline_sha256_and_tamper_rejection() -> None:
    bundle = _sample_bundle()
    signed = SignedBaseline.seal(
        package_name="Pilot1_FMC_CAS",
        soi_name="AlertSystem",
        bundles=[bundle],
        reviewer_id="chief_eng",
        timestamp="2026-12-07T00:00:00Z",
        rationale="Approved baseline",
    )
    assert signed.verify_signature() is True
    assert len(signed.bundle_sha256) == 64

    # Round-trip JSON still verifies
    reloaded = SignedBaseline.model_validate_json(signed.model_dump_json())
    assert reloaded.verify_signature() is True

    # Tampered SHA-256 rejected
    tampered_dict = json.loads(signed.model_dump_json())
    tampered_dict["bundle_sha256"] = "0" * 64
    tampered = SignedBaseline.model_validate_json(json.dumps(tampered_dict))
    assert tampered.verify_signature() is False
    with pytest.raises(BaselineSignatureError, match="tamper"):
        tampered.assert_valid_signature()

    # Tampered payload text without re-signing rejected
    tampered_payload = json.loads(signed.model_dump_json())
    tampered_payload["bundles"][0]["raw_text"] = "Modified requirement text!"
    tampered_obj = SignedBaseline.model_validate_json(json.dumps(tampered_payload))
    assert tampered_obj.verify_signature() is False
    with pytest.raises(BaselineSignatureError, match="tamper"):
        tampered_obj.assert_valid_signature()

    # Human override without rationale rejected
    with pytest.raises(BaselineSignatureError, match="rationale"):
        SignedBaseline.seal(
            package_name="Pilot1_FMC_CAS",
            soi_name="AlertSystem",
            bundles=[bundle],
            reviewer_id="chief_eng",
            timestamp="2026-12-07T00:00:00Z",
            rationale="   ",
            human_overridden=True,
        )

    # Empty baseline rejected
    with pytest.raises(BaselineSignatureError):
        SignedBaseline.seal(
            package_name="Empty",
            soi_name="None",
            bundles=[],
            reviewer_id="chief_eng",
            timestamp="2026-12-07T00:00:00Z",
            rationale="n/a",
        )


def test_yaml_to_jdm_deterministic_compilation(tmp_path: Path) -> None:
    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"
    files1 = compile_all_rules(compiled_dir=out1)
    files2 = compile_all_rules(compiled_dir=out2)
    assert set(files1.keys()) == {"01_entities", "02_interfaces", "03_behaviors", "04_constraints"}
    for key in files1:
        assert files1[key].read_bytes() == files2[key].read_bytes()

    # Also compile into workspace compiled/ directory
    ws_files = compile_all_rules(compiled_dir=COMPILED_DIR)
    assert len(ws_files) == 4


def test_zen_engine_5x_identical_and_unmapped_pattern_quarantine() -> None:
    adt = ADTEngine(auto_compile=True)
    bundle = _sample_bundle()

    # 5/5 identical evaluations for every claim type
    for claim in bundle.claims:
        outputs = [
            adt.evaluate_claim(claim, req_id=bundle.req_id, req_dal=bundle.dal).model_dump_json()
            for _ in range(5)
        ]
        assert len(set(outputs)) == 1

    # Check DAL-A dual-switch vs DAL-D single-switch directives
    dala_flow = InterfaceFlowClaim(
        flow_id="f_a",
        source_entity="RDC",
        target_entity="GPM",
        payload="AirDataFrame",
        verb="transmit",
        dal="DAL-A",
        channel_a_switch="ACS_A",
        channel_b_switch="ACS_B",
    )
    d_a = adt.evaluate_claim(dala_flow, req_id="REQ-IMA-003", req_dal="DAL-A")
    assert d_a.rule_id == "ADT-IF-003"
    assert d_a.redundancy_policy == "dual_channel_distinct_switches"
    assert d_a.conjugation_policy == "sender_base_receiver_conjugated"

    dald_flow = InterfaceFlowClaim(
        flow_id="f_d",
        source_entity="GPM",
        target_entity="MaintenanceTerminal",
        payload="MaintenanceLog",
        verb="transmit",
        dal="DAL-D",
        channel_a_switch="ACS_A",
        channel_b_switch=None,
    )
    d_d = adt.evaluate_claim(dald_flow, req_id="REQ-IMA-006", req_dal="DAL-D")
    assert d_d.rule_id == "ADT-IF-007"
    assert d_d.redundancy_policy == "single_channel_exempt"

    # Unmapped verb MUST trigger explicit UnmappedPatternError (NEVER guess!)
    unknown_flow = InterfaceFlowClaim(
        flow_id="f_unknown",
        source_entity="FMC",
        target_entity="CAS",
        payload="MysteryData",
        verb="telepathically_beam",
        dal="DAL-A",
    )
    with pytest.raises(UnmappedPatternError) as exc_info:
        adt.evaluate_claim(unknown_flow, req_id="REQ-BAD-999", req_dal="DAL-A")
    assert exc_info.value.record.reason == "UNMAPPED_PATTERN"
    assert exc_info.value.record.table_name == "02_interfaces"
    assert exc_info.value.record.req_id == "REQ-BAD-999"

    # Unmapped library type MUST also quarantine cleanly
    unknown_ent = EntityClaim(name="FluxCapacitor", role="internal", library_type="UnknownWidget")
    with pytest.raises(UnmappedPatternError) as exc_ent:
        adt.evaluate_claim(unknown_ent, req_id="REQ-BAD-998", req_dal="DAL-A")
    assert exc_ent.value.record.reason == "UNMAPPED_PATTERN"
