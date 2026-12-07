"""ModelHarness v2 — Sprint 1 Comprehensive Verification & Fault-Injection Test Suite.

Verifies:
- Domain glossary & reusable SysML v2 libraries
- Golden Pilot 1 & Pilot 2 pass 100% of MH-01..MH-12 in both `general` and `strict` profiles
- All 14 fault-injection broken models trigger their exact expected rule IDs (MH-01..MH-12)
- Quantitative unit-aware math rollup (`220 ms > 200 ms`, margin `-20 ms`, plus mixed `s` + `ms`)
- DAL-D non-critical flow exemption on MH-09 (zero false positives)
- General vs Strict profile separation (hand-written Cameo model without @Provenance passes `general`)
- Edited-CSV Suspect Link detection (MH-12)
- Scoped AST Semantic Diff (flipped port conjugation + removed satisfy link)
- CLI `check` and `diff` subcommands (text + JSON outputs and exit codes)
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from core.parser_adapter import load_sysml_model
from validation.rules import validate_model_file
from validation.semantic_diff import diff_model_files

REPO_ROOT = Path(__file__).resolve().parent.parent
LIBRARIES_DIR = REPO_ROOT / "libraries"
GOLDEN_DIR = REPO_ROOT / "tests" / "golden"
INPUTS_DIR = REPO_ROOT / "tests" / "inputs"
BROKEN_DIR = REPO_ROOT / "tests" / "broken_models"

PILOT1_SYSML = GOLDEN_DIR / "pilot1_fmc_cas.sysml"
PILOT1_CSV = INPUTS_DIR / "pilot1_reqs.csv"
PILOT2_SYSML = GOLDEN_DIR / "pilot2_arinc664.sysml"
PILOT2_CSV = INPUTS_DIR / "pilot2_reqs.csv"


def test_domain_glossary_canonical_entities() -> None:
    glossary_path = LIBRARIES_DIR / "domain_glossary.yaml"
    data = yaml.safe_load(glossary_path.read_text(encoding="utf-8"))
    entities = {e["canonical_id"]: e for e in data["entities"]}
    required_ids = {"FMC", "CAS", "AirDataSensor", "CCR", "GPM", "ACS_A", "ACS_B", "RDC"}
    assert required_ids.issubset(entities.keys())
    assert entities["AirDataSensor"]["role"] == "external"
    assert entities["FMC"]["role"] == "internal"
    assert entities["AlertSystem"]["role"] == "soi"
    assert entities["IMAPlatform"]["role"] == "soi"
    for ent in entities.values():
        assert ent["role"] in {"soi", "internal", "external"}
        assert len(ent["aliases"]) >= 1


@pytest.mark.parametrize("lib_name", ["AvionicsLibrary.sysml", "TraceabilityLibrary.sysml"])
def test_reusable_libraries_parse_cleanly_zero_unresolved(lib_name: str) -> None:
    loaded = load_sysml_model(LIBRARIES_DIR / lib_name)
    assert loaded.syntax_errors == []
    assert loaded.unresolved_refs == []
    assert loaded.semantic_element_count > 0


@pytest.mark.parametrize("profile", ["general", "strict"])
def test_golden_pilot1_passes_all_rules(profile: str) -> None:
    report = validate_model_file(
        PILOT1_SYSML,
        profile=profile,  # type: ignore[arg-type]
        reqs_csv_path=PILOT1_CSV,
    )
    assert report.passed is True, f"Pilot 1 failed ({profile}): {report.errors}"
    assert report.errors == []
    assert report.warnings == []
    assert report.semantic_element_count < 350
    assert len(report.math_checks) == 1
    mc = report.math_checks[0]
    assert mc["passed"] is True
    assert mc["actual"] == "150 ms"
    assert mc["limit"] == "200 ms"
    assert mc["margin"] == "50 ms"


@pytest.mark.parametrize("profile", ["general", "strict"])
def test_golden_pilot2_passes_all_rules_including_dald_exemption(profile: str) -> None:
    report = validate_model_file(
        PILOT2_SYSML,
        profile=profile,  # type: ignore[arg-type]
        reqs_csv_path=PILOT2_CSV,
    )
    assert report.passed is True, f"Pilot 2 failed ({profile}): {report.errors}"
    assert report.errors == []
    assert report.warnings == []
    assert report.semantic_element_count < 350  # Well below Cameo Community 500 cap

    # Confirm all 3 quantitative latency constraints evaluated cleanly
    by_name = {mc["constraint"]: mc for mc in report.math_checks}
    assert set(by_name) == {"rdcAcquisitionBudget", "airDataLatencyBudget", "flightAlertLatencyBudget"}
    assert by_name["rdcAcquisitionBudget"]["actual"] == "20 ms"
    assert by_name["rdcAcquisitionBudget"]["margin"] == "0 ms"
    assert by_name["airDataLatencyBudget"]["actual"] == "70 ms"
    assert by_name["airDataLatencyBudget"]["margin"] == "30 ms"
    assert by_name["flightAlertLatencyBudget"]["actual"] == "100 ms"
    assert by_name["flightAlertLatencyBudget"]["margin"] == "50 ms"

    # Confirm DAL-D maintenance flow is present in the AST and did NOT false-positive MH-09
    loaded = load_sysml_model(PILOT2_SYSML)
    dald_flows = [
        fl for fl in loaded.flows if fl.metadata.get("FlowAssurance", {}).get("dal") == "DAL-D"
    ]
    assert len(dald_flows) >= 2
    assert "MH-09" not in report.failed_rule_ids


@pytest.mark.parametrize(
    ("filename", "expected_rule", "profile"),
    [
        ("broken_mh01_syntax_error.sysml", "MH-01", "general"),
        ("broken_mh02_unresolved_ref.sysml", "MH-02", "general"),
        ("broken_mh03_backwards_conjugation.sysml", "MH-03", "general"),
        ("broken_mh03_sender_conjugated.sysml", "MH-03", "general"),
        ("broken_mh04_payload_mismatch.sysml", "MH-04", "general"),
        ("broken_mh05_unsatisfied_req.sysml", "MH-05", "general"),
        ("broken_mh06_missing_verify.sysml", "MH-06", "general"),
        ("broken_mh07_floating_constraint.sysml", "MH-07", "general"),
        ("broken_mh08_boundary_bypass.sysml", "MH-08", "general"),
        ("broken_mh09_dala_single_switch_spof.sysml", "MH-09", "general"),
        ("broken_mh10_latency_budget_exceeded.sysml", "MH-10", "general"),
        ("broken_mh10_mixed_units_exceeded.sysml", "MH-10", "general"),
        ("broken_mh11_orphan_derived_req.sysml", "MH-11", "general"),
        ("broken_mh12_missing_provenance.sysml", "MH-12", "strict"),
    ],
)
def test_fault_injection_triggers_expected_rule(
    filename: str,
    expected_rule: str,
    profile: str,
) -> None:
    report = validate_model_file(
        BROKEN_DIR / filename,
        profile=profile,  # type: ignore[arg-type]
    )
    assert report.passed is False, f"{filename} unexpectedly passed!"
    assert expected_rule in report.failed_rule_ids, (
        f"{filename}: expected {expected_rule} in {report.failed_rule_ids}; findings={report.errors}"
    )


def test_mh10_exact_numeric_math_and_negative_margin() -> None:
    report = validate_model_file(BROKEN_DIR / "broken_mh10_latency_budget_exceeded.sysml", profile="general")
    assert "MH-10" in report.failed_rule_ids
    assert len(report.math_checks) == 1
    mc = report.math_checks[0]
    assert mc["actual"] == "220 ms"
    assert mc["limit"] == "200 ms"
    assert mc["margin"] == "-20 ms"
    assert mc["passed"] is False

    mixed = validate_model_file(BROKEN_DIR / "broken_mh10_mixed_units_exceeded.sysml", profile="general")
    assert "MH-10" in mixed.failed_rule_ids
    mc_mix = mixed.math_checks[0]
    assert mc_mix["actual"] == "230 ms"
    assert mc_mix["limit"] == "200 ms"
    assert mc_mix["margin"] == "-30 ms"
    assert mc_mix["passed"] is False


def test_general_profile_passes_handwritten_model_without_provenance() -> None:
    """Audit Mode (`general` profile) must cleanly pass Cameo exports lacking ModelHarness @Provenance."""
    gen_report = validate_model_file(BROKEN_DIR / "broken_mh12_missing_provenance.sysml", profile="general")
    assert gen_report.passed is True, f"Expected general profile PASS, got: {gen_report.errors}"
    mh12_summary = next(r for r in gen_report.rule_summaries if r.rule_id == "MH-12")
    assert mh12_summary.status == "SKIPPED"

    strict_report = validate_model_file(BROKEN_DIR / "broken_mh12_missing_provenance.sysml", profile="strict")
    assert strict_report.passed is False
    assert strict_report.failed_rule_ids == {"MH-12"}


def test_mh12_edited_csv_triggers_suspect_link(tmp_path: Path) -> None:
    """Editing requirement text in CSV must trigger MH-12 SUSPECT LINK via source_text_hash mismatch."""
    edited_csv = tmp_path / "pilot1_reqs_edited.csv"
    original_text = PILOT1_CSV.read_text(encoding="utf-8")
    edited_text = original_text.replace("within 200 ms.", "within 150 ms.")
    assert edited_text != original_text
    edited_csv.write_text(edited_text, encoding="utf-8")

    report = validate_model_file(PILOT1_SYSML, profile="strict", reqs_csv_path=edited_csv)
    assert report.passed is False
    assert "MH-12" in report.failed_rule_ids
    suspect_findings = [f for f in report.errors if f.rule_id == "MH-12" and f.details.get("suspect")]
    assert len(suspect_findings) == 1
    assert suspect_findings[0].details["req_id"] == "REQ-FMC-001"
    assert "SUSPECT LINK" in suspect_findings[0].message


def test_semantic_diff_identical_and_mutated_model(tmp_path: Path) -> None:
    # 1. Identical file diff -> zero changes
    same = diff_model_files(PILOT1_SYSML, PILOT1_SYSML)
    assert same.load_errors == []
    assert same.has_changes is False

    # 2. Mutated Pilot 1: flip CAS::alertInA conjugation (~AlertPort -> AlertPort) and remove satisfy link
    mutated_path = tmp_path / "pilot1_mutated.sysml"
    src = PILOT1_SYSML.read_text(encoding="utf-8")
    mutated = src.replace("port alertInA : ~AlertPort;", "port alertInA : AlertPort;")
    mutated = mutated.replace("satisfy Requirements::fmcFailureAlertReq by alertSystem.fmc;", "")
    assert mutated != src
    mutated_path.write_text(mutated, encoding="utf-8")

    diff = diff_model_files(PILOT1_SYSML, mutated_path)
    assert diff.load_errors == []
    assert diff.has_changes is True

    port_changes = diff.changes_in("ports")
    assert any(
        c.change_type == "MODIFIED" and "alertInA" in c.element and "FLIPPED" in c.summary
        for c in port_changes
    ), f"Expected flipped port change, got: {port_changes}"

    satisfy_changes = diff.changes_in("satisfy")
    assert any(
        c.change_type == "REMOVED" and "fmcFailureAlertReq" in c.element
        for c in satisfy_changes
    ), f"Expected removed satisfy change, got: {satisfy_changes}"


def test_cli_check_and_diff_end_to_end(tmp_path: Path) -> None:
    # 1. CLI check PASS + JSON
    proc_ok = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "cli.py"),
            "check",
            str(PILOT1_SYSML),
            "--profile",
            "strict",
            "--reqs",
            str(PILOT1_CSV),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_ok.returncode == 0, proc_ok.stderr
    payload = json.loads(proc_ok.stdout)
    assert payload["passed"] is True
    assert payload["error_count"] == 0

    # 2. CLI check FAIL on broken latency model
    proc_fail = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "cli.py"),
            "check",
            str(BROKEN_DIR / "broken_mh10_latency_budget_exceeded.sysml"),
            "--profile",
            "general",
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_fail.returncode == 1
    fail_payload = json.loads(proc_fail.stdout)
    assert fail_payload["passed"] is False
    assert any(f["rule_id"] == "MH-10" for f in fail_payload["findings"])

    # 3. CLI diff JSON
    mutated = tmp_path / "pilot1_cli_diff.sysml"
    mutated.write_text(
        PILOT1_SYSML.read_text(encoding="utf-8").replace(
            "port alertInA : ~AlertPort;", "port alertInA : AlertPort;"
        ),
        encoding="utf-8",
    )
    proc_diff = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "cli.py"),
            "diff",
            str(PILOT1_SYSML),
            str(mutated),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_diff.returncode == 0, proc_diff.stderr
    diff_payload = json.loads(proc_diff.stdout)
    assert diff_payload["has_changes"] is True
    assert any(c["category"] == "ports" and "FLIPPED" in c["summary"] for c in diff_payload["changes"])
