"""ModelHarness v2.1 — Modern MBSE Engineering Workbench Helpers (`ui/view_helpers.py`).

Clean, high-contrast engineering studio UI helpers for `ui/app.py`:
- Crisp navy-steel command bar, 4-stage SE Vee workflow stepper & KPI cards.
- Native collapsible `<details>` Left Containment Tree (zero clipping, full element visibility).
- Typed `st.data_editor` DataFrame builders so empty allocation/budget grids keep clean headers.
- Fingerprint-cached Excel & HTML report generation (instant tab switching, zero per-click overhead).
- Clean HTML cards for Quarantine remediation, Requirement Context + RAG Citations, Blast Radius, and Diffs.
"""

from __future__ import annotations

import base64
import hashlib
import html
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any, Sequence

import pandas as pd
import yaml

from core.schemas import IntentBundle, QualityScreeningResult, RequirementRow
from validation.blast_radius import BlastRadiusReport
from validation.reports import generate_excel_report, generate_html_report

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack
    from validation.semantic_diff import SemanticDiffReport

ENTERPRISE_CSS = """
<style>
/* Clean studio chrome while keeping Streamlit's sidebar expand/collapse toggle accessible */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
[data-testid="stDecoration"] {display: none;}
header[data-testid="stHeader"] {
    background: transparent;
    height: 2.2rem;
}
[data-testid="stToolbarActions"] {visibility: hidden;}
[data-testid="stAppDeployButton"] {display: none;}

/* Crisp engineering workspace container */
.block-container {
    padding-top: 1.65rem !important;
    padding-bottom: 1.5rem !important;
    padding-left: 1.4rem !important;
    padding-right: 1.4rem !important;
    max-width: 1620px;
}

/* Top Command Bar */
.mh-cmdbar {
    background: linear-gradient(95deg, #0B2545 0%, #004E7C 100%);
    border: 1px solid #0B3A5E;
    color: #F8FAFC;
    padding: 10px 16px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 10px;
    box-shadow: 0 2px 8px rgba(11, 37, 69, 0.12);
}
.mh-cmd-left {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
}
.mh-badge {
    background: #0EA5E9;
    color: #082F49;
    font-weight: 800;
    font-size: 11px;
    padding: 3px 8px;
    border-radius: 5px;
    letter-spacing: 0.5px;
    font-family: Consolas, monospace;
}
.mh-appname {
    font-weight: 700;
    font-size: 15px;
    color: #FFFFFF;
    letter-spacing: -0.2px;
}
.mh-sep { color: rgba(255, 255, 255, 0.35); }
.mh-pkg {
    font-family: Consolas, monospace;
    font-size: 12.5px;
    color: #E0F2FE;
    background: rgba(255, 255, 255, 0.10);
    padding: 2px 8px;
    border-radius: 4px;
}
.mh-status-strip {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    font-family: Consolas, monospace;
    font-size: 11.5px;
}
.mh-pill-ok {
    background: #065F46;
    border: 1px solid #34D399;
    color: #ECFDF5;
    padding: 3px 10px;
    border-radius: 999px;
    font-weight: 700;
}
.mh-pill-hold {
    background: #991B1B;
    border: 1px solid #F87171;
    color: #FEF2F2;
    padding: 3px 10px;
    border-radius: 999px;
    font-weight: 700;
}
.mh-pill-warn {
    background: #92400E;
    border: 1px solid #FBBF24;
    color: #FFFBEB;
    padding: 3px 10px;
    border-radius: 999px;
    font-weight: 700;
}
.mh-pill-neutral {
    background: rgba(255, 255, 255, 0.13);
    border: 1px solid rgba(255, 255, 255, 0.24);
    color: #F1F5F9;
    padding: 3px 10px;
    border-radius: 999px;
    font-weight: 600;
}

/* 4-Stage Guided Lifecycle Stepper */
.mh-stepper {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
    margin-bottom: 10px;
}
.mh-step {
    background: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-radius: 7px;
    padding: 7px 11px;
    display: flex;
    align-items: center;
    gap: 9px;
}
.mh-step-done { border-left: 3.5px solid #16A34A; background: #FAFDFB; }
.mh-step-warn { border-left: 3.5px solid #D97706; background: #FFFDF7; }
.mh-step-fail { border-left: 3.5px solid #DC2626; background: #FFF9F9; }
.mh-step-idle { border-left: 3.5px solid #94A3B8; }
.mh-step-num {
    width: 22px;
    height: 22px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.mh-step-done .mh-step-num { background: #DCFCE7; color: #15803D; }
.mh-step-warn .mh-step-num { background: #FEF3C7; color: #B45309; }
.mh-step-fail .mh-step-num { background: #FEE2E2; color: #B91C1C; }
.mh-step-idle .mh-step-num { background: #E2E8F0; color: #475569; }
.mh-step-title { font-size: 12px; font-weight: 700; color: #0F172A; line-height: 1.2; }
.mh-step-sub { font-size: 11px; color: #475569; line-height: 1.25; margin-top: 1px; }

/* KPI Strip */
.mh-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin: 6px 0 12px 0;
}
.mh-kpi-card {
    background: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-radius: 8px;
    padding: 10px 14px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.mh-kpi-label {
    font-size: 11px;
    font-weight: 600;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.4px;
}
.mh-kpi-val {
    font-size: 19px;
    font-weight: 700;
    color: #0F172A;
    margin-top: 2px;
    line-height: 1.2;
}
.mh-kpi-sub { font-size: 11px; color: #475569; margin-top: 2px; }
.mh-kpi-ok .mh-kpi-val { color: #15803D; }
.mh-kpi-fail .mh-kpi-val { color: #B91C1C; }
.mh-kpi-warn .mh-kpi-val { color: #B45309; }
.mh-kpi-blue .mh-kpi-val { color: #005686; }

/* Modern Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    background: #E8EEF5;
    border: 1px solid #CFD9E5;
    padding: 4px 5px 0 5px;
    border-radius: 8px 8px 0 0;
    margin-bottom: 12px;
}
.stTabs [data-baseweb="tab"] {
    background-color: transparent;
    border: 1px solid transparent;
    border-bottom: none;
    border-radius: 6px 6px 0 0;
    padding: 7px 16px;
    color: #334155;
    font-weight: 600;
    font-size: 13px;
    height: 36px;
}
.stTabs [aria-selected="true"] {
    color: #0B2545 !important;
    background-color: #FFFFFF !important;
    border-color: #CFD9E5 !important;
    border-top: 2.5px solid #005686 !important;
}

/* Panels & Context Cards */
.mh-panel {
    background: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-radius: 8px;
    padding: 11px 14px;
    margin-bottom: 10px;
}
.mh-panel-hdr {
    font-size: 11.5px;
    font-weight: 700;
    color: #0B2545;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    border-bottom: 1px solid #E2E8F0;
    padding-bottom: 6px;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.mh-req-card {
    background: #F8FAFC;
    border: 1px solid #D5DFEC;
    border-left: 3.5px solid #005686;
    border-radius: 6px;
    padding: 10px 13px;
    margin: 6px 0 10px 0;
    font-size: 12.5px;
    color: #1E293B;
}
.mh-chip {
    display: inline-block;
    font-family: Consolas, monospace;
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 999px;
    margin: 2px 4px 2px 0;
    background: #E0F2FE;
    color: #0369A1;
    border: 1px solid #BAE6FD;
}
.mh-chip-warn {
    background: #FEF3C7;
    color: #92400E;
    border-color: #FCD34D;
}
.mh-chip-ok {
    background: #DCFCE7;
    color: #166534;
    border-color: #86EFAC;
}
.mh-chip-err {
    background: #FEE2E2;
    color: #991B1B;
    border-color: #FCA5A5;
}
.mh-quar-list {
    background: #FFF7F7;
    border: 1px solid #FECACA;
    border-left: 3.5px solid #DC2626;
    border-radius: 6px;
    padding: 9px 13px;
    margin: 6px 0 8px 0;
    font-size: 12px;
    color: #7F1D1D;
    line-height: 1.5;
}
.mh-svg-canvas {
    background: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-radius: 8px;
    padding: 12px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}
.mh-status-pill-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    background: #F8FAFC;
    border: 1px solid #DCE3EC;
    border-radius: 7px;
    padding: 7px 12px;
    margin: 4px 0 10px 0;
    font-size: 12px;
    color: #1E293B;
}

/* Sidebar Dock & Native Collapsible Containment Tree */
section[data-testid="stSidebar"] {
    background-color: #EEF2F7;
    border-right: 1px solid #CFD9E5;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 1.0rem !important;
    padding-left: 0.9rem !important;
    padding-right: 0.9rem !important;
}
.mh-dock-hdr {
    color: #334155;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    padding: 4px 2px;
    margin: 8px 0 5px 0;
    border-bottom: 1px solid #CBD5E1;
}
.mh-tree-box {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 8px 10px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 11.3px;
    line-height: 1.5;
    color: #1E293B;
    max-height: 460px;
    overflow-y: auto;
    margin-bottom: 8px;
}
.mh-tree-pkg {
    font-weight: 700;
    color: #0B2545;
    padding-bottom: 4px;
    border-bottom: 1px solid #E2E8F0;
    margin-bottom: 4px;
    word-break: break-word;
}
.mh-tree-box details { margin: 3px 0; }
.mh-tree-box summary {
    cursor: pointer;
    font-weight: 700;
    color: #334155;
    padding: 1px 0;
    user-select: none;
}
.mh-tree-item {
    padding-left: 12px;
    color: #1E293B;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.mh-stereo { color: #005686; }
section[data-testid="stSidebar"] .stButton button {
    border-radius: 6px !important;
    font-size: 12.2px !important;
    font-weight: 600 !important;
    min-height: 34px !important;
    text-align: left !important;
    justify-content: flex-start !important;
}
.stButton button, .stDownloadButton button {
    border-radius: 6px !important;
    font-size: 12.5px !important;
    font-weight: 600 !important;
    min-height: 36px !important;
}
.stButton button[kind="primary"] {
    background-color: #005686 !important;
    border-color: #00466E !important;
    color: #FFFFFF !important;
}
.stButton button[kind="primary"]:hover {
    background-color: #004368 !important;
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
    pack_label: str = "",
) -> str:
    """Render the slim top engineering command bar with live model, pack & verification pills."""
    pack_pill = (
        f'<span class="mh-pill-neutral">Pack: {html.escape(pack_label)}</span>'
        if pack_label
        else ""
    )
    elem_pill = (
        f'<span class="mh-pill-neutral">Elements: {element_count} / 500</span>'
        if element_count is not None
        else f'<span class="mh-pill-neutral">Specs: {ready_count} Ready / {held_count} Hold</span>'
    )
    if audit_passed is True:
        val_pill = '<span class="mh-pill-ok">Validation: PASS</span>'
    elif audit_passed is False:
        val_pill = f'<span class="mh-pill-hold">Validation: FAIL ({error_count})</span>'
    elif held_count > 0:
        val_pill = f'<span class="mh-pill-warn">Hold Queue: {held_count}</span>'
    else:
        val_pill = '<span class="mh-pill-neutral">Ready</span>'

    return (
        f'<div class="mh-cmdbar">'
        f'<div class="mh-cmd-left">'
        f'<span class="mh-badge">SYSML v2</span>'
        f'<span class="mh-appname">ModelHarness Workbench</span>'
        f'<span class="mh-sep">|</span>'
        f'<span class="mh-pkg">{html.escape(package_name)}</span>'
        f"</div>"
        f'<div class="mh-status-strip">{pack_pill}{elem_pill}{val_pill}</div>'
        f"</div>"
    )


def render_workflow_stepper_html(
    *,
    ready_count: int,
    held_count: int,
    has_gate: bool,
    is_approved: bool,
    has_built: bool,
    audit_passed: bool | None,
    error_count: int,
) -> str:
    """Render a compact 4-stage lifecycle progress ribbon so users see exact state at a glance."""
    if held_count > 0:
        s1_cls, s1_sub = "mh-step-warn", f"{ready_count} ready, {held_count} on hold"
    elif ready_count > 0:
        s1_cls, s1_sub = "mh-step-done", f"{ready_count} spec(s) cleared"
    else:
        s1_cls, s1_sub = "mh-step-idle", "Load or enter specs"

    if has_built and is_approved:
        s2_cls, s2_sub = "mh-step-done", "SHA-256 locked & built"
    elif is_approved:
        s2_cls, s2_sub = "mh-step-warn", "Approved — click Build"
    elif has_gate:
        s2_cls, s2_sub = "mh-step-warn", "Review & approve draft"
    else:
        s2_cls, s2_sub = "mh-step-idle", "Awaiting extraction"

    if has_built or audit_passed is not None:
        s3_cls, s3_sub = "mh-step-done", "IBD, Trace, Vee & Excel ready"
    else:
        s3_cls, s3_sub = "mh-step-idle", "Build or audit a model"

    if audit_passed is True:
        s4_cls, s4_sub = "mh-step-done", "All rules passed (0 err)"
    elif audit_passed is False:
        s4_cls, s4_sub = "mh-step-fail", f"{error_count} issue(s) flagged"
    else:
        s4_cls, s4_sub = "mh-step-idle", "Run read-only audit"

    steps = [
        ("1", "Screen Specs", s1_cls, s1_sub),
        ("2", "Approve & Build", s2_cls, s2_sub),
        ("3", "Diagrams & Matrices", s3_cls, s3_sub),
        ("4", "Validate & Impact", s4_cls, s4_sub),
    ]
    cards = "".join(
        f'<div class="mh-step {cls}">'
        f'<span class="mh-step-num">{num}</span>'
        f'<div><div class="mh-step-title">{title}</div><div class="mh-step-sub">{html.escape(sub)}</div></div>'
        f"</div>"
        for num, title, cls, sub in steps
    )
    return f'<div class="mh-stepper">{cards}</div>'


def render_kpi_strip_html(cards: Sequence[tuple[str, str, str, str]]) -> str:
    """Render a 4-column metric card strip: `(label, value, subtext, tone_class)`."""
    items = "".join(
        f'<div class="mh-kpi-card {tone}">'
        f'<div class="mh-kpi-label">{html.escape(label)}</div>'
        f'<div class="mh-kpi-val">{html.escape(val)}</div>'
        f'<div class="mh-kpi-sub">{html.escape(sub)}</div>'
        f"</div>"
        for label, val, sub, tone in cards
    )
    return f'<div class="mh-kpi-grid">{items}</div>'


def render_containment_tree_html(
    *,
    package_name: str,
    loaded: Any | None,
    gate: Any | None,
    screened_passed: Sequence[QualityScreeningResult],
    screened_quarantined: Sequence[QualityScreeningResult],
) -> str:
    """Render a native collapsible `<details>` SysML Containment Tree in the left dock."""
    lines: list[str] = [f'<div class="mh-tree-pkg">&#128230; {html.escape(package_name)}</div>']

    if loaded is not None and (getattr(loaded, "requirements", None) or getattr(loaded, "parts", None)):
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

        req_items = "".join(
            f'<div class="mh-tree-item" title="{html.escape(r.req_id)}"><span class="mh-stereo">&laquo;req&raquo;</span> {html.escape(r.req_id)}</div>'
            for r in reqs
        )
        lines.append(f"<details open><summary>Requirements ({len(reqs)})</summary>{req_items}</details>")

        log_items = "".join(
            [
                f'<div class="mh-tree-item" title="{html.escape(s.name)}"><span class="mh-stereo">&laquo;state&raquo;</span> {html.escape(s.name)}</div>'
                for s in states
            ]
            + [
                f'<div class="mh-tree-item" title="{html.escape(a.name)}"><span class="mh-stereo">&laquo;action&raquo;</span> {html.escape(a.name)}</div>'
                for a in acts
            ]
            + [
                f'<div class="mh-tree-item" title="{html.escape(it.name)}"><span class="mh-stereo">&laquo;item&raquo;</span> {html.escape(it.name)}</div>'
                for it in items
            ]
        )
        lines.append(
            f"<details><summary>Logical ({len(states) + len(acts) + len(items)})</summary>{log_items or '<div class=\"mh-tree-item\">(none)</div>'}</details>"
        )

        phys_items = "".join(
            [
                f'<div class="mh-tree-item" title="{html.escape(pt.name)}"><span class="mh-stereo">'
                f'{"&laquo;ext&raquo;" if pt.is_external else ("&laquo;sw&raquo;" if pt.is_switch else ("&laquo;soi&raquo;" if pt.is_soi else "&laquo;block&raquo;"))}'
                f"</span> {html.escape(pt.name)}</div>"
                for pt in parts
            ]
            + [
                f'<div class="mh-tree-item" title="{html.escape(pd.name)}"><span class="mh-stereo">&laquo;port&raquo;</span> {html.escape(pd.name)}</div>'
                for pd in ports
            ]
        )
        lines.append(
            f"<details open><summary>Physical ({len(parts)} blocks, {len(ports)} ports)</summary>{phys_items}</details>"
        )

        ver_items = "".join(
            f'<div class="mh-tree-item" title="{html.escape(v.verifier_qname)}"><span class="mh-stereo">&laquo;verify&raquo;</span> {html.escape(v.verifier_qname.split("::")[-1])}</div>'
            for v in vers
        )
        lines.append(
            f"<details><summary>Verification ({len(vers)})</summary>{ver_items or '<div class=\"mh-tree-item\">(none)</div>'}</details>"
        )
    elif gate is not None and gate.bundles:
        rids = sorted(gate.bundles.keys())
        items_html = "".join(
            f'<div class="mh-tree-item"><span class="mh-stereo">&laquo;req&raquo;</span> {html.escape(rid)}</div>'
            for rid in rids
        )
        lines.append(f"<details open><summary>Draft Allocations ({len(rids)})</summary>{items_html}</details>")
    else:
        q_html = "".join(
            f'<div class="mh-tree-item" style="color:#B91C1C;">&#9888; {html.escape(q.req_id)}</div>'
            for q in screened_quarantined
        )
        p_html = "".join(
            f'<div class="mh-tree-item"><span class="mh-stereo">&laquo;req&raquo;</span> {html.escape(p.req_id)}</div>'
            for p in screened_passed
        )
        lines.append(
            f"<details open><summary>Draft Table ({len(screened_passed)} OK, {len(screened_quarantined)} Hold)</summary>{q_html}{p_html}</details>"
        )

    return f'<div class="mh-tree-box">{"".join(lines)}</div>'


def render_quarantine_callouts_html(quarantined: Sequence[QualityScreeningResult]) -> str:
    """Render full, untruncated remediation guidance for quarantined specifications."""
    items = []
    for q in quarantined:
        hints = q.remediation_hints or q.quarantine_reasons
        joined = " &bull; ".join(html.escape(str(h)) for h in hints)
        items.append(f"<div><strong><code>{html.escape(q.req_id)}</code>:</strong> {joined}</div>")
    return f'<div class="mh-quar-list">{"".join(items)}</div>'


def render_req_context_card_html(bundle: IntentBundle) -> str:
    """Render Tab 2 requirement statement, confidence, RAG citation chips, and ambiguity flags."""
    chips = [
        f'<span class="mh-chip">DAL: {html.escape(bundle.dal)}</span>',
        f'<span class="mh-chip">V&amp;V: {html.escape(bundle.verification_method)}</span>',
        f'<span class="mh-chip mh-chip-ok">Confidence: {bundle.confidence * 100:.0f}%</span>',
    ]
    if bundle.parent_req_id:
        chips.append(f'<span class="mh-chip">Parent: {html.escape(bundle.parent_req_id)}</span>')
    for cit in bundle.rag_citations[:5]:
        chips.append(f'<span class="mh-chip">RAG: {html.escape(cit)}</span>')
    if len(bundle.rag_citations) > 5:
        chips.append(f'<span class="mh-chip">+{len(bundle.rag_citations) - 5} citations</span>')

    flags_html = ""
    if bundle.ambiguity_flags:
        flag_chips = "".join(
            f'<span class="mh-chip mh-chip-warn">&#9888; {html.escape(f)}</span>' for f in bundle.ambiguity_flags
        )
        flags_html = f'<div style="margin-top:6px;">{flag_chips}</div>'

    return (
        f'<div class="mh-req-card">'
        f'<div style="font-weight:700;color:#0B2545;margin-bottom:4px;">'
        f'<code>{html.escape(bundle.req_id)}</code> &mdash; {html.escape(bundle.raw_text)}</div>'
        f"<div>{''.join(chips)}</div>"
        f"{flags_html}"
        f"</div>"
    )


def render_diff_cards_html(drep: SemanticDiffReport) -> str:
    """Render plain-English AST Semantic Diff results with crisp category/type badges."""
    rows_html: list[str] = []
    for ch in drep.changes:
        ctype = ch.change_type.upper()
        chip_cls = "mh-chip-ok" if "ADD" in ctype else ("mh-chip-err" if "REM" in ctype else "mh-chip-warn")
        rows_html.append(
            f'<div style="padding:5px 0;border-bottom:1px solid #F1F5F9;font-size:12.5px;">'
            f'<span class="mh-chip {chip_cls}">{html.escape(ctype)}</span> '
            f'<span class="mh-chip">{html.escape(ch.category)}</span> '
            f"{html.escape(ch.summary)}</div>"
        )
    return (
        f'<div class="mh-panel">'
        f'<div class="mh-panel-hdr"><span>AST Semantic Diff Summary</span>'
        f"<span>{len(drep.changes)} Change(s)</span></div>"
        f"{''.join(rows_html)}"
        f"</div>"
    )


def render_svg_card_html(svg_xml: str) -> str:
    """Embed a pure-Python SVG via base64 `<img>` inside a crisp diagram canvas."""
    b64 = base64.b64encode(svg_xml.encode("utf-8")).decode("ascii")
    return (
        f'<div class="mh-svg-canvas">'
        f'<img src="data:image/svg+xml;base64,{b64}" alt="SysML v2 Diagram" '
        f'style="width:100%;height:auto;display:block;"/></div>'
    )


# ---------------------------------------------------------------------------
# Typed DataFrame Helpers for Clean st.data_editor Tables (No Empty Blank Boxes)
# ---------------------------------------------------------------------------

ARCH_COLUMNS: tuple[str, ...] = (
    "Element Kind",
    "Name",
    "Boundary Role",
    "Base Type",
    "Hosted In / Allocated To",
    "Modes / Trigger",
    "Latency (ms)",
    "Mass (kg)",
    "Power (W)",
)

INTERFACE_COLUMNS: tuple[str, ...] = (
    "Flow ID",
    "Source (Base Port)",
    "Target (~Conjugated Port)",
    "Signal / Payload",
    "Port Type",
    "Action Verb",
    "Assurance",
    "Switch A",
    "Switch B",
    "Boundary Crossing",
)

BUDGET_COLUMNS: tuple[str, ...] = (
    "Budget Name",
    "Metric",
    "Operator",
    "Limit",
    "Unit",
    "Contributing Elements",
    "Linked Flow",
)

ANATOMY_COLUMNS: tuple[str, ...] = (
    "Category",
    "Spec Tier",
    "Anatomy Slot",
    "Extracted Value",
)


def rows_to_editor_df(rows: Sequence[dict[str, Any]], columns: Sequence[str], *, bool_cols: Sequence[str] = (), float_cols: Sequence[str] = ()) -> pd.DataFrame:
    """Build a schema-complete DataFrame so even 0-row tables render clean editable columns."""
    if rows:
        df = pd.DataFrame(list(rows))
        for col in columns:
            if col not in df.columns:
                df[col] = False if col in bool_cols else (0.0 if col in float_cols else "")
        df = df[list(columns)]
    else:
        init_data: dict[str, pd.Series] = {}
        for col in columns:
            if col in bool_cols:
                init_data[col] = pd.Series(dtype="bool")
            elif col in float_cols:
                init_data[col] = pd.Series(dtype="float64")
            else:
                init_data[col] = pd.Series(dtype="object")
        df = pd.DataFrame(init_data)
    for bc in bool_cols:
        if bc in df.columns:
            df[bc] = df[bc].fillna(False).astype(bool)
    for fc in float_cols:
        if fc in df.columns:
            df[fc] = pd.to_numeric(df[fc], errors="coerce")
    return df


def editor_df_to_rows(df: Any) -> list[dict[str, Any]]:
    """Convert `st.data_editor` output (DataFrame or list[dict]) cleanly back to `list[dict]`."""
    if isinstance(df, pd.DataFrame):
        cleaned = df.where(pd.notna(df), "")
        return cleaned.to_dict(orient="records")  # type: ignore[return-value]
    return list(df)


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
    """Render a crisp Impacted Elements & Verification Cases card."""
    ver_items = (
        ", ".join(f"{v['verifier']} ({v['req_id']})" for v in blast.verification_cases_to_rerun)
        or "None"
    )
    parts_str = ", ".join(blast.impacted_parts) or "None"
    flows_str = ", ".join(blast.impacted_ports_and_flows[:6]) or "None"
    reqs_str = ", ".join(blast.impacted_requirements) or "None"
    return (
        f'<div class="mh-panel">'
        f'<div class="mh-panel-hdr"><span>Downstream V&amp;V Change Impact (Blast Radius)</span>'
        f"<span>{blast.total_impacted_items} Impacted Element(s)</span></div>"
        f'<div style="font-size:12.2px; color:#1E293B; line-height:1.65;">'
        f"<strong>Requirements:</strong> <code>{html.escape(reqs_str)}</code><br/>"
        f"<strong>Blocks / LRUs:</strong> <code>{html.escape(parts_str)}</code><br/>"
        f"<strong>Flows / Ports:</strong> <code>{html.escape(flows_str)}</code><br/>"
        f"<strong>Verification Cases to Re-Run:</strong> <code>{html.escape(ver_items)}</code>"
        f"</div></div>"
    )


def get_or_build_reports(
    session_state: Any,
    loaded: Any,
    report: Any,
    csv_path: Path | None,
) -> tuple[bytes, bytes]:
    """Generate and cache Excel + HTML reports only when the underlying model/audit changes."""
    fp_raw = f"{id(loaded)}|{report.model_path}|{report.profile}|{report.passed}|{len(report.findings)}|{csv_path}"
    fp = hashlib.sha256(fp_raw.encode("utf-8")).hexdigest()[:16]
    if session_state.get("cached_report_fp") == fp and session_state.get("cached_xlsx_bytes"):
        return session_state["cached_xlsx_bytes"], session_state["cached_html_bytes"]

    tmp_rpt_dir = Path(tempfile.gettempdir()) / "modelharness_ui_reports"
    xlsx_file = generate_excel_report(loaded, report, tmp_rpt_dir / "ModelHarness_Report.xlsx", reqs_csv_path=csv_path)
    html_file = generate_html_report(loaded, report, tmp_rpt_dir / "ModelHarness_Report.html", reqs_csv_path=csv_path)
    xlsx_bytes = xlsx_file.read_bytes()
    html_bytes = html_file.read_bytes()
    session_state["cached_report_fp"] = fp
    session_state["cached_xlsx_bytes"] = xlsx_bytes
    session_state["cached_html_bytes"] = html_bytes
    return xlsx_bytes, html_bytes


# ---------------------------------------------------------------------------
# Workbench Session State, Preset Loaders & Compilation Controller Helpers
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
INPUTS_DIR = REPO_ROOT / "tests" / "inputs"
GOLDEN_DIR = REPO_ROOT / "tests" / "golden"
BROKEN_DIR = REPO_ROOT / "tests" / "broken_models"
PILOT3_BUNDLED = REPO_ROOT / "outputs" / "pilot3_ccs" / "Pilot3_ModularAvionics_CCS_bundled.sysml"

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
        "active_project_label": "",
        "active_model_label": "Draft_Specifications",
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
        "last_diff_report": None,
        "rag_preview_rows": None,
        "flash_notice": None,
        "cached_report_fp": "",
        "cached_xlsx_bytes": b"",
        "cached_html_bytes": b"",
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

    session_state["active_project_label"] = label
    session_state["active_pack_id"] = pack_id
    session_state["sb_pack_select"] = pack_id
    session_state["active_projection"] = pack.ontology.projection_mode
    session_state["sb_projection_select"] = pack.ontology.projection_mode
    session_state["tab1_input_mode"] = "Reference Table"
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
    session_state["rag_preview_rows"] = None
    session_state["determinism_hashes"] = []
    compile_signed_baseline_for_ui(
        session_state,
        baseline,
        reqs_csv=csv_path,
        pack_id=pack_id,
        projection_mode=pack.ontology.projection_mode,
    )
    session_state["audit_select"] = "Active Built Model"
    session_state["flash_notice"] = ("success", f"Loaded reference project '{label}' ({len(rows)} requirements, verified PASS).")


def compile_signed_baseline_for_ui(
    session_state: Any,
    baseline: Any,
    *,
    reqs_csv: Path | None = None,
    pack_id: str = "ears_incose_default",
    projection_mode: Any = None,
    baseline_sysml_path: Path | None = None,
) -> None:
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
    session_state["active_model_label"] = assembled.graph.package_name
    session_state["compiled_temp_path"] = str(out_file)
    replace_audit_loaded(session_state, loaded)
    session_state["last_audit_report"] = report
    session_state["last_audit_csv_path"] = str(reqs_csv) if reqs_csv else None
    session_state["last_blast_radius"] = None


def parse_uploaded_requirements_bytes(filename: str, payload: bytes) -> list[RequirementRow]:
    """Parse an uploaded `.csv`, `.xlsx`, `.reqif`, or `.reqifz` file into `RequirementRow`s."""
    from pipeline.quality_gate import (
        load_requirements_csv_text,
        load_requirements_excel,
        load_requirements_file,
    )
    from pipeline.reqif_loader import load_requirements_reqif_text

    uname = filename.lower()
    if uname.endswith((".xlsx", ".xlsm")):
        tmp_x = Path(tempfile.gettempdir()) / "mh_upload_reqs.xlsx"
        tmp_x.write_bytes(payload)
        return load_requirements_excel(tmp_x)
    if uname.endswith(".reqif"):
        return load_requirements_reqif_text(payload.decode("utf-8-sig"))
    if uname.endswith(".reqifz"):
        tmp_r = Path(tempfile.gettempdir()) / "mh_upload_reqs.reqifz"
        tmp_r.write_bytes(payload)
        return load_requirements_file(tmp_r)
    return load_requirements_csv_text(payload.decode("utf-8-sig"))


def build_rag_preview_rows(
    passed: Sequence[QualityScreeningResult],
    active_pack: Any,
    selected_merge_path: Path | None,
) -> list[dict[str, str]]:
    """Run offline 3-Store BM25 retrieval preview for every Layer 0 PASS requirement."""
    from pipeline.retriever import ThreeStoreRetriever

    ret = ThreeStoreRetriever.from_pack(active_pack, active_model_path=selected_merge_path, embedding_model="")
    rows: list[dict[str, str]] = []
    for p in passed:
        res = ret.retrieve(f"{p.req_id} {p.raw_text}")
        rows.append(
            {
                "Req ID": p.req_id,
                "Mode": res.mode,
                "Top Grounding Citations (3-Store BM25)": ", ".join(res.rag_citations[:6]),
            }
        )
    return rows


def run_determinism_check_for_ui(
    session_state: Any,
    signed_bl: Any,
    *,
    active_pack_id: str,
    sel_projection: Any,
    selected_merge_path: Path | None,
    runs: int = 5,
) -> list[str]:
    """Run `runs` consecutive deterministic compilations and store their SHA-256 digests."""
    from core.assembler import assemble_signed_baseline
    from core.baseline_merger import merge_baseline_with_delta
    from core.emitter import emit_and_hash
    from core.pack_loader import PackRegistry
    from pipeline.adt.engine import ADTEngine

    eff_pid = signed_bl.pack_id or active_pack_id
    is_leg = eff_pid == "ears_incose_default" and not signed_bl.pack_sha256 and selected_merge_path is None
    p_obj = None if is_leg else PackRegistry.load(eff_pid)
    adt_det = ADTEngine(auto_compile=False) if p_obj is None else ADTEngine.from_pack(p_obj)
    hashes = [
        emit_and_hash(
            (
                merge_baseline_with_delta(selected_merge_path, signed_bl, pack=p_obj, adt_engine=adt_det).graph
                if selected_merge_path is not None
                else assemble_signed_baseline(signed_bl, pack=p_obj, adt_engine=adt_det).graph
            ),
            bundle_libraries=True,
            pack=p_obj,
            projection_mode=None if is_leg else sel_projection,
        )[1]
        for _ in range(runs)
    ]
    session_state["determinism_hashes"] = hashes
    return hashes


def build_audit_choices(session_state: Any) -> dict[str, Path]:
    """Assemble all built-in Pilot models, the Active Built Model, and all fault-injection samples."""
    choices: dict[str, Path] = {
        "Pilot 1 — Flight Alert (pilot1_fmc_cas.sysml)": GOLDEN_DIR / "pilot1_fmc_cas.sysml",
        "Pilot 2 — ARINC 664 IMA (pilot2_arinc664.sysml)": GOLDEN_DIR / "pilot2_arinc664.sysml",
    }
    if PILOT3_BUNDLED.is_file():
        choices["Pilot 3 — Common Core Avionics (8 LRUs)"] = PILOT3_BUNDLED
    if session_state.get("compiled_temp_path") and Path(session_state["compiled_temp_path"]).exists():
        choices["Active Built Model"] = Path(session_state["compiled_temp_path"])
    for bf in sorted(BROKEN_DIR.glob("*.sysml")):
        choices[f"Fault Sample: {bf.name}"] = bf
    return choices


def run_audit_for_ui(
    session_state: Any,
    *,
    audit_source: str,
    audit_choices: dict[str, Path],
    profile_choice: str,
    simulate_suspect: bool,
    uploaded_sysml: Any,
    uploaded_csv: Any,
    active_pack: Any,
) -> None:
    """Execute read-only 3-stage validation + Blast Radius and update UI session state cleanly."""
    from core.pack_loader import PackRegistry
    from core.parser_adapter import load_sysml_model
    from validation.blast_radius import compute_blast_radius
    from validation.rules import validate_loaded_model

    if uploaded_sysml is not None:
        target_sysml = Path(tempfile.gettempdir()) / f"mh_audit_{uploaded_sysml.name}"
        target_sysml.write_bytes(uploaded_sysml.getvalue())
        model_display_name = uploaded_sysml.name.removesuffix(".sysml")
    else:
        target_sysml = audit_choices[audit_source]
        model_display_name = (
            session_state.get("compiled_package_name") or target_sysml.stem
            if audit_source == "Active Built Model"
            else target_sysml.stem
        )

    compiled_pkg = session_state.get("compiled_package_name", "")
    is_p3 = "Pilot 3" in audit_source or (audit_source == "Active Built Model" and "Pilot3" in compiled_pkg)
    is_p2 = "Pilot 2" in audit_source or (audit_source == "Active Built Model" and "Pilot2" in compiled_pkg)

    reqs_csv: Path | None = None
    if uploaded_csv is not None:
        ext = ".reqif" if uploaded_csv.name.lower().endswith(".reqif") else ".csv"
        reqs_csv = Path(tempfile.gettempdir()) / f"mh_audit_reqs{ext}"
        reqs_csv.write_bytes(uploaded_csv.getvalue())
    elif simulate_suspect:
        reqs_csv = Path(tempfile.gettempdir()) / "mh_audit_suspect_reqs.csv"
        if is_p3:
            edited = (INPUTS_DIR / "pilot3_ccs_reqs.csv").read_text(encoding="utf-8").replace(
                "transport latency <= 145 ms.", "transport latency <= 110 ms."
            )
        elif is_p2:
            edited = (INPUTS_DIR / "pilot2_reqs.csv").read_text(encoding="utf-8").replace(
                "not exceed 100 ms.", "not exceed 80 ms."
            )
        else:
            edited = (INPUTS_DIR / "pilot1_reqs.csv").read_text(encoding="utf-8").replace(
                "within 200 ms.", "within 150 ms."
            )
        reqs_csv.write_text(edited, encoding="utf-8", newline="\n")
    elif is_p3:
        reqs_csv = INPUTS_DIR / "pilot3_ccs_reqs.csv"
    elif is_p2:
        reqs_csv = INPUTS_DIR / "pilot2_reqs.csv"
    elif "Pilot 1" in audit_source or audit_source == "Active Built Model":
        reqs_csv = INPUTS_DIR / "pilot1_reqs.csv"

    audit_pack = (
        PackRegistry.load("structured_slot_profile")
        if is_p3
        else (
            active_pack
            if (audit_source == "Active Built Model" and active_pack.pack_id != "ears_incose_default")
            else None
        )
    )
    is_bundled = "_bundled.sysml" in target_sysml.name.lower()
    loaded = load_sysml_model(
        target_sysml,
        include_workspace_libraries=not is_bundled,
        extra_library_files=(list(audit_pack.extra_library_files) if (audit_pack and not is_bundled) else None),
    )
    report = validate_loaded_model(
        loaded, profile=profile_choice, reqs_csv_path=reqs_csv, pack=audit_pack  # type: ignore[arg-type]
    )
    suspect_rids = [
        str(f.details.get("req_id"))
        for f in report.findings
        if f.rule_id == "MH-12" and f.details.get("suspect") and f.details.get("req_id")
    ]
    seed_rids = suspect_rids or ([loaded.requirements[0].req_id] if loaded.requirements else [])
    session_state["last_blast_radius"] = compute_blast_radius(loaded, seed_rids) if seed_rids else None
    replace_audit_loaded(session_state, loaded)
    session_state["last_audit_report"] = report
    session_state["last_audit_csv_path"] = str(reqs_csv) if reqs_csv else None
    session_state["active_model_label"] = report.target_packages[0] if report.target_packages else model_display_name
    session_state["tab4_blast_req_pick"] = seed_rids[0] if seed_rids else None

