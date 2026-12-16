"""ModelHarness v2.1 — Minimal CATIA Magic / Cameo-Style MBSE Workbench Helpers (`ui/view_helpers.py`).

Follows Dassault CATIA Magic / Cameo Systems Modeler desktop engineering UX principles:
- Crisp steel-blue (`#005686`) & neutral CAD gray (`#F4F6F8` / `#E8ECF1`) palette, sharp 2-3px borders, dense tabular layout.
- Live Left Containment Tree (`📦 Package -> 📁 Requirements / Logical / Physical / Verification`).
- Progressive disclosure: internal hashes, repeatability checks, and raw JSON stay tucked inside Options.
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
/* Hide Streamlit web chrome for desktop CAD/MBSE feel */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background: transparent;
    height: 0.25rem;
}
[data-testid="stToolbar"] {visibility: hidden;}
[data-testid="stDecoration"] {display: none;}

/* Tight desktop engineering workspace spacing */
.block-container {
    padding-top: 0.55rem !important;
    padding-bottom: 1.25rem !important;
    padding-left: 1.25rem !important;
    padding-right: 1.25rem !important;
    max-width: 1600px;
}

/* CATIA / 3DEXPERIENCE Slim Top Command Bar (36px, zero hero fluff) */
.catia-cmdbar {
    background: #003E63;
    border-bottom: 2px solid #005686;
    color: #F8FAFC;
    padding: 7px 14px;
    border-radius: 3px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;
    font-size: 12.5px;
}
.catia-cmd-left {
    display: flex;
    align-items: center;
    gap: 10px;
}
.catia-badge {
    background: #005686;
    border: 1px solid #3888B8;
    color: #FFFFFF;
    font-weight: 700;
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 2px;
    letter-spacing: 0.4px;
    font-family: Consolas, monospace;
}
.catia-appname {
    font-weight: 700;
    font-size: 13.5px;
    color: #FFFFFF;
}
.catia-sep {
    color: #6488A4;
}
.catia-pkg {
    font-family: Consolas, monospace;
    font-size: 12px;
    color: #CBD5E1;
}
.catia-status-strip {
    display: flex;
    align-items: center;
    gap: 10px;
    font-family: Consolas, monospace;
    font-size: 11.5px;
}
.catia-pill-ok {
    background: #0E4F35;
    border: 1px solid #1E8E5E;
    color: #D1FAE5;
    padding: 2px 8px;
    border-radius: 2px;
    font-weight: 600;
}
.catia-pill-hold {
    background: #69191E;
    border: 1px solid #C83E46;
    color: #FEE2E2;
    padding: 2px 8px;
    border-radius: 2px;
    font-weight: 600;
}
.catia-pill-neutral {
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(255, 255, 255, 0.20);
    color: #E2E8F0;
    padding: 2px 8px;
    border-radius: 2px;
}

/* Cameo Document / Diagram Tab Strip */
.stTabs [data-baseweb="tab-list"] {
    gap: 2px;
    background: #E4E9EF;
    border: 1px solid #C6D0DC;
    border-bottom: none;
    padding: 3px 4px 0 4px;
    border-radius: 3px 3px 0 0;
    margin-bottom: 10px;
}
.stTabs [data-baseweb="tab"] {
    background-color: #EDF1F5;
    border: 1px solid #CBD4DF;
    border-bottom: none;
    border-radius: 2px 2px 0 0;
    padding: 6px 14px;
    color: #334155;
    font-weight: 600;
    font-size: 12.5px;
    height: 32px;
}
.stTabs [aria-selected="true"] {
    color: #003E63 !important;
    background-color: #FFFFFF !important;
    border-top: 2px solid #005686 !important;
}

/* Compact Engineering Panels & Property Sheets */
.catia-panel {
    background: #FFFFFF;
    border: 1px solid #C8D1DC;
    border-radius: 3px;
    padding: 9px 12px;
    margin-bottom: 8px;
}
.catia-panel-hdr {
    font-size: 12px;
    font-weight: 700;
    color: #003E63;
    text-transform: uppercase;
    letter-spacing: 0.3px;
    border-bottom: 1px solid #E2E8F0;
    padding-bottom: 5px;
    margin-bottom: 7px;
    display: flex;
    justify-content: space-between;
}
.catia-summary-bar {
    background: #FFFFFF;
    border: 1px solid #C8D1DC;
    border-left: 3px solid #005686;
    border-radius: 2px;
    padding: 6px 12px;
    font-size: 12.5px;
    color: #1E293B;
    margin-bottom: 8px;
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    align-items: center;
}
.catia-svg-canvas {
    background: #FFFFFF;
    border: 1px solid #C8D1DC;
    border-radius: 3px;
    padding: 10px;
}

/* Left Containment Tree Dock (Cameo Browser Style) */
section[data-testid="stSidebar"] {
    background-color: #E8ECF1;
    border-right: 1px solid #C2CCD8;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 0.7rem !important;
    padding-left: 0.85rem !important;
    padding-right: 0.85rem !important;
}
.catia-dock-hdr {
    background: #D8E0E9;
    border: 1px solid #BCC7D4;
    color: #0F172A;
    font-size: 11.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    padding: 4px 8px;
    border-radius: 2px;
    margin: 6px 0 6px 0;
}
.catia-tree-box {
    background: #FFFFFF;
    border: 1px solid #C4CEDB;
    border-radius: 2px;
    padding: 7px 9px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 11.5px;
    line-height: 1.55;
    color: #1E293B;
    max-height: 360px;
    overflow-y: auto;
    margin-bottom: 8px;
}
.catia-tree-pkg {
    font-weight: 700;
    color: #003E63;
}
.catia-tree-folder {
    font-weight: 700;
    color: #334155;
    margin-top: 4px;
}
.catia-tree-item {
    padding-left: 12px;
    color: #1E293B;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.catia-stereo {
    color: #005686;
}
section[data-testid="stSidebar"] .stButton button {
    width: 100%;
    text-align: left;
    justify-content: flex-start;
    background-color: #FFFFFF;
    border: 1px solid #C4CEDB;
    border-radius: 2px;
    color: #1E293B;
    font-size: 12px;
    font-weight: 600;
    padding: 4px 10px;
    min-height: 30px;
}
.stButton button {
    border-radius: 2px !important;
    font-size: 12.5px !important;
    min-height: 32px !important;
}
.stButton button[kind="primary"] {
    background-color: #005686 !important;
    border-color: #00466E !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
}
</style>
"""


