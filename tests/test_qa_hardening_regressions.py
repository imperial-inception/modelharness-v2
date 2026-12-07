"""ModelHarness v2 — Adversarial QA Hardening Regression Test Suite.

Covers every Critical (4/4), High (4/4), and key Medium finding reported by the
independent Adversarial QA Reviewer.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from openpyxl import load_workbook

from core.assembler import assemble_signed_baseline
from core.emitter import emit_and_hash
from core.parser_adapter import compute_requirement_hash, load_sysml_model
from core.schemas import (
    ConstraintClaim,
    EntityClaim,
    IntentBundle,
    InterfaceFlowClaim,
    SignedBaseline,
    VerificationClaim,
)
from pipeline.adt.engine import ADTEngine
from pipeline.extractor import extract_batch
from pipeline.human_gate import Gate1Session
from pipeline.llm_adapter import DualProviderLLMAdapter, LLMConfig
from pipeline.quality_gate import load_requirements_file, screen_batch
from pipeline.retriever import ThreeStoreRetriever
from validation.reports import build_icd_rows
from validation.rules import validate_loaded_model, validate_model_file

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUTS_DIR = REPO_ROOT / "outputs"
BROKEN_DIR = REPO_ROOT / "tests" / "broken_models"
INPUTS_DIR = REPO_ROOT / "tests" / "inputs"


def test_critical1_qualified_library_type_and_transport_verb_adt() -> None:
    adt = ADTEngine(auto_compile=False)
    ent = EntityClaim(name="AlertSystem", role="soi", library_type="AvionicsLibrary::SystemOfInterest")
    d_ent = adt.evaluate_claim(ent, req_id="SYS-1", req_dal="DAL-A")
    assert d_ent.rule_id == "ADT-ENT-001"

    flow = InterfaceFlowClaim(
        flow_id="txFlow",
        source_entity="RDC",
        target_entity="GPM",
        payload="AirDataFrame",
        verb="transport",
        dal="DAL-A",
        channel_a_switch="ACS_A",
        channel_b_switch="ACS_B",
    )
    d_flow = adt.evaluate_claim(flow, req_id="REQ-1", req_dal="DAL-A")
    assert d_flow.rule_id == "ADT-IF-003"


def test_critical2_soi_guard_and_duplicate_verification_dedup(tmp_path: Path) -> None:
    t1 = "The IMAPlatform shall distribute data."
    t2 = "The RDC shall acquire data."
    b1 = IntentBundle(
        req_id="SYS-T1",
        raw_text=t1,
        dal="DAL-A",
        verification_method="Test",
        owner="Arch",
        source_text_hash=compute_requirement_hash(t1),
        claims=(
            EntityClaim(name="IMAPlatform", role="soi", library_type="SystemOfInterest"),
            EntityClaim(name="RDC", role="internal", library_type="RDC", processing_latency_ms=20.0),
            # Invalid SoI self-endpoint flow + constraint should be quarantined as conflict, NOT emit broken AST
            InterfaceFlowClaim(
                flow_id="badSoiFlow",
                source_entity="IMAPlatform",
                target_entity="RDC",
                payload="BadData",
                verb="transmit",
                dal="DAL-A",
            ),
            ConstraintClaim(
                name="badSoiBudget",
                metric="latency",
                operator="<=",
                limit_value=100.0,
                limit_unit="ms",
                path_entities=("IMAPlatform",),
            ),
            VerificationClaim(verification_name="VerifyDupName", method="Test", dal="DAL-A"),
        ),
    )
    b2 = IntentBundle(
        req_id="REQ-T2",
        parent_req_id="SYS-T1",
        raw_text=t2,
        dal="DAL-A",
        verification_method="Test",
        owner="RDC_Team",
        source_text_hash=compute_requirement_hash(t2),
        claims=(
            EntityClaim(name="RDC", role="internal", library_type="RDC", processing_latency_ms=20.0),
            # Same verification_name as SYS-T1 must be disambiguated cleanly (zero MH-02 ambiguity)
            VerificationClaim(verification_name="VerifyDupName", method="Test", dal="DAL-A"),
        ),
    )
    signed = SignedBaseline.seal(
        package_name="QaSoiDedup",
        soi_name="IMAPlatform",
        bundles=[b1, b2],
        reviewer_id="qa_eng",
        timestamp="2026-12-07T00:00:00Z",
        rationale="QA regression test",
    )
    assembled = assemble_signed_baseline(signed, strict_adt=True)
    assert any(c.conflict_type == "boundary" for c in assembled.graph.conflicts)
    assert any(c.conflict_type == "budget" for c in assembled.graph.conflicts)

    text, _ = emit_and_hash(assembled.graph, bundle_libraries=True)
    out = tmp_path / "qa_soi_dedup.sysml"
    out.write_text(text, encoding="utf-8", newline="\n")

    report = validate_model_file(out, profile="strict")
    assert report.passed is True, f"Unexpected errors: {report.errors}"


def test_critical3_exact_rtm_icd_joins_and_real_port_conjugation() -> None:
    xlsx = OUTPUTS_DIR / "ModelHarness_Report.xlsx"
    assert xlsx.exists()
    wb = load_workbook(xlsx)

    rtm = {row[0]: row for row in list(wb["RTM"].iter_rows(values_only=True))[1:]}
    assert "airDataLatencyBudget: 70 ms <= 100 ms" in str(rtm["REQ-IMA-004"][7])
    assert "flightAlertLatencyBudget: 100 ms <= 150 ms" in str(rtm["REQ-IMA-005"][7])
    assert "rdcAcquisitionBudget: 20 ms <= 20 ms" in str(rtm["REQ-IMA-002"][7])
    assert rtm["REQ-IMA-001"][7] == "N/A"
    assert rtm["REQ-IMA-006"][7] == "N/A"
    assert rtm["REQ-IMA-006"][5] == "recordMaintenanceLog"
    assert "airDataMonitorState" in str(rtm["REQ-IMA-001"][5])

    icd = {row[0]: row for row in list(wb["ICD"].iter_rows(values_only=True))[1:]}
    for hop in ("flightAlertFlowChAIn", "flightAlertFlowChAOut", "flightAlertFlowChBIn", "flightAlertFlowChBOut"):
        assert icd[hop][8] == "150 ms"
        assert icd[hop][9] == "100 ms"
        assert icd[hop][10] == "50 ms"
        assert icd[hop][3] == "out -> in"
        assert ": ~FlightAlertBusPort" in str(icd[hop][5])

    for hop in ("maintFlowChAIn", "maintFlowChAOut"):
        assert icd[hop][8] == "-"
        assert icd[hop][9] == "-"
        assert icd[hop][10] == "-"

    assert icd["externalAirDataFlow"][8] == "20 ms"
    assert icd["externalAirDataFlow"][9] == "20 ms"
    assert icd["externalAirDataFlow"][10] == "0 ms"

    # ICD must reflect ACTUAL misconjugation on broken_mh03 instead of hardcoding "out -> ~in"
    bad_loaded = load_sysml_model(BROKEN_DIR / "broken_mh03_backwards_conjugation.sysml")
    bad_report = validate_loaded_model(bad_loaded, profile="general")
    bad_icd = build_icd_rows(bad_loaded, bad_report)
    assert any("[MISMATCH]" in row["Dir"] and "out -> out" in row["Dir"] for row in bad_icd)


def test_critical4_distinct_constraint_operators_no_silent_inversion(tmp_path: Path) -> None:
    txt = "FMC latency shall stay between 50 ms and 100 ms."
    bundle = IntentBundle(
        req_id="SYS-OP-001",
        raw_text=txt,
        dal="DAL-A",
        verification_method="Analysis",
        owner="FMC_Team",
        source_text_hash=compute_requirement_hash(txt),
        claims=(
            EntityClaim(name="FMC", processing_latency_ms=40.0),
            ConstraintClaim(
                name="maxLatency",
                metric="latency",
                operator="<=",
                limit_value=100.0,
                limit_unit="ms",
                path_entities=("FMC",),
            ),
            ConstraintClaim(
                name="minLatency",
                metric="latency",
                operator=">=",
                limit_value=50.0,
                limit_unit="ms",
                path_entities=("FMC",),
            ),
        ),
    )
    signed = SignedBaseline.seal(
        package_name="QaOpCheck",
        soi_name="AlertSystem",
        bundles=[bundle],
        reviewer_id="qa_eng",
        timestamp="2026-12-07T00:00:00Z",
        rationale="Operator inversion regression",
    )
    assembled = assemble_signed_baseline(signed, strict_adt=True)
    text, _ = emit_and_hash(assembled.graph, bundle_libraries=True)
    out = tmp_path / "op_check.sysml"
    out.write_text(text, encoding="utf-8", newline="\n")

    report = validate_model_file(out, profile="strict")
    assert report.passed is False
    assert "MH-10" in report.failed_rule_ids
    by_name = {mc["constraint"]: mc for mc in report.math_checks}
    assert by_name["maxLatency"]["passed"] is True
    assert by_name["minLatency"]["passed"] is False
    assert by_name["minLatency"]["margin"] == "-10 ms"


def test_high1_mh09_blocks_zero_switch_and_series_switch_bypasses(tmp_path: Path) -> None:
    # 1. Zero-switch direct DAL-A flow with spoofed switchA/switchB metadata
    zero_sw = tmp_path / "bypass_zero_switch.sysml"
    zero_sw.write_text(
        """package ZeroSwitchSpoof {
    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;
    item def FailureAlert :> ARINC664Frame;
    port def AlertPort :> ARINC664Port { out item alert : FailureAlert; }
    part def FMC :> LRU { port pOut : AlertPort; }
    part def CAS :> LRU { port pIn : ~AlertPort; }
    part sys {
        part fmc : FMC;
        part cas : CAS;
        connect fmc.pOut to cas.pIn;
        flow spoofFlow of FailureAlert from fmc.pOut.alert to cas.pIn.alert {
            @FlowAssurance { dal = "DAL-A"; ChannelA = true; ChannelB = true; switchA = "ACS_A"; switchB = "ACS_B"; }
        }
    }
}
""",
        encoding="utf-8",
        newline="\n",
    )
    rep_zero = validate_model_file(zero_sw, profile="general")
    assert "MH-09" in rep_zero.failed_rule_ids

    # 2. Series-switch chain (fmc -> acsA -> acsB -> cas): 2 switches, BOTH SPOFs!
    series_sw = tmp_path / "bypass_series_switch.sysml"
    series_sw.write_text(
        """package SeriesSwitchSpoof {
    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;
    item def FailureAlert :> ARINC664Frame;
    port def AlertPort :> ARINC664Port { out item alert : FailureAlert; }
    part def FMC :> LRU { port pOut : AlertPort; }
    part def Sw :> ACS { port pIn : ~AlertPort; port pOut : AlertPort; }
    part def CAS :> LRU { port pIn : ~AlertPort; }
    part sys {
        part fmc : FMC;
        part acsA : Sw { attribute :>> switchId = "ACS_A"; }
        part acsB : Sw { attribute :>> switchId = "ACS_B"; }
        part cas : CAS;
        connect fmc.pOut to acsA.pIn;
        connect acsA.pOut to acsB.pIn;
        connect acsB.pOut to cas.pIn;
        flow h1 of FailureAlert from fmc.pOut.alert to acsA.pIn.alert {
            @FlowAssurance { dal = "DAL-A"; ChannelA = true; ChannelB = true; switchA = "ACS_A"; switchB = "ACS_B"; }
        }
        flow h2 of FailureAlert from acsA.pOut.alert to acsB.pIn.alert {
            @FlowAssurance { dal = "DAL-A"; ChannelA = true; ChannelB = true; switchA = "ACS_A"; switchB = "ACS_B"; }
        }
        flow h3 of FailureAlert from acsB.pOut.alert to cas.pIn.alert {
            @FlowAssurance { dal = "DAL-A"; ChannelA = true; ChannelB = true; switchA = "ACS_A"; switchB = "ACS_B"; }
        }
    }
}
""",
        encoding="utf-8",
        newline="\n",
    )
    rep_series = validate_model_file(series_sw, profile="general")
    assert "MH-09" in rep_series.failed_rule_ids
    assert any("single point of failure" in f.message.lower() for f in rep_series.errors if f.rule_id == "MH-09")


def test_high2_outbound_boundary_crossing_passes_strict_12_of_12(tmp_path: Path) -> None:
    txt = "The FMC shall transmit NavStatus to the external AirDataSensor through the AlertSystem boundary port."
    bundle = IntentBundle(
        req_id="SYS-OUT-001",
        raw_text=txt,
        dal="DAL-A",
        verification_method="Test",
        owner="FMC_Team",
        source_text_hash=compute_requirement_hash(txt),
        claims=(
            # Also exercises Medium-1: omitting role/library_type uses glossary (AirDataSensor -> external!)
            EntityClaim(name="FMC"),
            EntityClaim(name="AirDataSensor"),
            InterfaceFlowClaim(
                flow_id="navStatusOutFlow",
                source_entity="FMC",
                target_entity="AirDataSensor",
                payload="NavStatus",
                verb="transmit",
                dal="DAL-A",
                is_boundary_crossing=True,
            ),
        ),
    )
    signed = SignedBaseline.seal(
        package_name="QaOutboundBoundary",
        soi_name="AlertSystem",
        bundles=[bundle],
        reviewer_id="qa_eng",
        timestamp="2026-12-07T00:00:00Z",
        rationale="Outbound boundary regression",
    )
    assembled = assemble_signed_baseline(signed, strict_adt=True)
    assert assembled.graph.conflicts == ()
    text, _ = emit_and_hash(assembled.graph, bundle_libraries=True)
    out = tmp_path / "outbound_boundary.sysml"
    out.write_text(text, encoding="utf-8", newline="\n")

    report = validate_model_file(out, profile="strict")
    assert report.passed is True, f"Outbound boundary failed: {report.errors}"


def test_high3_on_disk_sha256_lf_matches_emit_and_hash() -> None:
    for signed_file, out_file in [
        (INPUTS_DIR / "pilot1_signed.json", OUTPUTS_DIR / "pilot1_bundled.sysml"),
        (INPUTS_DIR / "pilot2_signed.json", OUTPUTS_DIR / "pilot2_bundled.sysml"),
    ]:
        bl = SignedBaseline.model_validate_json(signed_file.read_text(encoding="utf-8"))
        res = assemble_signed_baseline(bl, adt_engine=ADTEngine(auto_compile=False), strict_adt=True)
        _, expected_sha = emit_and_hash(res.graph, bundle_libraries=True)
        disk_bytes = out_file.read_bytes()
        assert b"\r\n" not in disk_bytes, f"{out_file.name} contains CRLF line endings!"
        assert hashlib.sha256(disk_bytes).hexdigest() == expected_sha


def test_high4_empty_path_entities_and_power_budget_support(tmp_path: Path) -> None:
    txt = "Power draw of FMC and CAS shall not exceed 1.8 W."
    bundle = IntentBundle(
        req_id="SYS-PWR-001",
        raw_text=txt,
        dal="DAL-C",
        verification_method="Analysis",
        owner="Power_Team",
        source_text_hash=compute_requirement_hash(txt),
        claims=(
            EntityClaim(name="FMC", power_draw_w=0.5),
            EntityClaim(name="CAS", power_draw_w=1.5),
            ConstraintClaim(
                name="emptyPathBad",
                metric="latency",
                operator="<=",
                limit_value=100.0,
                limit_unit="ms",
                path_entities=(),
            ),
            ConstraintClaim(
                name="totalPowerBudget",
                metric="power",
                operator="<=",
                limit_value=1.8,
                limit_unit="W",
                path_entities=("FMC", "CAS"),
            ),
        ),
    )
    signed = SignedBaseline.seal(
        package_name="QaPowerAndEmpty",
        soi_name="AlertSystem",
        bundles=[bundle],
        reviewer_id="qa_eng",
        timestamp="2026-12-07T00:00:00Z",
        rationale="Power & empty path regression",
    )
    assembled = assemble_signed_baseline(signed, strict_adt=True)
    assert any("emptyPathBad" in c.message for c in assembled.graph.conflicts)
    text, _ = emit_and_hash(assembled.graph, bundle_libraries=True)
    out = tmp_path / "power_and_empty.sysml"
    out.write_text(text, encoding="utf-8", newline="\n")

    # Must NOT fail MH-01 syntax; must catch MH-10 power violation (2 W > 1.8 W)
    report = validate_model_file(out, profile="strict")
    assert "MH-01" not in report.failed_rule_ids
    assert "MH-02" not in report.failed_rule_ids
    assert "MH-10" in report.failed_rule_ids


def test_medium5_mh06_no_duplicate_error_on_invalid_iadt(tmp_path: Path) -> None:
    bad_iadt = tmp_path / "bad_iadt.sysml"
    bad_iadt.write_text(
        """package BadIadt {
    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;
    requirement def R;
    requirement <'SYS-1'> r : R {
        @Provenance {
            req_id = "SYS-1"; req_version = "1.0"; source_text_hash = "abc";
            rule_id = "R1"; approver_id = "e"; approval_timestamp = "2026-12-07T00:00:00Z"; rationale = "ok";
        }
    }
    part def Box :> LRU;
    part s { part b : Box; satisfy r by b; }
    verification def V {
        @VerificationSpec { method = "HandWaving"; dal = "DAL-A"; }
        objective { verify r; }
    }
    verification v : V;
}
""",
        encoding="utf-8",
        newline="\n",
    )
    report = validate_model_file(bad_iadt, profile="strict")
    mh06_errors = [f for f in report.errors if f.rule_id == "MH-06"]
    assert len(mh06_errors) == 1
    assert "HandWaving" in mh06_errors[0].message


def test_live_ollama_e2e_pilot1_no_adt_halt_or_syntax_errors(tmp_path: Path) -> None:
    """Live E2E: pilot1_reqs.csv -> Layer 0 -> 3-Store RAG -> Ollama -> Gate 1 -> ADT -> Emitter -> MH-01/MH-02 PASS."""
    try:
        import ollama

        ollama.list()
    except Exception as exc:
        pytest.skip(f"Local Ollama daemon not reachable: {exc}")

    rows = load_requirements_file(INPUTS_DIR / "pilot1_reqs.csv")
    passed, quarantined = screen_batch(rows)
    assert len(passed) == 2 and quarantined == []

    retriever = ThreeStoreRetriever(embedding_model="")
    adapter = DualProviderLLMAdapter(config=LLMConfig(provider="ollama", model="qwen2.5-coder:14b"))
    extracted = extract_batch(passed, retriever=retriever, adapter=adapter)

    gate = Gate1Session.from_extraction(
        package_name="LivePilot1E2E",
        soi_name="AlertSystem",
        extracted_bundles=extracted,
    )
    signed = gate.seal(reviewer_id="qa_reviewer", rationale="Live E2E smoke test")
    assembled = assemble_signed_baseline(signed, adt_engine=ADTEngine(auto_compile=False), strict_adt=True)
    assert assembled.unmapped_patterns == []

    text, _ = emit_and_hash(assembled.graph, bundle_libraries=True)
    out = tmp_path / "live_pilot1_e2e.sysml"
    out.write_text(text, encoding="utf-8", newline="\n")

    report = validate_model_file(out, profile="strict", reqs_csv_path=INPUTS_DIR / "pilot1_reqs.csv")
    assert "MH-01" not in report.failed_rule_ids, report.errors
    assert "MH-02" not in report.failed_rule_ids, report.errors
    assert "MH-12" not in report.failed_rule_ids, report.errors
