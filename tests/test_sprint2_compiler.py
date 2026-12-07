"""ModelHarness v2 — Milestone 2B Verification Tests (Assembler, Emitter, 10/10 Determinism & 4-Sheet Reports)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from openpyxl import load_workbook

from core.assembler import assemble_signed_baseline
from core.emitter import emit_and_hash
from core.parser_adapter import compute_requirement_hash, load_sysml_model
from core.schemas import (
    BaselineSignatureError,
    ConstraintClaim,
    EntityClaim,
    IntentBundle,
    SignedBaseline,
)
from pipeline.adt.engine import ADTEngine
from validation.reports import generate_excel_report, generate_html_report
from validation.rules import validate_loaded_model, validate_model_file

REPO_ROOT = Path(__file__).resolve().parent.parent
PILOT1_SIGNED = REPO_ROOT / "tests" / "inputs" / "pilot1_signed.json"
PILOT1_CSV = REPO_ROOT / "tests" / "inputs" / "pilot1_reqs.csv"
PILOT2_SIGNED = REPO_ROOT / "tests" / "inputs" / "pilot2_signed.json"
PILOT2_CSV = REPO_ROOT / "tests" / "inputs" / "pilot2_reqs.csv"


def _load_baseline(path: Path) -> SignedBaseline:
    return SignedBaseline.model_validate_json(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("signed_path", "csv_path", "bundle_mode"),
    [
        (PILOT1_SIGNED, PILOT1_CSV, False),
        (PILOT1_SIGNED, PILOT1_CSV, True),
        (PILOT2_SIGNED, PILOT2_CSV, False),
        (PILOT2_SIGNED, PILOT2_CSV, True),
    ],
)
def test_compiled_pilots_pass_all_12_rules_general_and_strict(
    tmp_path: Path,
    signed_path: Path,
    csv_path: Path,
    bundle_mode: bool,
) -> None:
    baseline = _load_baseline(signed_path)
    result = assemble_signed_baseline(baseline, strict_adt=True)
    assert result.unmapped_patterns == []
    assert result.graph.conflicts == ()

    sysml_text, sha256 = emit_and_hash(result.graph, bundle_libraries=bundle_mode)
    assert len(sha256) == 64

    suffix = "bundled" if bundle_mode else "standard"
    out_file = tmp_path / f"{signed_path.stem}_{suffix}.sysml"
    out_file.write_text(sysml_text, encoding="utf-8")

    # Validate under BOTH general and strict profiles (with matching CSV)
    gen_report = validate_model_file(out_file, profile="general", reqs_csv_path=csv_path)
    assert gen_report.passed is True, f"General failed ({out_file.name}): {gen_report.errors}"

    strict_report = validate_model_file(out_file, profile="strict", reqs_csv_path=csv_path)
    assert strict_report.passed is True, f"Strict failed ({out_file.name}): {strict_report.errors}"
    assert strict_report.errors == []
    assert strict_report.warnings == []
    assert strict_report.semantic_element_count < 350


@pytest.mark.parametrize("signed_path", [PILOT1_SIGNED, PILOT2_SIGNED])
def test_10_of_10_bit_for_bit_determinism_sha256(signed_path: Path) -> None:
    """Running Layers 2-5 ten independent times must yield 10/10 bit-for-bit identical SHA-256 digests."""
    baseline = _load_baseline(signed_path)
    hashes_standard: list[str] = []
    hashes_bundled: list[str] = []

    for _ in range(10):
        adt = ADTEngine(auto_compile=False)
        assembled = assemble_signed_baseline(baseline, adt_engine=adt, strict_adt=True)
        _, h_std = emit_and_hash(assembled.graph, bundle_libraries=False)
        _, h_bnd = emit_and_hash(assembled.graph, bundle_libraries=True)
        hashes_standard.append(h_std)
        hashes_bundled.append(h_bnd)

    assert len(set(hashes_standard)) == 1
    assert len(set(hashes_bundled)) == 1


def test_pilot2_multi_req_merging_zero_duplicate_definitions(tmp_path: Path) -> None:
    baseline = _load_baseline(PILOT2_SIGNED)
    assembled = assemble_signed_baseline(baseline, strict_adt=True)
    text, _ = emit_and_hash(assembled.graph, bundle_libraries=False)
    out = tmp_path / "pilot2_dedup.sysml"
    out.write_text(text, encoding="utf-8")

    loaded = load_sysml_model(out)
    part_def_names = [p.name for p in loaded.parts if p.is_definition]
    assert len(part_def_names) == len(set(part_def_names)), f"Duplicate part defs: {part_def_names}"
    assert len(loaded.requirements) == 7
    assert len(loaded.derivations) == 6
    assert len(loaded.satisfies) == 7
    assert len(loaded.verifies) == 7

    # Check rollup accuracy in SemanticModelGraph
    rollups = {r.constraint_name: r for r in assembled.graph.math_rollups}
    assert rollups["rdcAcquisitionBudget"].actual_value == 20.0
    assert rollups["airDataLatencyBudget"].actual_value == 70.0
    assert rollups["airDataLatencyBudget"].margin == 30.0
    assert rollups["flightAlertLatencyBudget"].actual_value == 100.0
    assert rollups["flightAlertLatencyBudget"].margin == 50.0


def test_assembler_rejects_tampered_signed_baseline() -> None:
    raw = json.loads(PILOT1_SIGNED.read_text(encoding="utf-8"))
    raw["bundle_sha256"] = "f" * 64
    tampered = SignedBaseline.model_validate_json(json.dumps(raw))
    with pytest.raises(BaselineSignatureError):
        assemble_signed_baseline(tampered)


def test_assembler_detects_cross_requirement_conflicts() -> None:
    t1 = "The FMC latency shall be 40 ms."
    t2 = "The FMC latency shall be 180 ms and total latency <= 100 ms."
    b1 = IntentBundle(
        req_id="REQ-C1",
        raw_text=t1,
        dal="DAL-A",
        verification_method="Analysis",
        owner="TeamA",
        source_text_hash=compute_requirement_hash(t1),
        claims=(EntityClaim(name="FMC", role="internal", library_type="LRU", processing_latency_ms=40.0),),
    )
    b2 = IntentBundle(
        req_id="REQ-C2",
        raw_text=t2,
        dal="DAL-A",
        verification_method="Analysis",
        owner="TeamB",
        source_text_hash=compute_requirement_hash(t2),
        claims=(
            EntityClaim(name="FMC", role="internal", library_type="LRU", processing_latency_ms=180.0),
            EntityClaim(name="CAS", role="internal", library_type="LRU", processing_latency_ms=80.0),
            ConstraintClaim(
                name="tightBudget",
                metric="latency",
                operator="<=",
                limit_value=100.0,
                limit_unit="ms",
                path_entities=("FMC", "CAS"),
            ),
        ),
    )
    signed = SignedBaseline.seal(
        package_name="ConflictDemo",
        soi_name="AlertSystem",
        bundles=[b1, b2],
        reviewer_id="eng",
        timestamp="2026-12-07T00:00:00Z",
        rationale="Conflict test",
    )
    assembled = assemble_signed_baseline(signed)
    assert len(assembled.graph.conflicts) >= 2
    assert any("Conflicting processingLatency" in c.message for c in assembled.graph.conflicts)
    assert any("violated" in c.message for c in assembled.graph.conflicts)


def test_4_sheet_excel_and_html_report_generation(tmp_path: Path) -> None:
    baseline = _load_baseline(PILOT2_SIGNED)
    assembled = assemble_signed_baseline(baseline, strict_adt=True)
    text, _ = emit_and_hash(assembled.graph, bundle_libraries=True)
    sysml_path = tmp_path / "pilot2_bundled.sysml"
    sysml_path.write_text(text, encoding="utf-8")

    loaded = load_sysml_model(sysml_path)
    report = validate_loaded_model(loaded, profile="strict", reqs_csv_path=PILOT2_CSV)
    assert report.passed is True

    xlsx_path = generate_excel_report(loaded, report, tmp_path / "ModelHarness_Report.xlsx", reqs_csv_path=PILOT2_CSV)
    html_path = generate_html_report(loaded, report, tmp_path / "ModelHarness_Report.html", reqs_csv_path=PILOT2_CSV)

    assert xlsx_path.exists() and xlsx_path.stat().st_size > 4000
    assert html_path.exists() and html_path.stat().st_size > 2000

    wb = load_workbook(xlsx_path)
    assert wb.sheetnames == ["RTM", "ICD", "N2_Matrix", "Audit_Log"]

    ws_rtm = wb["RTM"]
    rtm_headers = [cell.value for cell in ws_rtm[1]]
    assert rtm_headers == [
        "Req ID",
        "Parent ID",
        "DAL",
        "Text",
        "Satisfied By",
        "Allocated Functions",
        "Verified By (IADT)",
        "Math Check",
        "Suspect Flag",
        "Approver & Rationale",
    ]
    assert ws_rtm.max_row == 8  # 1 header + 7 Pilot 2 requirements

    ws_icd = wb["ICD"]
    assert ws_icd.max_row >= 10  # 1 header + ARINC 664 flows + boundary flow

    ws_n2 = wb["N2_Matrix"]
    assert ws_n2.max_row >= 5 and ws_n2.max_column >= 5

    ws_audit = wb["Audit_Log"]
    assert ws_audit.max_row == 13  # 1 header + MH-01..MH-12

    html_content = html_path.read_text(encoding="utf-8")
    assert "Requirements Traceability Matrix (RTM)" in html_content
    assert "Interface Control Document (ICD)" in html_content
    assert "REQ-IMA-005" in html_content
    assert "PASS" in html_content
