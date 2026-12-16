"""ModelHarness v2.1 — SE-Vee-Aligned MBSE Workbench Styling & View Helpers (`MH-SYS-12`, `SA-7`, `SE-5`, `SE-9`).

Extracted cleanly from `ui/app.py` so `ui/app.py` stays well under 750 lines while delivering:
- Executive Enterprise CSS & ISO/IEC/IEEE 15288 Technical Review Gate Ribbon (`SRR -> SFR/PDR -> CDR -> TRR/SVR`).
- Color-coded Requirement Anatomy & Slot Badges (`subject`, `state/mode`, `trigger triad`, `measurable bound`, `interface`).
- Inline Clarification Hold / Quarantine Queue table reconstruction (`SE-5`) for `st.data_editor` + `Re-Screen`.
- Domain Data Dictionary & Ontology Stereotype preview helpers.
"""

from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import TYPE_CHECKING, Any, Sequence

import yaml

from core.schemas import QualityScreeningResult, RequirementRow
from validation.blast_radius import BlastRadiusReport

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack

ENTERPRISE_CSS = """
<style>
/* Hide default Streamlit deploy bar & footer chrome */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background: transparent;
    height: 0.5rem;
}
[data-testid="stToolbar"] {visibility: hidden;}
[data-testid="stDecoration"] {display: none;}

/* Clean desktop container spacing */
.block-container {
    padding-top: 1.0rem !important;
    padding-bottom: 2.0rem !important;
    padding-left: 2.0rem !important;
    padding-right: 2.0rem !important;
    max-width: 1440px;
}

/* Executive Top Application Bar */
.mh-topbar {
    background: linear-gradient(135deg, #0B1F3A 0%, #132C4E 100%);
    color: #F8FAFC;
    padding: 15px 22px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.08);
    border-bottom: 3px solid #2563EB;
}
.mh-brand {
    display: flex;
    align-items: center;
    gap: 14px;
}
.mh-logo {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    background: #2563EB;
    color: #FFFFFF;
    font-weight: 700;
    font-size: 15px;
    display: flex;
    align-items: center;
    justify-content: center;
    letter-spacing: 0.5px;
}
.mh-title {
    font-size: 20px;
    font-weight: 700;
    color: #FFFFFF;
    line-height: 1.15;
    margin: 0;
}
.mh-subtitle {
    font-size: 12.5px;
    color: #CBD5E1;
    margin: 2px 0 0 0;
}
.mh-env-pill {
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(255, 255, 255, 0.22);
    color: #E2E8F0;
    padding: 6px 12px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.3px;
}

/* ISO/IEC/IEEE 15288 SE Vee Technical Review Gate Ribbon */
.mh-vee-ribbon {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin-bottom: 16px;
}
.mh-gate-pill {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-left: 4px solid #94A3B8;
    border-radius: 8px;
    padding: 8px 12px;
}
.mh-gate-pill.done {
    border-left-color: #059669;
    background: #F0FDF4;
}
.mh-gate-pill.active {
    border-left-color: #2563EB;
    background: #EFF6FF;
}
.mh-gate-pill.hold {
    border-left-color: #DC2626;
    background: #FEF2F2;
}
.mh-gate-code {
    font-size: 12px;
    font-weight: 700;
    color: #0F172A;
    display: flex;
    justify-content: space-between;
}
.mh-gate-desc {
    font-size: 11px;
    color: #475569;
    margin-top: 2px;
}

/* Refined Enterprise Tab Bar */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    border-bottom: 1px solid #CBD5E1;
    padding-bottom: 0;
    margin-bottom: 16px;
}
.stTabs [data-baseweb="tab"] {
    background-color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 10px 16px;
    color: #475569;
    font-weight: 600;
    font-size: 13.5px;
}
.stTabs [aria-selected="true"] {
    color: #0F172A !important;
    border-bottom: 2px solid #1D4ED8 !important;
    background-color: #FFFFFF !important;
    border-radius: 6px 6px 0 0;
}

/* Crisp Metric Cards */
[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #1D4ED8;
    border-radius: 8px;
    padding: 12px 16px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
[data-testid="stMetricLabel"] {
    color: #475569 !important;
    font-size: 11.5px !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.4px;
}
[data-testid="stMetricValue"] {
    color: #0F172A !important;
    font-size: 25px !important;
    font-weight: 700 !important;
}

/* Section Headers & Badges */
.mh-sec-head {
    font-size: 17px;
    font-weight: 700;
    color: #0F172A;
    margin: 4px 0 2px 0;
}
.mh-sec-sub {
    font-size: 13px;
    color: #475569;
    margin: 0 0 12px 0;
}
.mh-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 13px 16px;
    margin-bottom: 10px;
}
.mh-status-ok {
    background: #ECFDF5;
    border: 1px solid #A7F3D0;
    border-left: 4px solid #059669;
    color: #065F46;
    border-radius: 6px;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: 500;
    margin: 8px 0 12px 0;
}
.mh-slot-badge {
    display: inline-block;
    padding: 2px 8px;
    margin: 2px 4px 2px 0;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 600;
}
.mh-slot-ok {
    background: #DBEAFE;
    color: #1E40AF;
    border: 1px solid #93C5FD;
}
.mh-slot-miss {
    background: #FEE2E2;
    color: #991B1B;
    border: 1px solid #FCA5A5;
}
.mh-svg-wrap {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    padding: 10px;
    margin-bottom: 14px;
}
.mh-sidebar-brand {
    font-size: 18px;
    font-weight: 700;
    color: #0F172A;
    margin-bottom: 2px;
}
.mh-sidebar-cap {
    font-size: 12px;
    color: #475569;
    line-height: 1.4;
    margin-bottom: 10px;
}

section[data-testid="stSidebar"] {
    background-color: #EEF2F7;
    border-right: 1px solid #CBD5E1;
}
section[data-testid="stSidebar"] .stButton button {
    width: 100%;
    text-align: left;
    justify-content: flex-start;
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    color: #0F172A;
    font-weight: 500;
}
.stButton button[kind="primary"] {
    background-color: #1D4ED8;
    border-color: #1D4ED8;
    color: #FFFFFF;
    font-weight: 600;
    border-radius: 6px;
}
</style>
"""


