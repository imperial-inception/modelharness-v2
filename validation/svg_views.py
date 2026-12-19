"""ModelHarness v2.1 — Zero-Dependency Pure-Python MBSE & SE Vee SVG Views (`MH-SYS-10`, `SE-9`, `SA-6`).

Generates 100% valid XML (`xmlns="http://www.w3.org/2000/svg"`) styled after authentic
CATIA Magic / Cameo Enterprise Architecture OMG SysML diagrams (chamfered pentagon diagram
frames, crisp sharp-cornered block compartments with live AST attributes, square border-mounted
ports, orthogonal Manhattan connectors, and clean engineering typography):
  1. `render_se_vee_closure_svg`: ISO/IEC/IEEE 15288 / INCOSE Systems Engineering Vee Lifecycle Closure
     Diagram (`SRR -> SFR/PDR -> CDR -> TRR/SVR`) with live Left-to-Right verification closure metrics (`SE-9`).
  2. `render_requirement_linkage_svg`: Multi-relationship Requirement Linkage Diagram (`«derive»`, `«trace»`,
     `«allocate»`, `«satisfy»`, `«refine»`, `«verify»`, `«rationale»`).
  3. `render_interconnection_ibd_svg`: Physical Interconnection Block Diagram (IBD) showing Sender `Port` ->
     Redundant Switches -> Conjugated Receiver `~Port`, live part attribute compartments, flow assurance
     indicators, quantitative margins, and `>20`-part neighborhood scoping (`SA-6`).
"""

from __future__ import annotations

import html
import textwrap
from typing import Any

from core.parser_adapter import LoadedModel, PartInfo, Quantity
from validation.rules import ValidationReport


def _esc(text: Any) -> str:
    return html.escape(str(text if text is not None else ""), quote=True)


def _trunc(text: str, max_chars: int = 34) -> str:
    clean = " ".join(str(text).split())
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 1] + "…"


def _short(qn: str | None) -> str:
    if not qn:
        return ""
    return qn.split(".")[-1].split("::")[-1]


def _compact_svg(raw_svg: str) -> str:
    """Strip blank lines and 4-space indentation so CommonMark / Streamlit `st.markdown` never splits `<svg>` into a code block."""
    return "\n".join(ln.strip() for ln in raw_svg.splitlines() if ln.strip())


def _fmt_attr_compact(key: str, val: Any) -> str:
    short_key = {
        "processingLatency": "latency",
        "powerDraw": "power",
        "minOperatingTemp": "minTemp",
        "maxOperatingTemp": "maxTemp",
        "dispatchAvailability": "avail",
        "operatingDuration": "duration",
    }.get(key, key)
    if isinstance(val, Quantity):
        vstr = val.format_str()
    else:
        vstr = str(val)
    return _trunc(f"{short_key} = {vstr}", 27)


def _pentagon_frame(width: int, height: int, kind: str, title: str, tab_w: int = 360) -> str:
    """Authentic OMG SysML diagram outer border with chamfered pentagon header tab."""
    chamfer = 12
    tab_h = 26
    return (
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" fill="#ffffff" stroke="#475971" stroke-width="1.2"/>'
        f'<polygon points="1,1 {tab_w},1 {tab_w},{tab_h - chamfer} {tab_w - chamfer},{tab_h} 1,{tab_h}" '
        f'fill="#eef4fb" stroke="#475971" stroke-width="1.1"/>'
        f'<text x="10" y="17" font-family="Segoe UI, Arial, sans-serif" font-size="11.2" fill="#0f2540">'
        f'<tspan font-weight="800">{_esc(kind)}</tspan> {_esc(title)}</text>'
    )


def _svg_defs() -> str:
    return """
  <defs>
    <marker id="arrowNavy" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 L 2.2 5 z" fill="#2c4a6e" />
    </marker>
    <marker id="arrowOpen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5" fill="none" stroke="#334155" stroke-width="1.4" />
    </marker>
    <marker id="arrowGreen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 L 2.2 5 z" fill="#1b6e3c" />
    </marker>
    <marker id="arrowRed" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 L 2.2 5 z" fill="#b42318" />
    </marker>
    <marker id="arrowSlate" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 L 2.2 5 z" fill="#475569" />
    </marker>
  </defs>"""


# ---------------------------------------------------------------------------
# 1. Systems Engineering Vee Lifecycle Closure SVG (`SE-9`)
# ---------------------------------------------------------------------------