def render_catia_command_bar_html(
    *,
    package_name: str,
    element_count: int | None,
    audit_passed: bool | None,
    error_count: int,
    ready_count: int,
    held_count: int,
) -> str:
    """Render a single compact 36px CATIA / Cameo top toolbar without marketing clutter."""
    elem_pill = (
        f'<span class="catia-pill-neutral">Elements: {element_count} / 500</span>'
        if element_count is not None
        else f'<span class="catia-pill-neutral">Specs: {ready_count} OK / {held_count} Hold</span>'
    )
    if audit_passed is True:
        val_pill = '<span class="catia-pill-ok">Validation: PASS</span>'
    elif audit_passed is False:
        val_pill = f'<span class="catia-pill-hold">Validation: {error_count} Error(s)</span>'
    elif held_count > 0:
        val_pill = f'<span class="catia-pill-hold">Hold Queue: {held_count}</span>'
    else:
        val_pill = '<span class="catia-pill-neutral">Ready</span>'

    return (
        f'<div class="catia-cmdbar">'
        f'<div class="catia-cmd-left">'
        f'<span class="catia-badge">MBSE</span>'
        f'<span class="catia-appname">ModelHarness</span>'
        f'<span class="catia-sep">|</span>'
        f'<span class="catia-pkg">{html.escape(package_name)}</span>'
        f"</div>"
        f'<div class="catia-status-strip">{elem_pill}{val_pill}</div>'
        f"</div>"
    )


