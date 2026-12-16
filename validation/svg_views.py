"""ModelHarness v2.1 — Zero-Dependency Pure-Python MBSE & SE Vee SVG Views (`MH-SYS-10`, `SE-9`, `SA-6`).

Generates 100% valid XML (`xmlns="http://www.w3.org/2000/svg"`) purely from Python stdlib (`html.escape`)
and the validated `sysml-sdk` AST (`LoadedModel` + `ValidationReport`):
  1. `render_se_vee_closure_svg`: ISO/IEC/IEEE 15288 / INCOSE Systems Engineering Vee Lifecycle Closure
     Diagram (`SRR -> SFR/PDR -> CDR -> TRR/SVR`) with live Left-to-Right verification closure metrics (`SE-9`).
  2. `render_requirement_linkage_svg`: Multi-relationship Requirement Linkage Diagram (`«derive»`, `«trace»`,
     `«allocate»`, `«satisfy»`, `«refine»`, `«verify»`, `«rationale»`).
  3. `render_interconnection_ibd_svg`: Physical Interconnection Block Diagram (IBD) showing Sender `Port` ->
     Redundant Switches -> Conjugated Receiver `~Port`, flow assurance badges, quantitative margins, and
     `>20`-part neighborhood scoping (`SA-6`).
"""

from __future__ import annotations

import html
from typing import Any

from core.parser_adapter import LoadedModel, PartInfo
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


def _svg_defs() -> str:
    return """
  <defs>
    <marker id="arrowNavy" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1e3a8a" />
    </marker>
    <marker id="arrowGreen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#15803d" />
    </marker>
    <marker id="arrowRed" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#b91c1c" />
    </marker>
    <marker id="arrowSlate" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569" />
    </marker>
  </defs>"""


# ---------------------------------------------------------------------------
# 1. Systems Engineering Vee Lifecycle Closure SVG (`SE-9`)
# ---------------------------------------------------------------------------