def render_se_vee_closure_svg(loaded: LoadedModel, report: ValidationReport) -> str:
    """Render an ISO/IEC/IEEE 15288 SE Vee Lifecycle Closure SVG in crisp Cameo SysML notation."""
    failed = report.failed_rule_ids
    n_reqs = len(loaded.requirements)
    n_drvs = len(loaded.derivations) + len(loaded.traces)
    n_states = sum(1 for s in loaded.states if not s.is_definition)
    n_acts = sum(1 for a in loaded.actions if not a.is_definition)
    n_allocs = len(loaded.allocations) + len(loaded.refines)
    n_parts = sum(1 for p in loaded.parts if not p.is_definition and not p.is_soi)
    n_ports = len(loaded.ports)
    n_flows = len(loaded.flows)
    n_vers = len(loaded.verifies)
    n_math = len(report.math_checks)
    n_math_ok = sum(1 for m in report.math_checks if m.get("passed"))
    est_elems = report.cameo_bundle_element_estimate or report.semantic_element_count

    r1_ok = not ({"MH-06", "MH-11", "MH-12"} & failed)
    r2_ok = not ({"MH-05", "MH-13"} & failed)
    r3_ok = not ({"MH-03", "MH-04", "MH-07", "MH-08", "MH-09", "MH-10", "MH-14"} & failed)
    apex_ok = not ({"MH-01", "MH-02"} & failed) and est_elems <= 500

    def _badge_colors(ok: bool) -> tuple[str, str, str]:
        return ("#edf8f0", "#1b6e3c", "CLOSED / PASS") if ok else ("#fef2f2", "#b42318", "OPEN / ACTION")

    r1_bg, r1_fg, r1_lbl = _badge_colors(r1_ok)
    r2_bg, r2_fg, r2_lbl = _badge_colors(r2_ok)
    r3_bg, r3_fg, r3_lbl = _badge_colors(r3_ok)
    ap_bg, ap_fg, ap_lbl = _badge_colors(apex_ok)

    gates = [
        ("SRR", "System Requirements Review", 160, n_reqs > 0),
        ("SFR / PDR", "Functional & Prelim Design", 380, n_reqs > 0 and r2_ok),
        ("CDR", "Critical Design & Synthesis", 600, apex_ok),
        ("TRR / SVR", "Test Readiness & System Verif.", 820, report.passed),
    ]
    gate_nodes: list[str] = []
    for code, sub, gx, g_ok in gates:
        g_fill = "#eef5fc" if g_ok else "#fef2f2"
        g_stroke = "#2c4a6e" if g_ok else "#b42318"
        gate_nodes.append(
            f'<rect x="{gx - 94}" y="44" width="188" height="36" fill="{g_fill}" stroke="{g_stroke}" stroke-width="1.1"/>'
            f'<text x="{gx}" y="59" text-anchor="middle" font-size="10.8" font-weight="700" fill="{g_stroke}">{_esc(code)}</text>'
            f'<text x="{gx}" y="73" text-anchor="middle" font-size="9.3" fill="#475569">{_esc(sub)}</text>'
        )

    def _vec(y: int, x1: int, x2: int, ok: bool, label: str) -> str:
        col = "#1b6e3c" if ok else "#b42318"
        mk = "url(#arrowGreen)" if ok else "url(#arrowRed)"
        mid = (x1 + x2) // 2
        return (
            f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{col}" stroke-width="1.35" '
            f'stroke-dasharray="5,3" marker-end="{mk}" marker-start="{mk}"/>'
            f'<rect x="{mid - 84}" y="{y - 9}" width="168" height="18" fill="#ffffff" stroke="{col}" stroke-width="0.8"/>'
            f'<text x="{mid}" y="{y + 3}" text-anchor="middle" font-size="9.5" font-weight="600" fill="{col}">{_esc(label)}</text>'
        )

    pkg_title = ", ".join(report.target_packages) if report.target_packages else loaded.source_path.stem

    return _compact_svg(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 474" width="100%" style="height:auto;" role="img" aria-label="Systems Engineering Vee Closure Diagram">
  {_svg_defs()}
  {_pentagon_frame(980, 474, "vee", f"[lifecycle] Systems Engineering Vee Lifecycle Closure — {pkg_title}", tab_w=510)}

  <!-- ISO/IEC/IEEE 15288 Technical Review Gate Ribbon -->
  <line x1="160" y1="62" x2="820" y2="62" stroke="#8fa3ba" stroke-width="1.5"/>
  <g font-family="Segoe UI, Arial, sans-serif">{''.join(gate_nodes)}</g>

  <!-- Subtle Vee Structural Guide -->
  <path d="M 140 124 L 420 396 L 560 396 L 840 124" fill="none" stroke="#e5edf7" stroke-width="18" stroke-linecap="butt" stroke-linejoin="miter"/>

  <!-- Left Wing Rungs (Warm Cameo Spec Ivory) -->
  <g font-family="Segoe UI, Arial, sans-serif">
    <rect x="30" y="102" width="266" height="68" fill="#fffce8" stroke="#6c5d3a" stroke-width="1.25"/>
    <line x1="30" y1="124" x2="296" y2="124" stroke="#6c5d3a" stroke-opacity="0.3" stroke-width="0.9"/>
    <text x="42" y="117" font-size="10.8" font-weight="700" fill="#2c2414">V-L1/L2: Tiered Requirements Baseline</text>
    <text x="42" y="141" font-size="10" fill="#1e293b">{n_reqs} Governed Requirements | {n_drvs} Derive/Trace Links</text>
    <text x="42" y="158" font-size="9.2" fill="#5b697c">SRR Gate: Anatomy, EARS/Slots &amp; Hierarchy</text>

    <rect x="84" y="194" width="266" height="68" fill="#fffce8" stroke="#6c5d3a" stroke-width="1.25"/>
    <line x1="84" y1="216" x2="350" y2="216" stroke="#6c5d3a" stroke-opacity="0.3" stroke-width="0.9"/>
    <text x="96" y="209" font-size="10.8" font-weight="700" fill="#2c2414">V-L3: Logical Functions &amp; Modes</text>
    <text x="96" y="233" font-size="10" fill="#1e293b">{n_acts} Actions | {n_states} States | {n_allocs} Allocations/Refines</text>
    <text x="96" y="250" font-size="9.2" fill="#5b697c">SFR Gate: Behavior-to-Structure Allocation</text>

    <rect x="138" y="286" width="266" height="68" fill="#eef5fc" stroke="#2c4a6e" stroke-width="1.25"/>
    <line x1="138" y1="308" x2="404" y2="308" stroke="#2c4a6e" stroke-opacity="0.3" stroke-width="0.9"/>
    <text x="150" y="301" font-size="10.8" font-weight="700" fill="#0f2540">V-L4: Physical LRUs &amp; Conjugated ICDs</text>
    <text x="150" y="325" font-size="10" fill="#1e293b">{n_parts} Subsystems/LRUs | {n_ports} Ports | {n_flows} Directed Flows</text>
    <text x="150" y="342" font-size="9.2" fill="#5b697c">PDR Gate: ~Port Conjugation &amp; Physical Budgets</text>

    <!-- Vee Apex -->
    <rect x="280" y="378" width="420" height="76" fill="{ap_bg}" stroke="{ap_fg}" stroke-width="1.4"/>
    <line x1="280" y1="402" x2="700" y2="402" stroke="{ap_fg}" stroke-opacity="0.3" stroke-width="0.9"/>
    <text x="490" y="394" text-anchor="middle" font-size="11.2" font-weight="700" fill="{ap_fg}">VEE APEX (CDR): Verified SysML v2 Baseline ({ap_lbl})</text>
    <text x="490" y="420" text-anchor="middle" font-size="10" fill="#1e293b">MH-01 Syntax &amp; MH-02 Deep References: {len(loaded.syntax_errors)} syntax / {len(loaded.unresolved_refs)} unresolved</text>
    <text x="490" y="438" text-anchor="middle" font-size="9.6" fill="#475569">Cameo 2026x Community Budget: {report.semantic_element_count} semantic ({est_elems} bundled) / 500 max</text>

    <!-- Right Wing Rungs -->
    <rect x="576" y="286" width="266" height="68" fill="{r3_bg}" stroke="{r3_fg}" stroke-width="1.25"/>
    <line x1="576" y1="308" x2="842" y2="308" stroke="{r3_fg}" stroke-opacity="0.3" stroke-width="0.9"/>
    <text x="588" y="301" font-size="10.8" font-weight="700" fill="{r3_fg}">V-R3: ICD, Redundancy &amp; Budget Math</text>
    <text x="588" y="325" font-size="10" fill="#1e293b">Rollups: {n_math_ok}/{n_math} PASS | Status: {r3_lbl}</text>
    <text x="588" y="342" font-size="9.2" fill="#475569">Rules MH-03..04, MH-07..10, MH-14 Conservation</text>

    <rect x="630" y="194" width="266" height="68" fill="{r2_bg}" stroke="{r2_fg}" stroke-width="1.25"/>
    <line x1="630" y1="216" x2="896" y2="216" stroke="{r2_fg}" stroke-opacity="0.3" stroke-width="0.9"/>
    <text x="642" y="209" font-size="10.8" font-weight="700" fill="{r2_fg}">V-R2: Satisfaction &amp; Reverse Trace</text>
    <text x="642" y="233" font-size="10" fill="#1e293b">Fwd: {report.forward_coverage_pct:.0f}% | Reverse Anti-Gold-Plate: {report.backward_traceability_pct:.0f}%</text>
    <text x="642" y="250" font-size="9.2" fill="#475569">Rules MH-05 Satisfaction &amp; MH-13 Multi-Edge</text>

    <rect x="684" y="102" width="266" height="68" fill="{r1_bg}" stroke="{r1_fg}" stroke-width="1.25"/>
    <line x1="684" y1="124" x2="950" y2="124" stroke="{r1_fg}" stroke-opacity="0.3" stroke-width="0.9"/>
    <text x="696" y="117" font-size="10.8" font-weight="700" fill="{r1_fg}">V-R1 (SVR): V&amp;V Closure &amp; Provenance</text>
    <text x="696" y="141" font-size="10" fill="#1e293b">{n_vers} IADT Verification Cases | {len(report.errors)} Err / {len(report.warnings)} Warn</text>
    <text x="696" y="158" font-size="9.2" fill="#475569">Rules MH-06 Verify, MH-11 Hierarchy &amp; MH-12 Hash</text>
  </g>

  <!-- Horizontal Verification Vectors -->
  <g font-family="Segoe UI, Arial, sans-serif">
    {_vec(136, 298, 682, r1_ok, f"validates ({n_vers} IADT cases)")}
    {_vec(228, 352, 628, r2_ok, f"verifies ({report.forward_coverage_pct:.0f}% / {report.backward_traceability_pct:.0f}%)")}
    {_vec(320, 406, 574, r3_ok, f"verifies ({n_math_ok}/{n_math} budgets)")}
  </g>
</svg>"""
    )


# ---------------------------------------------------------------------------
# 2. Requirement-to-Architecture Multi-Edge Linkage SVG
# ---------------------------------------------------------------------------


def render_requirement_linkage_svg(loaded: LoadedModel, req_id: str | None = None) -> str:
    """Render a Cameo-styled OMG SysML `req` diagram around `req_id`."""
    if not loaded.requirements:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 180" width="100%">'
            '<rect width="800" height="180" fill="#ffffff" stroke="#475971"/>'
            '<text x="400" y="95" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="13" fill="#475569">'
            "No requirements found in loaded SysML v2 model."
            "</text></svg>"
        )

    req = loaded.req_by_id.get(req_id or "") or sorted(loaded.requirements, key=lambda r: r.req_id)[0]
    rqn = req.qualified_name

    parents = [
        (loaded.req_by_qname[d.original_qname].req_id if d.original_qname in loaded.req_by_qname else _short(d.original_qname))
        for d in loaded.derivations
        if d.derived_qname == rqn
    ]
    traces_up = [
        (loaded.req_by_qname[t.target_qname].req_id if (t.target_qname or "") in loaded.req_by_qname else _short(t.target_qname))
        for t in loaded.traces
        if t.source_qname == rqn
    ]
    children = [
        (loaded.req_by_qname[d.derived_qname].req_id if d.derived_qname in loaded.req_by_qname else _short(d.derived_qname))
        for d in loaded.derivations
        if d.original_qname == rqn
    ]
    sats = sorted({_short(s.satisfying_qname) for s in loaded.satisfies if s.requirement_qname == rqn})
    vers = [
        f"{_short(v.verifier_qname)} [{v.method or 'IADT'} / {v.dal or '-'}]"
        for v in loaded.verifies
        if v.requirement_qname == rqn
    ]
    refines_set: set[str] = set()
    for rf in loaded.refines:
        if rf.target_qname == rqn:
            lbl = _short(rf.source_qname) or (_short(rf.source_chain[-1]) if rf.source_chain else "")
            if lbl:
                refines_set.add(lbl)
        elif rf.source_qname == rqn:
            lbl = _short(rf.target_qname) or (_short(rf.target_chain[-1]) if rf.target_chain else "")
            if lbl:
                refines_set.add(lbl)
    refines = sorted(refines_set)
    allocs = sorted(
        {
            f"{_short(a.source_qname)} -> {_short(a.target_qname)}"
            for a in loaded.allocations
            if str(a.metadata.get("TracedTo", {}).get("req_id", "")).strip() == req.req_id
            or _short(a.target_qname) in sats
        }
    )
    budgets = [
        f"{bc.name}: {bc.lhs_quantity.format_str() if bc.lhs_quantity else bc.lhs_expr} {bc.operator or '<='} {bc.rhs_quantity.format_str() if bc.rhs_quantity else bc.rhs_expr}"
        for bc in loaded.bound_constraints
        if str(bc.metadata.get("TracedTo", {}).get("req_id", "")).strip() == req.req_id
    ]

    satellites: list[tuple[str, str, list[str], int, int, str, str]] = [
        ("Parent / Trace Tier", "«derive / trace»", sorted(set(parents + traces_up)) or ["(Top-Level Spec)"], 26, 60, "#fffce8", "#6c5d3a"),
        ("Logical Modes & Functions", "«refine / allocate»", (refines + allocs)[:3] or ["(Direct Structural)"], 26, 180, "#f5f3ff", "#5b3a8a"),
        ("Derived Child Specs", "«derivation»", children[:3] or ["(Leaf Requirement)"], 26, 300, "#fffce8", "#6c5d3a"),
        ("Satisfying Architecture", "«satisfy»", sats or ["UNSATISFIED"], 794, 60, "#eef5fc", "#2c4a6e"),
        ("Quantitative Budgets", "«assert constraint»", budgets[:2] or ["(Qualitative / Structural)"], 794, 180, "#fef9ec", "#8a5a14"),
        ("V&V Verification Cases", "«verify»", vers or ["UNVERIFIED"], 794, 300, "#edf8f0", "#1b6e3c"),
    ]

    cards_svg: list[str] = []
    cx_left, cx_right = 402, 678
    cy_mid = 224
    card_w, card_h = 260, 90
    for title, stereo, items, bx, by, fill, stroke in satellites:
        is_left = bx < 400
        edge_x1 = bx + card_w if is_left else bx
        edge_x2 = cx_left if is_left else cx_right
        edge_y1 = by + card_h // 2
        mid_x = (edge_x1 + edge_x2) // 2
        cards_svg.append(
            f'<polyline points="{edge_x1},{edge_y1} {mid_x},{edge_y1} {mid_x},{cy_mid} {edge_x2},{cy_mid}" '
            f'fill="none" stroke="{stroke}" stroke-width="1.2" stroke-dasharray="5,3" marker-end="url(#arrowOpen)"/>'
            f'<rect x="{mid_x - 52}" y="{edge_y1 - 15}" width="104" height="16" fill="#ffffff" fill-opacity="0.95"/>'
            f'<text x="{mid_x}" y="{edge_y1 - 4}" text-anchor="middle" font-size="9" font-weight="600" fill="{stroke}">{_esc(stereo)}</text>'
            f'<rect x="{bx}" y="{by}" width="{card_w}" height="{card_h}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'
            f'<line x1="{bx}" y1="{by + 24}" x2="{bx + card_w}" y2="{by + 24}" stroke="{stroke}" stroke-opacity="0.3" stroke-width="0.9"/>'
            f'<text x="{bx + 10}" y="{by + 16}" font-size="10.5" font-weight="700" fill="{stroke}">{_esc(title)}</text>'
        )
        for idx, it in enumerate(items[:3]):
            cards_svg.append(
                f'<text x="{bx + 10}" y="{by + 42 + idx * 17}" font-size="9.8" fill="#1e293b">• {_esc(_trunc(it, 36))}</text>'
            )

    rat_note = req.rationale_text or str((req.provenance or {}).get("rationale") or "Approved baseline")
    cat_badge = str(req.req_meta.get("category") or "governed_requirement")
    clean_doc = " ".join(str(req.doc_text or "").split())
    wrapped_doc = textwrap.wrap(clean_doc, width=37)[:3]
    if len(clean_doc) > sum(len(ln) for ln in wrapped_doc) + 4 and wrapped_doc:
        wrapped_doc[-1] = _trunc(wrapped_doc[-1], 35)
    doc_lines_svg = "".join(
        f'<text x="415" y="{208 + idx * 15}" font-size="9.8" fill="#1e293b">{_esc(ln)}</text>'
        for idx, ln in enumerate(wrapped_doc)
    )

    return _compact_svg(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 426" width="100%" style="height:auto;" role="img" aria-label="Requirement Architecture Linkage View">
  {_svg_defs()}
  {_pentagon_frame(1080, 426, "req", f"[package] Requirements [ {req.req_id} — {_trunc(req.name, 36)} ]", tab_w=470)}

  <g font-family="Segoe UI, Arial, sans-serif">
    {''.join(cards_svg)}

    <!-- Central OMG SysML Requirement Node -->
    <g class="mh-svg-node" data-element-kind="req" data-element-id="{_esc(req.req_id)}" style="cursor:pointer;">
      <rect x="402" y="126" width="276" height="196" fill="#fffce8" stroke="#6c5d3a" stroke-width="1.6"/>
      <text x="540" y="144" text-anchor="middle" font-size="9.4" font-weight="600" fill="#6c5d3a">«requirement»</text>
      <text x="540" y="162" text-anchor="middle" font-size="12" font-weight="800" fill="#0f2540">&lt;'{_esc(req.req_id)}'&gt;</text>
      <text x="540" y="177" text-anchor="middle" font-size="10" font-weight="600" fill="#334155">{_esc(_trunc(req.name, 35))}</text>
      <line x1="402" y1="186" x2="678" y2="186" stroke="#6c5d3a" stroke-opacity="0.35" stroke-width="0.9"/>
      <text x="415" y="195" font-size="8.8" font-weight="700" fill="#6c5d3a">Category: {_esc(cat_badge)}</text>
      {doc_lines_svg}
      <line x1="402" y1="262" x2="678" y2="262" stroke="#6c5d3a" stroke-opacity="0.35" stroke-width="0.9"/>
      <text x="415" y="280" font-size="9.4" font-weight="600" fill="#475569">«rationale» {_esc(_trunc(rat_note, 34))}</text>
      <text x="415" y="299" font-size="9" fill="#64748b">Def: {_esc(_trunc(req.def_name or 'RequirementDef', 36))}</text>
    </g>
  </g>
</svg>"""
    )