def render_svg_card_html(svg_xml: str) -> str:
    """Embed a pure-Python SVG via base64 `<img>` so Streamlit's Markdown/DOMPurify never strips `<defs>` arrowheads."""
    b64 = base64.b64encode(svg_xml.encode("utf-8")).decode("ascii")
    return (
        f'<div class="mh-svg-wrap">'
        f'<img src="data:image/svg+xml;base64,{b64}" alt="MBSE Architecture SVG" '
        f'style="width:100%;height:auto;display:block;"/></div>'
    )


def render_se_vee_gate_ribbon_html(
    *,
    srr_ready: int,
    srr_held: int,
    sfr_frozen: bool,
    cdr_compiled: bool,
    svr_passed: bool | None,
) -> str:
    """Render the top ISO/IEC/IEEE 15288 Systems Engineering Vee Technical Review Gate Ribbon."""
    srr_cls = "hold" if srr_held > 0 else ("done" if srr_ready > 0 else "active")
    srr_tag = f"{srr_ready} Ready / {srr_held} Held" if (srr_ready or srr_held) else "Pending"

    sfr_cls = "done" if sfr_frozen else ("active" if srr_ready > 0 else "")
    sfr_tag = "CCB Frozen (SHA-256)" if sfr_frozen else "Draft Allocation"

    cdr_cls = "done" if cdr_compiled else ("active" if sfr_frozen else "")
    cdr_tag = "Synthesized" if cdr_compiled else "Awaiting Freeze"

    if svr_passed is True:
        svr_cls, svr_tag = "done", "CLOSED / PASS"
    elif svr_passed is False:
        svr_cls, svr_tag = "hold", "FINDINGS OPEN"
    else:
        svr_cls, svr_tag = "", "Awaiting Audit"

    items = [
        ("SRR", "Left-Vee: Specification Quality & Anatomy", srr_cls, srr_tag),
        ("SFR / PDR", "Left-Vee -> Apex: Allocation & CCB Freeze", sfr_cls, sfr_tag),
        ("CDR", "Vee Apex: SysML v2 Synthesis & Cameo Merge", cdr_cls, cdr_tag),
        ("TRR / SVR", "Right-Vee: Formal Verification & V-Closure", svr_cls, svr_tag),
    ]
    cards = []
    for code, desc, cls, tag in items:
        cards.append(
            f'<div class="mh-gate-pill {cls}">'
            f'<div class="mh-gate-code"><span>{html.escape(code)}</span><span>{html.escape(tag)}</span></div>'
            f'<div class="mh-gate-desc">{html.escape(desc)}</div>'
            f"</div>"
        )
    return f'<div class="mh-vee-ribbon">{"".join(cards)}</div>'