def render_se_vee_closure_svg(loaded: LoadedModel, report: ValidationReport) -> str:
    """Render an ISO/IEC/IEEE 15288 SE Vee Lifecycle Closure SVG pairing Left-Wing vs Right-Wing rungs."""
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
        return ("#ecfdf5", "#15803d", "CLOSED / PASS") if ok else ("#fef2f2", "#b91c1c", "OPEN / ACTION")

    r1_bg, r1_fg, r1_lbl = _badge_colors(r1_ok)
    r2_bg, r2_fg, r2_lbl = _badge_colors(r2_ok)
    r3_bg, r3_fg, r3_lbl = _badge_colors(r3_ok)
    ap_bg, ap_fg, ap_lbl = _badge_colors(apex_ok)

    gates = [
        ("SRR", "System Requirements Review", 155, n_reqs > 0),
        ("SFR / PDR", "Functional & Prelim Design", 375, n_reqs > 0 and r2_ok),
        ("CDR", "Critical Design & Synthesis", 595, apex_ok),
        ("TRR / SVR", "Test Readiness & System Verif.", 825, report.passed),
    ]
    gate_nodes: list[str] = []
    for code, sub, gx, g_ok in gates:
        g_fill = "#eff6ff" if g_ok else "#fef2f2"
        g_stroke = "#1d4ed8" if g_ok else "#b91c1c"
        gate_nodes.append(
            f'<rect x="{gx - 95}" y="44" width="190" height="38" rx="6" fill="{g_fill}" stroke="{g_stroke}" stroke-width="1.4"/>'
            f'<text x="{gx}" y="60" text-anchor="middle" font-size="11" font-weight="700" fill="{g_stroke}">{_esc(code)}</text>'
            f'<text x="{gx}" y="74" text-anchor="middle" font-size="9.5" fill="#475569">{_esc(sub)}</text>'
        )

    def _vec(y: int, x1: int, x2: int, ok: bool, label: str) -> str:
        col = "#15803d" if ok else "#b91c1c"
        mk = "url(#arrowGreen)" if ok else "url(#arrowRed)"
        mid = (x1 + x2) // 2
        return (
            f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{col}" stroke-width="1.8" '
            f'stroke-dasharray="6,4" marker-end="{mk}" marker-start="{mk}"/>'
            f'<rect x="{mid - 82}" y="{y - 11}" width="164" height="20" rx="10" fill="#ffffff" stroke="{col}" stroke-width="1"/>'
            f'<text x="{mid}" y="{y + 3}" text-anchor="middle" font-size="10" font-weight="600" fill="{col}">{_esc(label)}</text>'
        )

    pkg_title = ", ".join(report.target_packages) if report.target_packages else loaded.source_path.stem

    return _compact_svg(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 470" width="100%" style="height:auto;" role="img" aria-label="Systems Engineering Vee Closure Diagram">
  {_svg_defs()}
  <rect x="0" y="0" width="980" height="470" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>
  <text x="490" y="26" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="15" font-weight="700" fill="#0f172a">
    Systems Engineering Vee Lifecycle Closure — {_esc(pkg_title)}
  </text>

  <!-- Standard ISO/IEC/IEEE 15288 Technical Review Gate Ribbon -->
  <line x1="155" y1="63" x2="825" y2="63" stroke="#94a3b8" stroke-width="2"/>
  <g font-family="Segoe UI, Arial, sans-serif">{''.join(gate_nodes)}</g>

  <!-- Vee Structural Backbone -->
  <path d="M 135 120 L 420 392 L 560 392 L 845 120" fill="none" stroke="#dbeafe" stroke-width="20" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Left Wing Rungs (Top-Down Decomposition) -->
  <g font-family="Segoe UI, Arial, sans-serif">
    <!-- L1 -->
    <rect x="30" y="102" width="265" height="68" rx="8" fill="#ffffff" stroke="#1e3a8a" stroke-width="1.6"/>
    <text x="44" y="122" font-size="11.5" font-weight="700" fill="#1e3a8a">V-L1/L2: Tiered Requirements Baseline</text>
    <text x="44" y="140" font-size="10.5" fill="#334155">{n_reqs} Governed Requirements | {n_drvs} Derive/Trace Links</text>
    <text x="44" y="156" font-size="9.5" fill="#64748b">SRR Gate: Anatomy, EARS/Slots &amp; Hierarchy</text>

    <!-- L2 -->
    <rect x="85" y="194" width="265" height="68" rx="8" fill="#ffffff" stroke="#1e3a8a" stroke-width="1.6"/>
    <text x="99" y="214" font-size="11.5" font-weight="700" fill="#1e3a8a">V-L3: Logical Functions &amp; Modes</text>
    <text x="99" y="232" font-size="10.5" fill="#334155">{n_acts} Actions | {n_states} States | {n_allocs} Allocations/Refines</text>
    <text x="99" y="248" font-size="9.5" fill="#64748b">SFR Gate: Behavior-to-Structure Allocation</text>

    <!-- L3 -->
    <rect x="140" y="286" width="265" height="68" rx="8" fill="#ffffff" stroke="#1e3a8a" stroke-width="1.6"/>
    <text x="154" y="306" font-size="11.5" font-weight="700" fill="#1e3a8a">V-L4: Physical LRUs &amp; Conjugated ICDs</text>
    <text x="154" y="324" font-size="10.5" fill="#334155">{n_parts} Subsystems/LRUs | {n_ports} Ports | {n_flows} Directed Flows</text>
    <text x="154" y="340" font-size="9.5" fill="#64748b">PDR Gate: ~Port Conjugation &amp; Physical Budgets</text>

    <!-- Vee Apex -->
    <rect x="285" y="376" width="410" height="74" rx="9" fill="{ap_bg}" stroke="{ap_fg}" stroke-width="1.8"/>
    <text x="490" y="397" text-anchor="middle" font-size="12" font-weight="700" fill="{ap_fg}">VEE APEX (CDR): Verified SysML v2 Baseline ({ap_lbl})</text>
    <text x="490" y="416" text-anchor="middle" font-size="10.5" fill="#1e293b">MH-01 Syntax &amp; MH-02 Deep References: {len(loaded.syntax_errors)} syntax / {len(loaded.unresolved_refs)} unresolved</text>
    <text x="490" y="434" text-anchor="middle" font-size="10" fill="#475569">Cameo 2026x Community Budget: {report.semantic_element_count} semantic ({est_elems} bundled) / 500 max</text>

    <!-- Right Wing Rungs (Bottom-Up Verification & Validation) -->
    <!-- R3 -->
    <rect x="575" y="286" width="265" height="68" rx="8" fill="{r3_bg}" stroke="{r3_fg}" stroke-width="1.6"/>
    <text x="589" y="306" font-size="11.5" font-weight="700" fill="{r3_fg}">V-R3: ICD, Redundancy &amp; Budget Math</text>
    <text x="589" y="324" font-size="10.5" fill="#1e293b">Rollups: {n_math_ok}/{n_math} PASS | Status: {r3_lbl}</text>
    <text x="589" y="340" font-size="9.5" fill="#475569">Rules MH-03..04, MH-07..10, MH-14 Conservation</text>

    <!-- R2 -->
    <rect x="630" y="194" width="265" height="68" rx="8" fill="{r2_bg}" stroke="{r2_fg}" stroke-width="1.6"/>
    <text x="644" y="214" font-size="11.5" font-weight="700" fill="{r2_fg}">V-R2: Satisfaction &amp; Reverse Trace</text>
    <text x="644" y="232" font-size="10.5" fill="#1e293b">Fwd: {report.forward_coverage_pct:.0f}% | Reverse Anti-Gold-Plate: {report.backward_traceability_pct:.0f}%</text>
    <text x="644" y="248" font-size="9.5" fill="#475569">Rules MH-05 Satisfaction &amp; MH-13 Multi-Edge</text>

    <!-- R1 -->
    <rect x="685" y="102" width="265" height="68" rx="8" fill="{r1_bg}" stroke="{r1_fg}" stroke-width="1.6"/>
    <text x="699" y="122" font-size="11.5" font-weight="700" fill="{r1_fg}">V-R1 (SVR): V&amp;V Closure &amp; Provenance</text>
    <text x="699" y="140" font-size="10.5" fill="#1e293b">{n_vers} IADT Verification Cases | {len(report.errors)} Err / {len(report.warnings)} Warn</text>
    <text x="699" y="156" font-size="9.5" fill="#475569">Rules MH-06 Verify, MH-11 Hierarchy &amp; MH-12 Hash</text>
  </g>

  <!-- Horizontal SE Vee Verification Vectors -->
  <g font-family="Segoe UI, Arial, sans-serif">
    {_vec(136, 300, 680, r1_ok, f"validates ({n_vers} IADT cases)")}
    {_vec(228, 355, 625, r2_ok, f"verifies ({report.forward_coverage_pct:.0f}% / {report.backward_traceability_pct:.0f}%)")}
    {_vec(320, 410, 570, r3_ok, f"verifies ({n_math_ok}/{n_math} budgets)")}
  </g>
</svg>"""
    )


# ---------------------------------------------------------------------------
# 2. Requirement-to-Architecture Multi-Edge Linkage SVG
# ---------------------------------------------------------------------------


def render_requirement_linkage_svg(loaded: LoadedModel, req_id: str | None = None) -> str:
    """Render a multi-relationship diagram around `req_id` (`derive/trace`, `allocate`, `satisfy`, `refine`, `verify`)."""
    if not loaded.requirements:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 180" width="100%">'
            '<rect width="800" height="180" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>'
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

    satellites: list[tuple[str, str, list[str], int, int, str]] = [
        ("Parent / Trace Tier", "«derive / trace»", sorted(set(parents + traces_up)) or ["(Top-Level Spec)"], 40, 62, "#1d4ed8"),
        ("Logical Modes & Functions", "«refine / allocate»", (refines + allocs)[:3] or ["(Direct Structural)"], 40, 178, "#7c3aed"),
        ("Derived Child Specs", "«derivation»", children[:3] or ["(Leaf Requirement)"], 40, 294, "#0369a1"),
        ("Satisfying Architecture", "«satisfy»", sats or ["UNSATISFIED"], 650, 62, "#15803d"),
        ("Quantitative Budgets", "«assert constraint»", budgets[:2] or ["(Qualitative / Structural)"], 650, 178, "#b45309"),
        ("V&V Verification Cases", "«verify»", vers or ["UNVERIFIED"], 650, 294, "#0f766e"),
    ]

    cards_svg: list[str] = []
    cx_left, cx_right = 335, 585
    cy_mid = 210
    for title, stereo, items, bx, by, accent in satellites:
        is_left = bx < 300
        edge_x1 = bx + 230 if is_left else bx
        edge_x2 = cx_left if is_left else cx_right
        edge_y1 = by + 40
        mid_x = (edge_x1 + edge_x2) // 2
        mid_y = (edge_y1 + cy_mid) // 2
        cards_svg.append(
            f'<line x1="{edge_x1}" y1="{edge_y1}" x2="{edge_x2}" y2="{cy_mid}" stroke="{accent}" stroke-width="1.6" marker-end="url(#arrowSlate)"/>'
            f'<text x="{mid_x}" y="{mid_y - 4}" text-anchor="middle" font-size="9.5" font-weight="600" fill="{accent}">{_esc(stereo)}</text>'
            f'<rect x="{bx}" y="{by}" width="230" height="82" rx="7" fill="#ffffff" stroke="{accent}" stroke-width="1.5"/>'
            f'<text x="{bx + 12}" y="{by + 20}" font-size="11" font-weight="700" fill="{accent}">{_esc(title)}</text>'
        )
        for idx, it in enumerate(items[:3]):
            cards_svg.append(
                f'<text x="{bx + 12}" y="{by + 39 + idx * 16}" font-size="10" fill="#1e293b">• {_esc(_trunc(it, 33))}</text>'
            )

    rat_note = req.rationale_text or str((req.provenance or {}).get("rationale") or "Approved baseline")
    cat_badge = str(req.req_meta.get("category") or "governed_requirement")

    return _compact_svg(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 405" width="100%" style="height:auto;" role="img" aria-label="Requirement Architecture Linkage View">
  {_svg_defs()}
  <rect x="0" y="0" width="920" height="405" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>
  <text x="460" y="28" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="14.5" font-weight="700" fill="#0f172a">
    MBSE Requirement-to-Architecture Multi-Edge Linkage — {_esc(req.req_id)} ({_esc(req.name)})
  </text>

  <g font-family="Segoe UI, Arial, sans-serif">
    {''.join(cards_svg)}

    <!-- Central Requirement Node -->
    <rect x="335" y="132" width="250" height="156" rx="9" fill="#eff6ff" stroke="#1e3a8a" stroke-width="2"/>
    <text x="460" y="155" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1e3a8a">&lt;'{_esc(req.req_id)}'&gt; {_esc(_trunc(req.name, 22))}</text>
    <text x="460" y="173" text-anchor="middle" font-size="10" font-weight="600" fill="#3b82f6">Category: {_esc(cat_badge)}</text>
    <text x="349" y="196" font-size="10" fill="#1e293b">{_esc(_trunc(req.doc_text, 38))}</text>
    <text x="349" y="212" font-size="10" fill="#1e293b">{_esc(_trunc(req.doc_text[38:76], 38))}</text>
    <line x1="347" y1="226" x2="573" y2="226" stroke="#bfdbfe" stroke-width="1"/>
    <text x="349" y="244" font-size="9.5" font-weight="600" fill="#475569">«rationale» {_esc(_trunc(rat_note, 34))}</text>
    <text x="349" y="262" font-size="9" fill="#64748b">Def: {_esc(_trunc(req.def_name or 'RequirementDef', 32))}</text>
  </g>
</svg>"""
    )