def render_containment_tree_html(
    *,
    package_name: str,
    loaded: Any | None,
    gate: Any | None,
    screened_passed: Sequence[QualityScreeningResult],
    screened_quarantined: Sequence[QualityScreeningResult],
) -> str:
    """Render a Cameo-style Containment Tree in the left dock showing real packages & SysML stereotypes."""
    lines: list[str] = [f'<div class="catia-tree-pkg">&#9662; &#128230; {html.escape(package_name)}</div>']

    if loaded is not None and getattr(loaded, "requirements", None):
        reqs = sorted(loaded.requirements, key=lambda r: r.req_id)
        acts = sorted([a for a in loaded.actions if not a.is_definition], key=lambda a: a.name)
        states = sorted([s for s in loaded.states if s.is_definition], key=lambda s: s.name)
        items = sorted(loaded.item_defs, key=lambda i: i.name)
        containers = {loaded.context_container_name, loaded.logical_container_name}
        parts = sorted(
            [p for p in loaded.parts if not p.is_definition and p.name and p.name not in containers],
            key=lambda p: p.name,
        )
        ports = sorted(loaded.port_defs, key=lambda p: p.name)
        vers = sorted(loaded.verifies, key=lambda v: v.verifier_qname)

        lines.append(f'<div class="catia-tree-folder">&#9662; Requirements ({len(reqs)})</div>')
        for r in reqs[:7]:
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">&laquo;requirement&raquo;</span> {html.escape(r.req_id)}</div>'
            )
        if len(reqs) > 7:
            lines.append(f'<div class="catia-tree-item" style="color:#64748B;">+ {len(reqs) - 7} more...</div>')

        lines.append(f'<div class="catia-tree-folder">&#9662; Logical ({len(states) + len(acts) + len(items)})</div>')
        for s in states[:2]:
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">&laquo;stateMachine&raquo;</span> {html.escape(s.name)}</div>'
            )
        for a in acts[:4]:
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">&laquo;action&raquo;</span> {html.escape(a.name)}</div>'
            )
        for it in items[:3]:
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">&laquo;item&raquo;</span> {html.escape(it.name)}</div>'
            )

        lines.append(f'<div class="catia-tree-folder">&#9662; Physical ({len(parts)} blocks, {len(ports)} ports)</div>')
        for pt in parts[:7]:
            st_tag = "&laquo;external&raquo;" if pt.is_external else ("&laquo;switch&raquo;" if pt.is_switch else "&laquo;block&raquo;")
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">{st_tag}</span> {html.escape(pt.name)}</div>'
            )
        for pd in ports[:3]:
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">&laquo;portDef&raquo;</span> {html.escape(pd.name)}</div>'
            )

        lines.append(f'<div class="catia-tree-folder">&#9662; Verification ({len(vers)})</div>')
        for v in vers[:4]:
            vshort = v.verifier_qname.split("::")[-1]
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">&laquo;verify&raquo;</span> {html.escape(vshort)}</div>'
            )
    elif gate is not None and gate.bundles:
        rids = sorted(gate.bundles.keys())
        lines.append(f'<div class="catia-tree-folder">&#9662; Allocated Requirements ({len(rids)})</div>')
        for rid in rids[:9]:
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">&laquo;requirement&raquo;</span> {html.escape(rid)}</div>'
            )
    else:
        lines.append(f'<div class="catia-tree-folder">&#9662; Draft Table ({len(screened_passed)} OK, {len(screened_quarantined)} Hold)</div>')
        for q in list(screened_quarantined)[:4]:
            lines.append(
                f'<div class="catia-tree-item" style="color:#991B1B;">&#9888; {html.escape(q.req_id)}</div>'
            )
        for p in list(screened_passed)[:6]:
            lines.append(
                f'<div class="catia-tree-item"><span class="catia-stereo">&laquo;req&raquo;</span> {html.escape(p.req_id)}</div>'
            )

    return f'<div class="catia-tree-box">{"".join(lines)}</div>'


def render_svg_card_html(svg_xml: str) -> str:
    """Embed a pure-Python SVG via base64 `<img>` inside a crisp Cameo diagram canvas."""
    b64 = base64.b64encode(svg_xml.encode("utf-8")).decode("ascii")
    return (
        f'<div class="catia-svg-canvas">'
        f'<img src="data:image/svg+xml;base64,{b64}" alt="SysML v2 Diagram" '
        f'style="width:100%;height:auto;display:block;"/></div>'
    )


