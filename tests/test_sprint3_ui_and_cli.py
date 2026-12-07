"""ModelHarness v2 — Milestone 3B End-to-End CLI (`mh`) & Headless Streamlit AppTest Verification."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(sys.executable).resolve().parent
MH_EXE = SCRIPTS_DIR / ("mh.exe" if sys.platform == "win32" else "mh")

PILOT1_SYSML = REPO_ROOT / "tests" / "golden" / "pilot1_fmc_cas.sysml"
PILOT1_CSV = REPO_ROOT / "tests" / "inputs" / "pilot1_reqs.csv"
PILOT1_SIGNED = REPO_ROOT / "tests" / "inputs" / "pilot1_signed.json"
PILOT2_SIGNED = REPO_ROOT / "tests" / "inputs" / "pilot2_signed.json"
PILOT2_CSV = REPO_ROOT / "tests" / "inputs" / "pilot2_reqs.csv"
BROKEN_MH03 = REPO_ROOT / "tests" / "broken_models" / "broken_mh03_backwards_conjugation.sysml"


def _mh_cmd(*args: str) -> list[str]:
    if MH_EXE.exists():
        return [str(MH_EXE), *args]
    return [sys.executable, str(REPO_ROOT / "cli.py"), *args]


def test_installed_mh_cli_help_check_diff_and_compile_bundle(tmp_path: Path) -> None:
    # 1. `mh --help`
    help_proc = subprocess.run(_mh_cmd("--help"), capture_output=True, text=True, check=False)
    assert help_proc.returncode == 0, help_proc.stderr
    for subcmd in ("check", "diff", "compile", "demo"):
        assert subcmd in help_proc.stdout

    # 2. `mh check`
    chk_proc = subprocess.run(
        _mh_cmd("check", str(PILOT1_SYSML), "--profile", "strict", "--reqs", str(PILOT1_CSV), "--format", "json"),
        capture_output=True,
        text=True,
        check=False,
    )
    assert chk_proc.returncode == 0, chk_proc.stderr
    chk_json = json.loads(chk_proc.stdout)
    assert chk_json["passed"] is True

    # 3. `mh diff`
    diff_proc = subprocess.run(
        _mh_cmd("diff", str(PILOT1_SYSML), str(BROKEN_MH03), "--format", "json"),
        capture_output=True,
        text=True,
        check=False,
    )
    assert diff_proc.returncode == 0, diff_proc.stderr
    diff_json = json.loads(diff_proc.stdout)
    assert diff_json["has_changes"] is True

    # 4. `mh compile --bundle --reports`
    out_dir = tmp_path / "compiled_out"
    comp_proc = subprocess.run(
        _mh_cmd(
            "compile",
            str(PILOT2_SIGNED),
            "--out",
            str(out_dir),
            "--bundle",
            "--reqs",
            str(PILOT2_CSV),
            "--reports",
            "--format",
            "json",
        ),
        capture_output=True,
        text=True,
        check=False,
    )
    assert comp_proc.returncode == 0, comp_proc.stderr
    comp_json = json.loads(comp_proc.stdout)
    assert comp_json["validation_passed"] is True
    assert comp_json["bundled_mode"] is True
    assert comp_json["error_count"] == 0
    assert Path(comp_json["emitted_sysml"]).exists()
    assert Path(comp_json["excel_report"]).exists()
    assert Path(comp_json["html_report"]).exists()


def test_streamlit_ui_headless_apptest_all_4_tabs() -> None:
    """Verify ui/app.py headlessly via streamlit.testing.v1.AppTest (never launches a blocking server)."""
    at = AppTest.from_file(str(REPO_ROOT / "ui" / "app.py"), default_timeout=45)
    at.run()
    assert not at.exception, f"Initial Streamlit render raised: {at.exception}"
    assert len(at.tabs) == 4

    # Tab 1 default Mixed Demo should show 2 quarantined rows in an error banner
    assert any("Quarantine Queue" in err.value for err in at.error)

    # Sidebar: Load Pilot 1 Baseline into Gate 1
    at.button(key="btn_quick_p1").click().run()
    assert not at.exception, f"Load Pilot 1 raised: {at.exception}"
    assert at.session_state["signed_baseline"] is not None

    # Tab 2: Approve & Lock SHA-256, Compile Deterministic .sysml, and Run 5x Determinism Check
    at.button(key="btn_lock_sha256").click().run()
    assert not at.exception
    at.button(key="btn_compile_sysml").click().run()
    assert not at.exception, f"Compile button raised: {at.exception}"
    assert at.session_state["compiled_bundled_sha256"] != ""
    assert at.session_state["last_audit_report"].passed is True

    at.button(key="btn_det_check").click().run()
    assert not at.exception
    hashes = at.session_state["determinism_hashes"]
    assert len(hashes) == 5 and len(set(hashes)) == 1

    # Tab 3: Run Read-Only Audit on Golden Pilot 1 with Simulated Suspect Link
    at.radio(key="audit_profile").set_value("strict").run()
    at.checkbox(key="audit_sim_suspect").set_value(True).run()
    at.button(key="btn_run_audit").click().run()
    assert not at.exception, f"Audit button raised: {at.exception}"
    audit_rep = at.session_state["last_audit_report"]
    assert audit_rep.passed is False
    assert "MH-12" in audit_rep.failed_rule_ids