def render_slot_badges_html(screened: Sequence[QualityScreeningResult]) -> str:
    """Render compact color-coded Requirement Anatomy Slot badges for the first 6 screened rows."""
    chunks: list[str] = []
    for r in list(screened)[:6]:
        ok_pills = "".join(
            f'<span class="mh-slot-badge mh-slot-ok">&#10003; {html.escape(s)}</span>'
            for s in r.populated_slots
        )
        miss_pills = "".join(
            f'<span class="mh-slot-badge mh-slot-miss">&#10007; {html.escape(s)}</span>'
            for s in r.missing_slots
        )
        cat = r.inferred_category or r.ears_pattern
        tier = f" &bull; {html.escape(r.spec_level)}" if r.spec_level else ""
        chunks.append(
            f'<div class="mh-card" style="padding:9px 13px; margin-bottom:7px;">'
            f'<div style="font-size:12px; font-weight:700; color:#0F172A; margin-bottom:4px;">'
            f'{html.escape(r.req_id)} <span style="color:#2563EB; font-weight:600;">[{html.escape(cat)}{tier}]</span>'
            f"</div>"
            f'<div>{ok_pills}{miss_pills or ""}</div>'
            f"</div>"
        )
    return "".join(chunks)


def build_editable_quarantine_rows(quarantined: Sequence[QualityScreeningResult]) -> list[dict[str, str]]:
    """Convert quarantined screening results into inline-editable rows for `st.data_editor` (`SE-5`)."""
    return [
        {
            "Req ID": q.req_id,
            "Parent ID": q.parent_req_id or "",
            "Assurance (DAL)": q.dal,
            "V&V Method": q.verification_method,
            "Owner": q.owner,
            "Category": q.inferred_category,
            "Requirement Text": q.raw_text,
            "Clarification Needed": " | ".join(q.remediation_hints or q.quarantine_reasons),
        }
        for q in quarantined
    ]


def merge_inline_quarantine_edits(
    original_rows: Sequence[RequirementRow],
    edited_q_rows: Sequence[dict[str, Any]],
) -> list[RequirementRow]:
    """Overlay engineer inline fixes from the Clarification Hold `st.data_editor` back onto `original_rows` (`SE-5`)."""
    edits_by_id: dict[str, dict[str, Any]] = {
        str(r.get("Req ID") or "").strip(): r for r in edited_q_rows if str(r.get("Req ID") or "").strip()
    }
    merged: list[RequirementRow] = []
    seen_ids: set[str] = set()
    for orig in original_rows:
        rid = orig.req_id.strip()
        seen_ids.add(rid)
        if rid in edits_by_id:
            ed = edits_by_id[rid]
            merged.append(
                orig.model_copy(
                    update={
                        "parent_req_id": str(ed.get("Parent ID") or "").strip() or None,
                        "dal": str(ed.get("Assurance (DAL)") or "").strip(),
                        "verification_method": str(ed.get("V&V Method") or "").strip(),
                        "owner": str(ed.get("Owner") or "").strip(),
                        "category": str(ed.get("Category") or orig.category).strip(),
                        "text": str(ed.get("Requirement Text") or "").strip(),
                    }
                )
            )
        else:
            merged.append(orig)
    return merged


def load_pack_dictionary_rows(pack: GovernancePack) -> list[dict[str, str]]:
    """Return canonical Domain Data Dictionary rows from `pack.glossary_path`."""
    gpath: Path = pack.glossary_path
    if not gpath.is_file():
        return []
    data = yaml.safe_load(gpath.read_text(encoding="utf-8")) or {}
    out: list[dict[str, str]] = []
    for ent in data.get("entities", []):
        out.append(
            {
                "Canonical Element": str(ent.get("canonical_id", "")),
                "Boundary Role": str(ent.get("role", "internal")),
                "SysML Base Type": str(ent.get("library_type", "LRU")).split("::")[-1],
                "Recognized Aliases": ", ".join(str(a) for a in ent.get("aliases", [])[:4]),
            }
        )
    return out


