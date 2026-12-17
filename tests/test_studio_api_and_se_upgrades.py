"""Phase 1 Verification — Smart Column Mapper, Studio REST API, What-If ECR Lab & `mh watch`."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

from pipeline.quality_gate import detect_column_mapping, load_requirements_csv_text
from service.api import create_http_server


def test_smart_doors_column_alias_mapper() -> None:
    doors_csv = (
        "Object Identifier,Derived From,Requirement Text,Safety Level,Verification Method,Subsystem,Rationale\n"
        "SYS-001,,While in FlightMode the Avionics shall transmit Alerts within 100 ms.,DAL-A,Test,Flight_SE,Safety critical.\n"
        "REQ-002,SYS-001,While in FlightMode the FMC shall send Alert to CAS within 80 ms.,DAL-A,Test,FMC_Team,Derived budget.\n"
    )
    mapping = detect_column_mapping(doors_csv.splitlines()[0].split(","))
    assert mapping["req_id"] == "Object Identifier"
    assert mapping["parent_req_id"] == "Derived From"
    assert mapping["text"] == "Requirement Text"
    assert mapping["dal"] == "Safety Level"
    assert mapping["verification_method"] == "Verification Method"
    assert mapping["owner"] == "Subsystem"
    assert mapping["rationale_note"] == "Rationale"

    rows = load_requirements_csv_text(doors_csv)
    assert len(rows) == 2
    assert rows[0].req_id == "SYS-001" and rows[0].dal == "DAL-A" and rows[0].owner == "Flight_SE"
    assert rows[1].parent_req_id == "SYS-001" and rows[1].verification_method == "Test"


def test_studio_rest_endpoints_preset_inspect_whatif_reports_and_watch(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parent.parent
    srv = create_http_server(host="127.0.0.1", port=0)
    host, port = srv.server_address[:2]
    base_url = f"http://{host}:{port}"
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    def _call(method: str, path: str, body: dict | None = None, binary: bool = False):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=40) as resp:
            raw = resp.read()
            return resp.status, (raw if binary else json.loads(raw.decode("utf-8")))

    try:
        # 1. Presets catalog
        st, presets = _call("GET", "/api/v1/presets")
        assert st == 200 and presets["ok"] is True
        assert any(p["id"] == "pilot3" for p in presets["projects"])
        assert len(presets["fault_samples"]) >= 12

        # 2. Load Pilot 3 workspace (full snapshot + TPM budgets + clickable elements)
        st, p3 = _call("POST", "/api/v1/preset/load", {"preset_id": "pilot3"})
        assert st == 200 and p3["ok"] is True
        snap = p3["snapshot"]
        assert snap["validation"]["passed"] is True
        assert len(snap["tpm_budgets"]) >= 8
        assert "gpmFlight" in snap["elements"]
        assert "L2-CCS-005" in snap["elements"]
        assert 'data-element-id="gpmFlight"' in snap["svgs"]["interconnection_ibd"]
        assert 'data-element-kind="req"' in snap["svgs"]["requirement_linkage"]

        # 3. Inspect a fault sample
        st, bad = _call("POST", "/api/v1/inspect", {"model_key": "fault:broken_mh03_backwards_conjugation.sysml", "profile": "general"})
        assert st == 200 and bad["validation"]["passed"] is False
        assert any(f["rule_id"] == "MH-03" for f in bad["validation"]["findings"])

        # 4. What-If ECR Simulator: Requirement drift -> Suspect Link + live proposed budget margin + Blast Radius
        st, ecr = _call(
            "POST",
            "/api/v1/what-if",
            {
                "model_key": "pilot3",
                "edited_req_id": "L2-CCS-005",
                "edited_req_text": "While operating in FlightMode the RDC_AirData shall publish AirDataFrame to GPM_Flight over dual-redundant ChannelA via ACS_A and ChannelB via ACS_B with transport latency <= 40 ms.",
            },
        )
        assert st == 200 and ecr["ok"] is True
        assert any(f["rule_id"] == "MH-12" and f["details"].get("suspect") for f in ecr["validation"]["findings"])
        assert len(ecr["word_diff"]) > 0
        assert len(ecr["proposed_budget_impact"]) >= 1
        assert ecr["proposed_budget_impact"][0]["passed"] is False  # 55 ms > proposed 40 ms!
        assert len(ecr["blast_radius"]["verification_cases_to_rerun"]) >= 3

        # 5. What-If Switch Failure Drill (disable ACS_B -> triggers MH-09 DAL-A SPOF!)
        st, spof = _call("POST", "/api/v1/what-if", {"model_key": "pilot2", "disable_switch": "ACS_B"})
        assert st == 200 and spof["ok"] is True
        assert any(f["rule_id"] == "MH-09" for f in spof["validation"]["findings"])

        # 6. Binary Excel & HTML reports
        st, xlsx_bytes = _call("POST", "/api/v1/reports", {"format": "xlsx", "model_key": "pilot1"}, binary=True)
        assert st == 200 and xlsx_bytes[:2] == b"PK"

        # 7. Watch scan & CLI `mh watch --once`
        watch_dir = tmp_path / "cameo_exports"
        watch_dir.mkdir()
        (watch_dir / "pilot1.sysml").write_text(
            (repo_root / "tests" / "golden" / "pilot1_fmc_cas.sysml").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        st, wres = _call("POST", "/api/v1/watch/scan", {"directory": str(watch_dir), "profile": "general"})
        assert st == 200 and wres["latest"]["name"] == "pilot1.sysml" and wres["snapshot"]["validation"]["passed"] is True

        proc = subprocess.run(
            [sys.executable, str(repo_root / "cli.py"), "watch", str(watch_dir), "--once"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0 and "PASS" in proc.stdout
    finally:
        srv.shutdown()
        srv.server_close()