# ---------------------------------------------------------------------------
# 3. Physical Interconnection & Conjugation IBD SVG (`SA-6` Scoped)
# ---------------------------------------------------------------------------


def _fmt_metric_str(val: Any) -> str:
    txt = str(val if val is not None else "")
    parts = txt.split(" ", 1)
    try:
        num = float(parts[0])
        num_str = f"{int(num)}" if num.is_integer() else f"{num:.3f}".rstrip("0").rstrip(".")
        return f"{num_str} {parts[1]}" if len(parts) == 2 else num_str
    except (ValueError, IndexError):
        return txt


def render_interconnection_ibd_svg(
    loaded: LoadedModel,
    report: ValidationReport | None = None,
    focus_filter: str | None = None,
) -> str:
    """Render an authentic Cameo-style OMG SysML Internal Block Diagram (`ibd`) with live attribute compartments."""
    container_names = {loaded.context_container_name, loaded.logical_container_name}
    usages = [
        p
        for p in loaded.parts
        if not p.is_definition and not p.is_soi and p.name and p.name not in container_names
    ]
    soi_def = next((p.name for p in loaded.parts if p.is_definition and p.is_soi), "SystemOfInterest")
    soi_usage_names = {p.name for p in loaded.parts if not p.is_definition and p.is_soi and p.name}

    # Resolve SoI boundary port delegations (`bind boundaryPort = internalPart.port`)
    boundary_port_to_internal: dict[str, str] = {}
    for conn in loaded.connections:
        if conn.kind != "binding":
            continue
        sc = conn.source_chain
        tc = conn.target_chain
        if len(sc) == 1 and len(tc) >= 2:
            boundary_port_to_internal[sc[0]] = tc[-2]
        elif len(tc) == 1 and len(sc) >= 2:
            boundary_port_to_internal[tc[0]] = sc[-2]

    focus_tok = (focus_filter or "").strip().lower()
    if focus_tok:
        matched_names = {
            p.name
            for p in usages
            if focus_tok in p.name.lower() or any(focus_tok in t.lower() for t in p.type_names)
        }
        for fl in loaded.flows:
            sp = _short(fl.source_part_qname)
            dp = _short(fl.target_part_qname)
            if sp in matched_names and dp:
                matched_names.add(dp)
            elif dp in matched_names and sp:
                matched_names.add(sp)
        scoped_usages = [p for p in usages if p.name in matched_names] if matched_names else list(usages)
    else:
        scoped_usages = list(usages)

    omitted_count = 0
    if len(scoped_usages) > 20:
        omitted_count = len(scoped_usages) - 20
        scoped_usages = scoped_usages[:20]

    ext_parts = sorted([p for p in scoped_usages if p.is_external], key=lambda p: p.name)
    sw_parts = sorted([p for p in scoped_usages if not p.is_external and p.is_switch], key=lambda p: p.name)
    lru_parts = sorted([p for p in scoped_usages if not p.is_external and not p.is_switch], key=lambda p: p.name)

    src_counts: dict[str, int] = {}
    dst_counts: dict[str, int] = {}
    for fl in loaded.flows:
        sp = _short(fl.source_part_qname)
        dp = _short(fl.target_part_qname)
        src_counts[sp] = src_counts.get(sp, 0) + 1
        dst_counts[dp] = dst_counts.get(dp, 0) + 1

    left_lrus: list[PartInfo] = []
    right_lrus: list[PartInfo] = []
    for p in lru_parts:
        if src_counts.get(p.name, 0) >= dst_counts.get(p.name, 0):
            left_lrus.append(p)
        else:
            right_lrus.append(p)
    if not right_lrus and len(left_lrus) >= 2:
        half = (len(left_lrus) + 1) // 2
        right_lrus = left_lrus[half:]
        left_lrus = left_lrus[:half]

    row_pitch = 132
    max_rows = max(len(ext_parts), len(left_lrus), len(sw_parts), len(right_lrus), 2)
    soi_x, soi_y, soi_w = 248, 52, 996
    soi_h = max(320, max_rows * row_pitch + 66)

    checks = report.math_checks if report is not None else []
    shown_checks = checks[:8]
    budget_rows = (len(shown_checks) + 3) // 4 if shown_checks else 0
    svg_h = soi_y + soi_h + 24 + budget_rows * 58 + (16 if budget_rows else 12)

    coords: dict[str, tuple[int, int, int, int]] = {}
    col_of: dict[str, int] = {}
    nodes_svg: list[str] = []

    def _draw_part_col(
        parts_list: list[PartInfo],
        col_idx: int,
        col_x: int,
        bw: int,
        start_y: int,
        box_fill: str,
        stroke: str,
        badge: str,
    ) -> None:
        for idx, pt in enumerate(parts_list):
            attr_items = [
                _fmt_attr_compact(k, v)
                for k, v in list(pt.attributes.items())[:3]
            ]
            bh = (50 + len(attr_items) * 14) if attr_items else 64
            by = start_y + idx * row_pitch
            coords[pt.name] = (col_x, by, bw, bh)
            col_of[pt.name] = col_idx
            tlabel = pt.type_names[0] if pt.type_names else "Block"
            attr_svg = ""
            if attr_items:
                attr_svg += f'<line x1="{col_x}" y1="{by + 42}" x2="{col_x + bw}" y2="{by + 42}" stroke="{stroke}" stroke-opacity="0.35" stroke-width="0.9"/>'
                for ai, albl in enumerate(attr_items):
                    attr_svg += (
                        f'<text x="{col_x + 9}" y="{by + 56 + ai * 14}" font-family="Consolas, Segoe UI, monospace" '
                        f'font-size="9.5" fill="#1e293b">{_esc(albl)}</text>'
                    )
            nodes_svg.append(
                f'<g class="mh-svg-node" data-element-kind="part" data-element-id="{_esc(pt.name)}" style="cursor:pointer;">'
                f'<rect x="{col_x}" y="{by}" width="{bw}" height="{bh}" rx="1.5" fill="{box_fill}" stroke="{stroke}" stroke-width="1.35"/>'
                f'<text x="{col_x + bw // 2}" y="{by + 15}" text-anchor="middle" font-size="9.4" font-weight="600" fill="{stroke}">{_esc(badge)}</text>'
                f'<text x="{col_x + bw // 2}" y="{by + 33}" text-anchor="middle" font-size="11.2" font-weight="700" fill="#0f172a">{_esc(_trunc(pt.name, 16))} : {_esc(_trunc(tlabel, 14))}</text>'
                f"{attr_svg}"
                f"</g>"
            )

    # Classic Cameo OMG SysML palette: warm sage external, warm ivory internal blocks, crisp ice-blue switches
    _draw_part_col(ext_parts, 0, 16, 178, 96, "#eef7e6", "#4b6b2c", "«external»")
    _draw_part_col(left_lrus, 1, 290, 204, 96, "#fffce8", "#6c5d3a", "«block»")
    _draw_part_col(sw_parts, 2, 666, 196, 96, "#eaf3fc", "#2c4a6e", "«switch»")
    _draw_part_col(right_lrus, 3, 1026, 204, 96, "#fffce8", "#6c5d3a", "«block»")

    flows_svg: list[str] = []
    pills_svg: list[str] = []
    placed_pills: list[tuple[float, float, float, float]] = []

    def _place_pill(cx: float, cy: float, label: str, accent: str = "#1e293b") -> None:
        pw = max(64.0, len(label) * 5.2 + 12.0)
        ph = 15.0
        best_y = cy
        for step in (0, -17, 17, -34, 34, -51, 51, -68, 68):
            cand_y = max(76.0, min(float(soi_y + soi_h - 14), cy + step))
            x0, y0, x1, y1 = cx - pw / 2.0 - 2.0, cand_y - ph / 2.0 - 2.0, cx + pw / 2.0 + 2.0, cand_y + ph / 2.0 + 2.0
            if not any(not (x1 < bx0 or x0 > bx1 or y1 < by0 or y0 > by1) for bx0, by0, bx1, by1 in placed_pills):
                best_y = cand_y
                placed_pills.append((x0, y0, x1, y1))
                break
        else:
            placed_pills.append((cx - pw / 2.0, best_y - ph / 2.0, cx + pw / 2.0, best_y + ph / 2.0))
        pills_svg.append(
            f'<rect x="{cx - pw / 2.0:.1f}" y="{best_y - ph / 2.0:.1f}" width="{pw:.1f}" height="{ph:.1f}" '
            f'fill="#ffffff" fill-opacity="0.94" stroke="#cbd5e1" stroke-width="0.6"/>'
            f'<text x="{cx:.1f}" y="{best_y + 3.0:.1f}" text-anchor="middle" font-size="8.6" font-weight="600" fill="{accent}">{_esc(label)}</text>'
        )

    out_slot: dict[str, int] = {}
    in_slot: dict[str, int] = {}
    drawn_edges: dict[tuple[str, str], list[str]] = {}
    edge_meta: dict[tuple[str, str], tuple[bool, str]] = {}
    boundary_flows: list[tuple[str, str, str, str, bool]] = []

    for fl in loaded.flows:
        sp = _short(fl.source_part_qname)
        dp = _short(fl.target_part_qname)
        dst_port = loaded.port_by_qname.get(fl.target_port_qname or "")
        conj_ok = dst_port.is_conjugated if dst_port is not None else True
        payload = fl.payload_types[0] if fl.payload_types else "item"

        if sp in coords and dp in soi_usage_names:
            boundary_flows.append((sp, _short(fl.target_port_qname), "in", payload, conj_ok))
            continue
        if dp in coords and sp in soi_usage_names:
            boundary_flows.append((dp, _short(fl.source_port_qname), "out", payload, conj_ok))
            continue
        if sp not in coords or dp not in coords or sp == dp:
            continue
        key = (sp, dp)
        if payload not in drawn_edges.setdefault(key, []):
            drawn_edges[key].append(payload)
        edge_meta[key] = (edge_meta.get(key, (True, ""))[0] and conj_ok, f"~{_short(fl.target_port_qname)}")

    # External <-> SoI boundary proxy ports + internal delegation bindings (`bind`)
    seen_bports: set[tuple[str, str, str]] = set()
    for b_idx, (ext_name, soi_port, direction, payload, conj_ok) in enumerate(boundary_flows):
        bkey = (ext_name, soi_port, direction)
        if bkey in seen_bports:
            continue
        seen_bports.add(bkey)
        ex, ey, ew, eh = coords[ext_name]
        py = ey + eh // 2 + ((b_idx % 3) - 1) * 14
        stroke_col = "#2c4a6e" if conj_ok else "#b42318"
        marker = "url(#arrowNavy)" if conj_ok else "url(#arrowRed)"

        if direction == "in":
            x_start, x_end = ex + ew, soi_x
        else:
            x_start, x_end = soi_x, ex + ew

        flows_svg.append(
            f'<line x1="{x_start}" y1="{py}" x2="{x_end}" y2="{py}" stroke="{stroke_col}" stroke-width="1.4" marker-end="{marker}"/>'
            f'<rect x="{ex + ew - 4.5}" y="{py - 4.5}" width="9" height="9" fill="#ffffff" stroke="{stroke_col}" stroke-width="1.2"/>'
            f'<rect x="{soi_x - 5}" y="{py - 5}" width="10" height="10" fill="#dbeafe" stroke="#2c4a6e" stroke-width="1.3"/>'
        )
        _place_pill((ex + ew + soi_x) / 2.0, py - 14, _trunc(payload, 16), stroke_col)

        deleg_part = boundary_port_to_internal.get(soi_port)
        if deleg_part and deleg_part in coords:
            ix, iy, _, ih = coords[deleg_part]
            iy_port = iy + ih // 2
            mid_bx = soi_x + 22
            flows_svg.append(
                f'<polyline points="{soi_x + 5},{py} {mid_bx},{py} {mid_bx},{iy_port} {ix},{iy_port}" '
                f'fill="none" stroke="#2c4a6e" stroke-width="1.2" stroke-dasharray="4,3" marker-end="url(#arrowNavy)"/>'
                f'<rect x="{ix - 4.5}" y="{iy_port - 4.5}" width="9" height="9" fill="#dbeafe" stroke="#2c4a6e" stroke-width="1.2"/>'
            )

    corridor_edges: dict[tuple[int, int], list[tuple[str, str, list[str]]]] = {}
    for (sp, dp), payloads in drawn_edges.items():
        c_pair = (min(col_of[sp], col_of[dp]), max(col_of[sp], col_of[dp]))
        corridor_edges.setdefault(c_pair, []).append((sp, dp, payloads))

    for c_pair, edge_list in corridor_edges.items():
        total_in_corridor = len(edge_list)
        for e_idx, (sp, dp, payloads) in enumerate(edge_list):
            sx, sy, sw, sh = coords[sp]
            dx, dy, dw, dh = coords[dp]
            conj_ok, _ = edge_meta[(sp, dp)]
            s_idx = out_slot.get(sp, 0)
            out_slot[sp] = s_idx + 1
            d_idx = in_slot.get(dp, 0)
            in_slot[dp] = d_idx + 1

            going_right = sx < dx
            x1 = sx + sw if going_right else sx
            x2 = dx if going_right else dx + dw
            y1 = sy + 30 + ((s_idx % 4) - 1.5) * 11
            y2 = dy + 30 + ((d_idx % 4) - 1.5) * 11

            stroke_col = "#2c4a6e" if conj_ok else "#b42318"
            marker = "url(#arrowNavy)" if conj_ok else "url(#arrowRed)"
            span = abs(x2 - x1)
            margin_x = min(28.0, span * 0.2)
            frac = (e_idx + 1) / (total_in_corridor + 1)
            mid_x = (min(x1, x2) + margin_x) + frac * max(10.0, span - 2 * margin_x)
            lbl = _trunc(", ".join(payloads), 21)

            flows_svg.append(
                f'<polyline points="{x1:.1f},{y1:.1f} {mid_x:.1f},{y1:.1f} {mid_x:.1f},{y2:.1f} {x2:.1f},{y2:.1f}" '
                f'fill="none" stroke="{stroke_col}" stroke-width="1.35" marker-end="{marker}"/>'
                f'<rect x="{x1 - 4.5:.1f}" y="{y1 - 4.5:.1f}" width="9" height="9" fill="#ffffff" stroke="{stroke_col}" stroke-width="1.2"/>'
                f'<rect x="{x2 - 4.5:.1f}" y="{y2 - 4.5:.1f}" width="9" height="9" fill="#dbeafe" stroke="{stroke_col}" stroke-width="1.2"/>'
            )
            lbl_x = (x1 + x2) / 2.0 + ((e_idx % 2) * 26 - 13)
            lbl_y = (y1 + y2) / 2.0
            _place_pill(lbl_x, lbl_y, lbl, "#0f172a" if conj_ok else "#b42318")

    # Crisp bottom Quantitative Margin Strip (Cameo tabular readout boxes)
    margin_badges: list[str] = []
    for idx, mc in enumerate(shown_checks):
        row_i, col_i = divmod(idx, 4)
        bx = 18 + col_i * 314
        by = soi_y + soi_h + 16 + row_i * 52
        ok = bool(mc.get("passed"))
        m_bg = "#edf8f0" if ok else "#fef2f2"
        m_fg = "#1b6e3c" if ok else "#b42318"
        actual_s = _fmt_metric_str(mc.get("actual"))
        limit_s = _fmt_metric_str(mc.get("limit"))
        margin_s = _fmt_metric_str(mc.get("margin"))
        c_lbl = _trunc(f"{mc.get('constraint')}: {actual_s} {mc.get('operator')} {limit_s}", 45)
        m_lbl = f"Margin: {margin_s} ({'PASS' if ok else 'FAIL'})"
        margin_badges.append(
            f'<g class="mh-svg-node" data-element-kind="budget" data-element-id="{_esc(mc.get("constraint", ""))}" style="cursor:pointer;">'
            f'<rect x="{bx}" y="{by}" width="302" height="44" fill="{m_bg}" stroke="{m_fg}" stroke-width="1.1"/>'
            f'<text x="{bx + 9}" y="{by + 18}" font-size="9.4" font-weight="700" fill="{m_fg}">{_esc(c_lbl)}</text>'
            f'<text x="{bx + 9}" y="{by + 34}" font-family="Consolas, Segoe UI, monospace" font-size="8.8" fill="#334155">{_esc(m_lbl)}</text>'
            f"</g>"
        )

    scope_banner = ""
    if omitted_count > 0:
        scope_banner = (
            f'<text x="640" y="42" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" '
            f'font-size="10" font-weight="600" fill="#b45309">'
            f"Neighborhood Scoped View: showing 20 parts (+{omitted_count} additional parts scoped — apply focus filter)"
            f"</text>"
        )

    return _compact_svg(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 {svg_h}" width="100%" style="height:auto;" role="img" aria-label="Physical Interconnection Block Diagram">
  {_svg_defs()}
  {_pentagon_frame(1280, svg_h, "ibd", f"[block] {soi_def} [ Port -> ~Port Interconnection ]", tab_w=405)}

  <g font-family="Segoe UI, Arial, sans-serif" font-size="9.2" fill="#475569">
    <rect x="860" y="9" width="8" height="8" fill="#ffffff" stroke="#2c4a6e" stroke-width="1.1"/>
    <text x="873" y="16">Base Port (out)</text>
    <rect x="952" y="9" width="8" height="8" fill="#dbeafe" stroke="#2c4a6e" stroke-width="1.1"/>
    <text x="965" y="16">Conjugated (~in)</text>
    <line x1="1064" y1="13" x2="1088" y2="13" stroke="#2c4a6e" stroke-width="1.4"/>
    <text x="1093" y="16">Flow</text>
    <line x1="1136" y1="13" x2="1160" y2="13" stroke="#2c4a6e" stroke-width="1.2" stroke-dasharray="4,3"/>
    <text x="1165" y="16">Boundary Bind</text>
  </g>
  {scope_banner}

  <!-- System-of-Interest Boundary Frame -->
  <rect x="{soi_x}" y="{soi_y}" width="{soi_w}" height="{soi_h}" fill="#fafcfe" stroke="#2c4a6e" stroke-width="1.4" stroke-dasharray="6,3"/>
  <text x="{soi_x + 12}" y="{soi_y + 18}" font-family="Segoe UI, Arial, sans-serif" font-size="10.8" font-weight="700" fill="#0f2540">
    «system» {_esc(soi_def)}
  </text>

  <g font-family="Segoe UI, Arial, sans-serif">
    {''.join(flows_svg)}
    {''.join(nodes_svg)}
    {''.join(pills_svg)}
    {''.join(margin_badges)}
  </g>
</svg>"""
    )