# ---------------------------------------------------------------------------
# 3. Physical Interconnection & Conjugation IBD SVG (`SA-6` Scoped)
# ---------------------------------------------------------------------------


def render_interconnection_ibd_svg(
    loaded: LoadedModel,
    report: ValidationReport | None = None,
    focus_filter: str | None = None,
) -> str:
    """Render a Physical Interconnection Block Diagram (IBD) with `~Port` conjugation & `>20`-part scoping (`SA-6`)."""
    container_names = {loaded.context_container_name, loaded.logical_container_name}
    usages = [
        p
        for p in loaded.parts
        if not p.is_definition and not p.is_soi and p.name and p.name not in container_names
    ]
    soi_def = next((p.name for p in loaded.parts if p.is_definition and p.is_soi), "SystemOfInterest")

    focus_tok = (focus_filter or "").strip().lower()
    if focus_tok:
        matched_names = {p.name for p in usages if focus_tok in p.name.lower() or any(focus_tok in t.lower() for t in p.type_names)}
        # Include 1-hop flow neighbors of matched parts
        for fl in loaded.flows:
            sp = _short(fl.source_part_qname)
            dp = _short(fl.target_part_qname)
            if sp in matched_names and dp:
                matched_names.add(dp)
            elif dp in matched_names and sp:
                matched_names.add(sp)
        if matched_names:
            scoped_usages = [p for p in usages if p.name in matched_names]
        else:
            scoped_usages = list(usages)
    else:
        scoped_usages = list(usages)

    omitted_count = 0
    if len(scoped_usages) > 20:
        omitted_count = len(scoped_usages) - 20
        scoped_usages = scoped_usages[:20]

    ext_parts = sorted([p for p in scoped_usages if p.is_external], key=lambda p: p.name)
    sw_parts = sorted([p for p in scoped_usages if not p.is_external and p.is_switch], key=lambda p: p.name)
    lru_parts = sorted([p for p in scoped_usages if not p.is_external and not p.is_switch], key=lambda p: p.name)

    # Split non-switch LRUs into sender/left column vs receiver/right column based on flow endpoints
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

    max_rows = max(len(ext_parts), len(left_lrus), len(sw_parts), len(right_lrus), 2)
    soi_h = max(250, max_rows * 86 + 52)
    svg_h = soi_h + 156

    coords: dict[str, tuple[int, int, int, int]] = {}  # part_name -> (x, y, w, h)
    nodes_svg: list[str] = []

    def _draw_part_col(parts_list: list[PartInfo], col_x: int, start_y: int, box_fill: str, stroke: str, badge: str) -> None:
        bw, bh = 182, 58
        for idx, pt in enumerate(parts_list):
            by = start_y + idx * 86
            coords[pt.name] = (col_x, by, bw, bh)
            tlabel = pt.type_names[0] if pt.type_names else "Block"
            nodes_svg.append(
                f'<rect x="{col_x}" y="{by}" width="{bw}" height="{bh}" rx="3" fill="{box_fill}" stroke="{stroke}" stroke-width="1.5"/>'
                f'<line x1="{col_x}" y1="{by + 20}" x2="{col_x + bw}" y2="{by + 20}" stroke="{stroke}" stroke-opacity="0.25" stroke-width="1"/>'
                f'<text x="{col_x + bw // 2}" y="{by + 14}" text-anchor="middle" font-size="9.5" font-weight="600" fill="{stroke}">{_esc(badge)}</text>'
                f'<text x="{col_x + bw // 2}" y="{by + 38}" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">{_esc(_trunc(pt.name, 16))} : {_esc(_trunc(tlabel, 13))}</text>'
            )

    _draw_part_col(ext_parts, 24, 102, "#fefce8", "#854d0e", "«external»")
    _draw_part_col(left_lrus, 268, 102, "#ffffff", "#003e63", "«block»")
    _draw_part_col(sw_parts, 586, 102, "#f0f7ff", "#005686", "«switch»")
    _draw_part_col(right_lrus, 904, 102, "#ffffff", "#0f766e", "«block»")

    # Draw directed flows with SysML proxy port squares & clean non-overlapping channel badges
    flows_svg: list[str] = []
    out_slot: dict[str, int] = {}
    in_slot: dict[str, int] = {}
    drawn_edges: dict[tuple[str, str], list[str]] = {}
    edge_meta: dict[tuple[str, str], tuple[bool, str]] = {}

    for fl in loaded.flows:
        sp = _short(fl.source_part_qname)
        dp = _short(fl.target_part_qname)
        if sp not in coords or dp not in coords or sp == dp:
            continue
        dst_port = loaded.port_by_qname.get(fl.target_port_qname or "")
        conj_ok = dst_port.is_conjugated if dst_port is not None else True
        payload = fl.payload_types[0] if fl.payload_types else "item"
        key = (sp, dp)
        if payload not in drawn_edges.setdefault(key, []):
            drawn_edges[key].append(payload)
        edge_meta[key] = (edge_meta.get(key, (True, ""))[0] and conj_ok, f"~{_short(fl.target_port_qname)}")

    for (sp, dp), payloads in drawn_edges.items():
        sx, sy, sw, sh = coords[sp]
        dx, dy, dw, dh = coords[dp]
        conj_ok, _ = edge_meta[(sp, dp)]
        s_idx = out_slot.get(sp, 0)
        out_slot[sp] = s_idx + 1
        d_idx = in_slot.get(dp, 0)
        in_slot[dp] = d_idx + 1

        x1 = sx + sw if sx < dx else sx
        x2 = dx if sx < dx else dx + dw
        y1 = sy + 28 + ((s_idx % 3) - 1) * 11
        y2 = dy + 28 + ((d_idx % 3) - 1) * 11

        stroke_col = "#005686" if conj_ok else "#b91c1c"
        marker = "url(#arrowNavy)" if conj_ok else "url(#arrowRed)"
        mid_x = (x1 + x2) // 2 + ((s_idx % 2) * 14 - 7)
        lbl = _trunc(", ".join(payloads), 19)
        pill_w = max(72, len(lbl) * 5 + 16)
        lbl_y = (y1 + y2) // 2

        flows_svg.append(
            f'<polyline points="{x1},{y1} {mid_x},{y1} {mid_x},{y2} {x2},{y2}" fill="none" stroke="{stroke_col}" stroke-width="1.4" marker-end="{marker}"/>'
            f'<rect x="{x1 - 4}" y="{y1 - 4}" width="8" height="8" fill="#ffffff" stroke="{stroke_col}" stroke-width="1.3"/>'
            f'<rect x="{x2 - 4}" y="{y2 - 4}" width="8" height="8" fill="#e0f2fe" stroke="{stroke_col}" stroke-width="1.3"/>'
            f'<rect x="{mid_x - pill_w // 2}" y="{lbl_y - 8}" width="{pill_w}" height="15" rx="2" fill="#ffffff" fill-opacity="0.92" stroke="#cbd5e1" stroke-width="0.8"/>'
            f'<text x="{mid_x}" y="{lbl_y + 3}" text-anchor="middle" font-size="8.8" font-weight="600" fill="#0f172a">{_esc(lbl)}</text>'
        )

    # Quantitative Margin Strip at bottom
    margin_badges: list[str] = []
    checks = report.math_checks if report is not None else []
    for idx, mc in enumerate(checks[:4]):
        bx = 28 + idx * 276
        by = soi_h + 88
        ok = bool(mc.get("passed"))
        m_bg = "#f0fdf4" if ok else "#fef2f2"
        m_fg = "#15803d" if ok else "#b91c1c"
        c_lbl = _trunc(f"{mc.get('constraint')}: {mc.get('actual')} {mc.get('operator')} {mc.get('limit')}", 38)
        m_lbl = f"Margin: {mc.get('margin')} ({'PASS' if ok else 'FAIL'})"
        margin_badges.append(
            f'<rect x="{bx}" y="{by}" width="262" height="44" rx="3" fill="{m_bg}" stroke="{m_fg}" stroke-width="1.2"/>'
            f'<text x="{bx + 10}" y="{by + 18}" font-size="9.5" font-weight="700" fill="{m_fg}">{_esc(c_lbl)}</text>'
            f'<text x="{bx + 10}" y="{by + 34}" font-size="9" fill="#334155">{_esc(m_lbl)}</text>'
        )

    scope_banner = ""
    if omitted_count > 0:
        scope_banner = (
            f'<text x="580" y="46" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" '
            f'font-size="10" font-weight="600" fill="#b45309">'
            f"Neighborhood Scoped View: showing 20 parts (+{omitted_count} additional parts scoped — apply focus filter)"
            f"</text>"
        )

    return _compact_svg(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 {svg_h}" width="100%" style="height:auto;" role="img" aria-label="Physical Interconnection Block Diagram">
  {_svg_defs()}
  <rect x="0" y="0" width="1160" height="{svg_h}" rx="4" fill="#ffffff" stroke="#c8d1dc" stroke-width="1.2"/>
  <rect x="0" y="0" width="295" height="24" rx="2" fill="#f1f5f9" stroke="#c8d1dc" stroke-width="1"/>
  <text x="10" y="16" font-family="Consolas, Segoe UI, sans-serif" font-size="11" font-weight="700" fill="#003e63">
    ibd [block] {_esc(soi_def)} [Port -&gt; ~Port]
  </text>
  {scope_banner}

  <!-- System-of-Interest Boundary Frame -->
  <rect x="242" y="56" width="886" height="{soi_h}" rx="3" fill="#f8fafc" stroke="#003e63" stroke-width="1.5" stroke-dasharray="6,4"/>
  <text x="254" y="76" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="#003e63">
    «system» {_esc(soi_def)}
  </text>

  <g font-family="Segoe UI, Arial, sans-serif">
    {''.join(flows_svg)}
    {''.join(nodes_svg)}
    {''.join(margin_badges)}
  </g>
</svg>"""
    )