def build_editable_quarantine_rows(quarantined: Sequence[QualityScreeningResult]) -> list[dict[str, str]]:
    """Convert held screening results into inline-editable rows for `st.data_editor` (`SE-5`)."""
    return [
        {
            "Req ID": q.req_id,
            "Parent ID": q.parent_req_id or "",
            "Assurance (DAL)": q.dal,
            "V&V Method": q.verification_method,
            "Owner": q.owner,
            "Category": q.inferred_category,
            "Requirement Text": q.raw_text,
            "Issue": " | ".join(q.remediation_hints or q.quarantine_reasons),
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
    for orig in original_rows:
        rid = orig.req_id.strip()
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
    return [
        {
            "Block / Actor": str(ent.get("canonical_id", "")),
            "Role": str(ent.get("role", "internal")),
            "Base Stereotype": str(ent.get("library_type", "LRU")).split("::")[-1],
            "Aliases": ", ".join(str(a) for a in ent.get("aliases", [])[:4]),
        }
        for ent in data.get("entities", [])
    ]


def render_blast_radius_cards_html(blast: BlastRadiusReport) -> str:
    """Render a compact Cameo-style Impacted Elements & Verification Cases summary table."""
    ver_items = (
        ", ".join(f"{v['verifier']} ({v['req_id']})" for v in blast.verification_cases_to_rerun)
        or "None"
    )
    parts_str = ", ".join(blast.impacted_parts) or "None"
    flows_str = ", ".join(blast.impacted_ports_and_flows[:4]) or "None"
    reqs_str = ", ".join(blast.impacted_requirements) or "None"
    return (
        f'<div class="catia-panel">'
        f'<div class="catia-panel-hdr"><span>Suspect Link &amp; Change Impact Analysis</span>'
        f"<span>{blast.total_impacted_items} Impacted Elements</span></div>"
        f'<div style="font-size:12px; color:#1E293B; line-height:1.55;">'
        f"<strong>Requirements:</strong> <code>{html.escape(reqs_str)}</code> &nbsp;|&nbsp; "
        f"<strong>Blocks / LRUs:</strong> <code>{html.escape(parts_str)}</code><br/>"
        f"<strong>Flows / Ports:</strong> <code>{html.escape(flows_str)}</code><br/>"
        f"<strong>Verification Cases to Re-Run:</strong> <code>{html.escape(ver_items)}</code>"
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
    "Incoming Draft Specs (7 Rows — 2 Issues)": INPUTS_DIR / "demo_mixed_reqs.csv",
    "Flight Alert System (FMC -> CAS)": INPUTS_DIR / "pilot1_reqs.csv",
    "ARINC 664 IMA Platform (7 Reqs)": INPUTS_DIR / "pilot2_reqs.csv",
    "Common Core Avionics (8 LRUs, 9 Reqs)": INPUTS_DIR / "pilot3_ccs_reqs.csv",
}

PRESET_SIGNED: dict[str, tuple[Path, Path, str, str]] = {
    "Pilot 1 (FMC -> CAS)": (
        INPUTS_DIR / "pilot1_signed.json",
        INPUTS_DIR / "pilot1_reqs.csv",
        "ears_incose_default",
        "Flight Alert System (FMC -> CAS)",
    ),
    "Pilot 2 (ARINC 664 IMA)": (
        INPUTS_DIR / "pilot2_signed.json",
        INPUTS_DIR / "pilot2_reqs.csv",
        "ears_incose_default",
        "ARINC 664 IMA Platform (7 Reqs)",
    ),
    "Pilot 3 (8-LRU Modular Avionics)": (
        INPUTS_DIR / "pilot3_ccs_signed.json",
        INPUTS_DIR / "pilot3_ccs_reqs.csv",
        "structured_slot_profile",
        "Common Core Avionics (8 LRUs, 9 Reqs)",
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
    # Auto-build the loaded reference project so the Containment Tree, SysML View & Diagrams populate immediately!
    compile_signed_baseline_for_ui(
        session_state,
        baseline,
        reqs_csv=csv_path,
        pack_id=pack_id,
        projection_mode=pack.ontology.projection_mode,
    )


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