def render_blast_radius_cards_html(blast: BlastRadiusReport) -> str:
    """Render concise Systems Engineering Downstream V&V Re-Test Blast-Radius cards (`MH-SYS-09`)."""
    ver_items = (
        ", ".join(f"{v['verifier']} ({v['req_id']} / {v['method']})" for v in blast.verification_cases_to_rerun)
        or "None"
    )
    parts_str = ", ".join(blast.impacted_parts) or "None"
    flows_str = ", ".join(blast.impacted_ports_and_flows[:4]) or "None"
    reqs_str = ", ".join(blast.impacted_requirements) or "None"
    return (
        f'<div class="mh-card">'
        f'<div style="font-size:13.5px; font-weight:700; color:#991B1B; margin-bottom:6px;">'
        f"CCB Change Impact &amp; Downstream V&amp;V Re-Test Blast Radius ({blast.total_impacted_items} Artifacts Impacted)"
        f"</div>"
        f'<div style="font-size:12.5px; color:#1E293B; line-height:1.55;">'
        f"<strong>Impacted Specification Chain:</strong> {html.escape(reqs_str)}<br/>"
        f"<strong>Impacted Subsystems / LRUs:</strong> {html.escape(parts_str)}<br/>"
        f"<strong>Impacted ICD Flows:</strong> {html.escape(flows_str)}<br/>"
        f"<strong>V&amp;V Cases Requiring Re-Execution:</strong> {html.escape(ver_items)}"
        f"</div></div>"
    )


# ---------------------------------------------------------------------------
# Workbench Session State, Preset Loaders & Compilation Controller Helpers
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
INPUTS_DIR = REPO_ROOT / "tests" / "inputs"
GOLDEN_DIR = REPO_ROOT / "tests" / "golden"
BROKEN_DIR = REPO_ROOT / "tests" / "broken_models"

PRESET_CSVS: dict[str, Path] = {
    "Mixed Screening Demo (7 Requirements)": INPUTS_DIR / "demo_mixed_reqs.csv",
    "Pilot 1 — Flight Alert System (FMC -> CAS)": INPUTS_DIR / "pilot1_reqs.csv",
    "Pilot 2 — ARINC 664 IMA Platform (7 Requirements)": INPUTS_DIR / "pilot2_reqs.csv",
    "Pilot 3 — 8-LRU Multi-Category Common Core System (9 Requirements)": INPUTS_DIR / "pilot3_ccs_reqs.csv",
}

PRESET_SIGNED: dict[str, tuple[Path, Path, str, str]] = {
    "Pilot 1 (FMC -> CAS)": (
        INPUTS_DIR / "pilot1_signed.json",
        INPUTS_DIR / "pilot1_reqs.csv",
        "ears_incose_default",
        "Pilot 1 — Flight Alert System (FMC -> CAS)",
    ),
    "Pilot 2 (ARINC 664 IMA)": (
        INPUTS_DIR / "pilot2_signed.json",
        INPUTS_DIR / "pilot2_reqs.csv",
        "ears_incose_default",
        "Pilot 2 — ARINC 664 IMA Platform (7 Requirements)",
    ),
    "Pilot 3 (8-LRU Modular Avionics)": (
        INPUTS_DIR / "pilot3_ccs_signed.json",
        INPUTS_DIR / "pilot3_ccs_reqs.csv",
        "structured_slot_profile",
        "Pilot 3 — 8-LRU Multi-Category Common Core System (9 Requirements)",
    ),
}


def replace_audit_loaded(session_state: Any, new_loaded: Any) -> None:
    prev = session_state.get("last_audit_loaded")
    if prev is not None and prev is not new_loaded and hasattr(prev, "close"):
        prev.close()
    session_state["last_audit_loaded"] = new_loaded


def init_workbench_state(session_state: Any) -> None:
    defaults: dict[str, Any] = {
        "active_pack_id": "ears_incose_default",
        "active_projection": "vanilla",
        "slot_profile": "standard",
        "baseline_merge_choice": "Greenfield Build (No Existing .sysml Baseline)",
        "working_rows": None,
        "working_dataset_key": "",
        "screened_passed": [],
        "screened_quarantined": [],
        "gate_session": None,
        "signed_baseline": None,
        "compiled_standard_sysml": "",
        "compiled_bundled_sysml": "",
        "compiled_standard_sha256": "",
        "compiled_bundled_sha256": "",
        "compiled_libraries_zip": b"",
        "compiled_package_name": "",
        "compiled_temp_path": "",
        "compiled_reqs_csv_path": "",
        "determinism_hashes": [],
        "last_audit_loaded": None,
        "last_audit_report": None,
        "last_audit_csv_path": None,
        "last_blast_radius": None,
    }
    for key, val in defaults.items():
        if key not in session_state:
            session_state[key] = val


def load_preset_into_gate(session_state: Any, label: str) -> None:
    from core.pack_loader import PackRegistry
    from core.schemas import SignedBaseline
    from pipeline.human_gate import Gate1Session
    from pipeline.quality_gate import load_requirements_file, screen_batch

    signed_path, csv_path, pack_id, csv_label = PRESET_SIGNED[label]
    pack = PackRegistry.load(pack_id)
    baseline = SignedBaseline.model_validate_json(signed_path.read_text(encoding="utf-8"))
    rows = load_requirements_file(csv_path)
    passed, quarantined = screen_batch(rows, pack=pack)
    eff_pack_sha = baseline.pack_sha256 or ("" if pack_id == "ears_incose_default" else pack.pack_sha256)
    session_state["active_pack_id"] = pack_id
    session_state["sb_pack_select"] = pack_id
    session_state["active_projection"] = pack.ontology.projection_mode
    session_state["sb_projection_select"] = pack.ontology.projection_mode
    session_state["tab1_preset"] = csv_label
    session_state["working_rows"] = rows
    session_state["working_dataset_key"] = f"preset:{csv_label}"
    session_state["screened_passed"] = passed
    session_state["screened_quarantined"] = quarantined
    session_state["gate_session"] = Gate1Session.from_extraction(
        package_name=baseline.package_name,
        soi_name=baseline.soi_name,
        extracted_bundles=baseline.bundles,
        layer0_quarantined_ids=[q.req_id for q in quarantined],
        pack_id=pack.pack_id,
        pack_sha256=eff_pack_sha,
    )
    session_state["signed_baseline"] = baseline
    session_state["compiled_reqs_csv_path"] = str(csv_path)


def compile_signed_baseline_for_ui(
    session_state: Any,
    baseline: Any,
    *,
    reqs_csv: Path | None = None,
    pack_id: str = "ears_incose_default",
    projection_mode: Any = None,
    baseline_sysml_path: Path | None = None,
) -> None:
    import tempfile

    from core.assembler import assemble_signed_baseline
    from core.baseline_merger import merge_baseline_with_delta
    from core.emitter import build_shared_libraries_zip, emit_and_hash, write_canonical_utf8_lf
    from core.pack_loader import PackRegistry
    from core.parser_adapter import load_sysml_model
    from pipeline.adt.engine import ADTEngine
    from validation.rules import validate_loaded_model

    is_legacy = (
        pack_id == "ears_incose_default"
        and not baseline.pack_sha256
        and baseline_sysml_path is None
        and (projection_mode in (None, "vanilla"))
    )
    pack = None if is_legacy else PackRegistry.load(pack_id)
    adt = ADTEngine(auto_compile=False) if pack is None else ADTEngine.from_pack(pack)

    if baseline_sysml_path is not None and baseline_sysml_path.is_file():
        assembled = merge_baseline_with_delta(baseline_sysml_path, baseline, pack=pack, adt_engine=adt, strict_adt=True)
    else:
        assembled = assemble_signed_baseline(baseline, pack=pack, adt_engine=adt, strict_adt=True)

    std_text, std_sha = emit_and_hash(
        assembled.graph, bundle_libraries=False, pack=pack, projection_mode=projection_mode
    )
    bnd_text, bnd_sha = emit_and_hash(
        assembled.graph, bundle_libraries=True, pack=pack, projection_mode=projection_mode
    )

    tmp_dir = Path(tempfile.gettempdir()) / "modelharness_ui_artifacts"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    out_file = write_canonical_utf8_lf(tmp_dir / f"{assembled.graph.package_name}_bundled.sysml", bnd_text)

    loaded = load_sysml_model(out_file, include_workspace_libraries=False)
    report = validate_loaded_model(loaded, profile="strict", reqs_csv_path=reqs_csv, pack=pack)

    session_state["compiled_standard_sysml"] = std_text
    session_state["compiled_bundled_sysml"] = bnd_text
    session_state["compiled_standard_sha256"] = std_sha
    session_state["compiled_bundled_sha256"] = bnd_sha
    session_state["compiled_libraries_zip"] = build_shared_libraries_zip(pack)
    session_state["compiled_package_name"] = assembled.graph.package_name
    session_state["compiled_temp_path"] = str(out_file)
    replace_audit_loaded(session_state, loaded)
    session_state["last_audit_report"] = report
    session_state["last_audit_csv_path"] = str(reqs_csv) if reqs_csv else None
