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
import textwrap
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
        ("Parent / Trace Tier", "«derive / trace»", sorted(set(parents + traces_up)) or ["(Top-Level Spec)"], 28, 64, "#1d4ed8"),
        ("Logical Modes & Functions", "«refine / allocate»", (refines + allocs)[:3] or ["(Direct Structural)"], 28, 184, "#7c3aed"),
        ("Derived Child Specs", "«derivation»", children[:3] or ["(Leaf Requirement)"], 28, 304, "#0369a1"),
        ("Satisfying Architecture", "«satisfy»", sats or ["UNSATISFIED"], 792, 64, "#15803d"),
        ("Quantitative Budgets", "«assert constraint»", budgets[:2] or ["(Qualitative / Structural)"], 792, 184, "#b45309"),
        ("V&V Verification Cases", "«verify»", vers or ["UNVERIFIED"], 792, 304, "#0f766e"),
    ]

    cards_svg: list[str] = []
    cx_left, cx_right = 405, 675
    cy_mid = 230
    card_w, card_h = 260, 88
    for title, stereo, items, bx, by, accent in satellites:
        is_left = bx < 400
        edge_x1 = bx + card_w if is_left else bx
        edge_x2 = cx_left if is_left else cx_right
        edge_y1 = by + card_h // 2
        mid_x = (edge_x1 + edge_x2) // 2
        mid_y = (edge_y1 + cy_mid) // 2
        pill_w = max(78, len(stereo) * 5 + 16)
        cards_svg.append(
            f'<line x1="{edge_x1}" y1="{edge_y1}" x2="{edge_x2}" y2="{cy_mid}" stroke="{accent}" stroke-width="1.6" marker-end="url(#arrowSlate)"/>'
            f'<rect x="{mid_x - pill_w // 2}" y="{mid_y - 10}" width="{pill_w}" height="18" rx="9" fill="#ffffff" stroke="{accent}" stroke-width="0.9"/>'
            f'<text x="{mid_x}" y="{mid_y + 3}" text-anchor="middle" font-size="9.2" font-weight="600" fill="{accent}">{_esc(stereo)}</text>'
            f'<rect x="{bx}" y="{by}" width="{card_w}" height="{card_h}" rx="7" fill="#ffffff" stroke="{accent}" stroke-width="1.5"/>'
            f'<text x="{bx + 12}" y="{by + 21}" font-size="11" font-weight="700" fill="{accent}">{_esc(title)}</text>'
        )
        for idx, it in enumerate(items[:3]):
            cards_svg.append(
                f'<text x="{bx + 12}" y="{by + 41 + idx * 17}" font-size="10" fill="#1e293b">• {_esc(_trunc(it, 36))}</text>'
            )

    rat_note = req.rationale_text or str((req.provenance or {}).get("rationale") or "Approved baseline")
    cat_badge = str(req.req_meta.get("category") or "governed_requirement")
    clean_doc = " ".join(str(req.doc_text or "").split())
    wrapped_doc = textwrap.wrap(clean_doc, width=37)[:3]
    if len(clean_doc) > sum(len(ln) for ln in wrapped_doc) + 4 and wrapped_doc:
        wrapped_doc[-1] = _trunc(wrapped_doc[-1], 35)
    doc_lines_svg = "".join(
        f'<text x="419" y="{206 + idx * 15}" font-size="10" fill="#1e293b">{_esc(ln)}</text>'
        for idx, ln in enumerate(wrapped_doc)
    )

    return _compact_svg(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 430" width="100%" style="height:auto;" role="img" aria-label="Requirement Architecture Linkage View">
  {_svg_defs()}
  <rect x="0" y="0" width="1080" height="430" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>
  <text x="540" y="30" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="14.5" font-weight="700" fill="#0f172a">
    MBSE Requirement-to-Architecture Multi-Edge Linkage — {_esc(req.req_id)} ({_esc(_trunc(req.name, 42))})
  </text>

  <g font-family="Segoe UI, Arial, sans-serif">
    {''.join(cards_svg)}

    <!-- Central Requirement Node -->
    <g class="mh-svg-node" data-element-kind="req" data-element-id="{_esc(req.req_id)}" style="cursor:pointer;">
      <rect x="405" y="132" width="270" height="186" rx="9" fill="#eff6ff" stroke="#1e3a8a" stroke-width="2"/>
      <text x="540" y="155" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1e3a8a">&lt;'{_esc(req.req_id)}'&gt;</text>
      <text x="540" y="171" text-anchor="middle" font-size="10.5" font-weight="600" fill="#0f172a">{_esc(_trunc(req.name, 34))}</text>
      <text x="540" y="187" text-anchor="middle" font-size="9.5" font-weight="600" fill="#2563eb">Category: {_esc(cat_badge)}</text>
      {doc_lines_svg}
      <line x1="418" y1="260" x2="662" y2="260" stroke="#bfdbfe" stroke-width="1"/>
      <text x="419" y="279" font-size="9.5" font-weight="600" fill="#475569">«rationale» {_esc(_trunc(rat_note, 34))}</text>
      <text x="419" y="298" font-size="9" fill="#64748b">Def: {_esc(_trunc(req.def_name or 'RequirementDef', 36))}</text>
    </g>
  </g>
</svg>"""
    )


# ---------------------------------------------------------------------------
# 3. Physical Interconnection & Conjugation IBD SVG (`SA-6` Scoped)
# ---------------------------------------------------------------------------


def _fmt_metric_str(val: Any) -> str:
    txt = str(val if val is not None else "")
    # Clean floating-point representation artifacts like "99.70000000000002 pct"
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
    """Render a Physical Interconnection Block Diagram (IBD) with `~Port` conjugation, SoI boundary ports & `>20`-part scoping (`SA-6`)."""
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
        # Include 1-hop flow neighbors of matched parts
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

    row_pitch = 104
    max_rows = max(len(ext_parts), len(left_lrus), len(sw_parts), len(right_lrus), 2)
    soi_x, soi_y, soi_w = 278, 56, 980
    soi_h = max(270, max_rows * row_pitch + 54)

    checks = report.math_checks if report is not None else []
    shown_checks = checks[:8]
    budget_rows = (len(shown_checks) + 3) // 4 if shown_checks else 0
    svg_h = soi_y + soi_h + 24 + budget_rows * 58 + (16 if budget_rows else 10)

    coords: dict[str, tuple[int, int, int, int]] = {}  # part_name -> (x, y, w, h)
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
        bh = 62
        for idx, pt in enumerate(parts_list):
            by = start_y + idx * row_pitch
            coords[pt.name] = (col_x, by, bw, bh)
            col_of[pt.name] = col_idx
            tlabel = pt.type_names[0] if pt.type_names else "Block"
            nodes_svg.append(
                f'<g class="mh-svg-node" data-element-kind="part" data-element-id="{_esc(pt.name)}" style="cursor:pointer;">'
                f'<rect x="{col_x}" y="{by}" width="{bw}" height="{bh}" rx="4" fill="{box_fill}" stroke="{stroke}" stroke-width="1.5"/>'
                f'<line x1="{col_x}" y1="{by + 21}" x2="{col_x + bw}" y2="{by + 21}" stroke="{stroke}" stroke-opacity="0.22" stroke-width="1"/>'
                f'<text x="{col_x + bw // 2}" y="{by + 15}" text-anchor="middle" font-size="9.5" font-weight="600" fill="{stroke}">{_esc(badge)}</text>'
                f'<text x="{col_x + bw // 2}" y="{by + 42}" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">{_esc(_trunc(pt.name, 16))} : {_esc(_trunc(tlabel, 14))}</text>'
                f"</g>"
            )

    _draw_part_col(ext_parts, 0, 20, 178, 102, "#fefce8", "#854d0e", "«external»")
    _draw_part_col(left_lrus, 1, 326, 190, 102, "#ffffff", "#003e63", "«block»")
    _draw_part_col(sw_parts, 2, 686, 186, 102, "#f0f7ff", "#005686", "«switch»")
    _draw_part_col(right_lrus, 3, 1042, 190, 102, "#ffffff", "#0f766e", "«block»")

    # Collect internal flows & SoI boundary-crossing flows
    flows_svg: list[str] = []
    pills_svg: list[str] = []
    placed_pills: list[tuple[float, float, float, float]] = []

    def _place_pill(cx: float, cy: float, label: str, accent: str = "#0f172a") -> None:
        pw = max(68.0, len(label) * 5.3 + 14.0)
        ph = 16.0
        # Resolve vertical collisions cleanly by nudging up/down in small steps
        best_y = cy
        for step in (0, -18, 18, -36, 36, -54, 54, -72, 72):
            cand_y = max(78.0, min(float(soi_y + soi_h - 14), cy + step))
            x0, y0, x1, y1 = cx - pw / 2.0 - 2.0, cand_y - ph / 2.0 - 2.0, cx + pw / 2.0 + 2.0, cand_y + ph / 2.0 + 2.0
            if not any(not (x1 < bx0 or x0 > bx1 or y1 < by0 or y0 > by1) for bx0, by0, bx1, by1 in placed_pills):
                best_y = cand_y
                placed_pills.append((x0, y0, x1, y1))
                break
        else:
            placed_pills.append((cx - pw / 2.0, best_y - ph / 2.0, cx + pw / 2.0, best_y + ph / 2.0))
        pills_svg.append(
            f'<rect x="{cx - pw / 2.0:.1f}" y="{best_y - ph / 2.0:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="3" '
            f'fill="#ffffff" fill-opacity="0.96" stroke="#cbd5e1" stroke-width="0.9"/>'
            f'<text x="{cx:.1f}" y="{best_y + 3.2:.1f}" text-anchor="middle" font-size="8.8" font-weight="600" fill="{accent}">{_esc(label)}</text>'
        )

    out_slot: dict[str, int] = {}
    in_slot: dict[str, int] = {}
    drawn_edges: dict[tuple[str, str], list[str]] = {}
    edge_meta: dict[tuple[str, str], tuple[bool, str]] = {}
    boundary_flows: list[tuple[str, str, str, str, bool]] = []  # (ext_part, soi_port, direction, payload, conj_ok)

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

    # Draw external <-> SoI boundary proxy ports + internal delegation bindings (`bind`)
    seen_bports: set[tuple[str, str, str]] = set()
    for b_idx, (ext_name, soi_port, direction, payload, conj_ok) in enumerate(boundary_flows):
        bkey = (ext_name, soi_port, direction)
        if bkey in seen_bports:
            continue
        seen_bports.add(bkey)
        ex, ey, ew, eh = coords[ext_name]
        py = ey + eh // 2 + ((b_idx % 3) - 1) * 14
        stroke_col = "#005686" if conj_ok else "#b91c1c"
        marker = "url(#arrowNavy)" if conj_ok else "url(#arrowRed)"

        if direction == "in":
            x_start, x_end = ex + ew, soi_x
        else:
            x_start, x_end = soi_x, ex + ew

        flows_svg.append(
            f'<line x1="{x_start}" y1="{py}" x2="{x_end}" y2="{py}" stroke="{stroke_col}" stroke-width="1.6" marker-end="{marker}"/>'
            f'<rect x="{ex + ew - 4}" y="{py - 4}" width="8" height="8" fill="#ffffff" stroke="{stroke_col}" stroke-width="1.3"/>'
            f'<rect x="{soi_x - 5}" y="{py - 5}" width="10" height="10" fill="#dbeafe" stroke="#003e63" stroke-width="1.5"/>'
        )
        _place_pill((ex + ew + soi_x) / 2.0, py - 14, _trunc(payload, 16), stroke_col)

        # Draw internal delegation connector if `bind boundaryPort = internalPart.port` exists
        deleg_part = boundary_port_to_internal.get(soi_port)
        if deleg_part and deleg_part in coords:
            ix, iy, _, ih = coords[deleg_part]
            iy_port = iy + ih // 2
            mid_bx = soi_x + 24
            flows_svg.append(
                f'<polyline points="{soi_x + 5},{py} {mid_bx},{py} {mid_bx},{iy_port} {ix},{iy_port}" '
                f'fill="none" stroke="#005686" stroke-width="1.3" stroke-dasharray="4,3" marker-end="url(#arrowNavy)"/>'
                f'<rect x="{ix - 4}" y="{iy_port - 4}" width="8" height="8" fill="#e0f2fe" stroke="#005686" stroke-width="1.2"/>'
            )

    # Group internal edges by routing corridor so each vertical trunk gets a clean dedicated X lane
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
            y1 = sy + 32 + ((s_idx % 4) - 1.5) * 10
            y2 = dy + 32 + ((d_idx % 4) - 1.5) * 10

            stroke_col = "#005686" if conj_ok else "#b91c1c"
            marker = "url(#arrowNavy)" if conj_ok else "url(#arrowRed)"
            span = abs(x2 - x1)
            margin_x = min(30.0, span * 0.2)
            frac = (e_idx + 1) / (total_in_corridor + 1)
            mid_x = (min(x1, x2) + margin_x) + frac * max(10.0, span - 2 * margin_x)
            lbl = _trunc(", ".join(payloads), 21)

            flows_svg.append(
                f'<polyline points="{x1:.1f},{y1:.1f} {mid_x:.1f},{y1:.1f} {mid_x:.1f},{y2:.1f} {x2:.1f},{y2:.1f}" '
                f'fill="none" stroke="{stroke_col}" stroke-width="1.45" marker-end="{marker}"/>'
                f'<rect x="{x1 - 4:.1f}" y="{y1 - 4:.1f}" width="8" height="8" fill="#ffffff" stroke="{stroke_col}" stroke-width="1.3"/>'
                f'<rect x="{x2 - 4:.1f}" y="{y2 - 4:.1f}" width="8" height="8" fill="#e0f2fe" stroke="{stroke_col}" stroke-width="1.3"/>'
            )
            lbl_x = (x1 + x2) / 2.0 + ((e_idx % 2) * 28 - 14)
            lbl_y = (y1 + y2) / 2.0
            _place_pill(lbl_x, lbl_y, lbl, "#0f172a" if conj_ok else "#b91c1c")

    # Quantitative Margin Strip at bottom (clean 4-column grid, up to 8 budgets)
    margin_badges: list[str] = []
    for idx, mc in enumerate(shown_checks):
        row_i, col_i = divmod(idx, 4)
        bx = 20 + col_i * 314
        by = soi_y + soi_h + 18 + row_i * 56
        ok = bool(mc.get("passed"))
        m_bg = "#f0fdf4" if ok else "#fef2f2"
        m_fg = "#15803d" if ok else "#b91c1c"
        actual_s = _fmt_metric_str(mc.get("actual"))
        limit_s = _fmt_metric_str(mc.get("limit"))
        margin_s = _fmt_metric_str(mc.get("margin"))
        c_lbl = _trunc(f"{mc.get('constraint')}: {actual_s} {mc.get('operator')} {limit_s}", 45)
        m_lbl = f"Margin: {margin_s} ({'PASS' if ok else 'FAIL'})"
        margin_badges.append(
            f'<g class="mh-svg-node" data-element-kind="budget" data-element-id="{_esc(mc.get("constraint", ""))}" style="cursor:pointer;">'
            f'<rect x="{bx}" y="{by}" width="300" height="46" rx="4" fill="{m_bg}" stroke="{m_fg}" stroke-width="1.2"/>'
            f'<text x="{bx + 10}" y="{by + 19}" font-size="9.5" font-weight="700" fill="{m_fg}">{_esc(c_lbl)}</text>'
            f'<text x="{bx + 10}" y="{by + 36}" font-size="9" fill="#334155">{_esc(m_lbl)}</text>'
            f"</g>"
        )

    scope_banner = ""
    if omitted_count > 0:
        scope_banner = (
            f'<text x="640" y="45" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" '
            f'font-size="10" font-weight="600" fill="#b45309">'
            f"Neighborhood Scoped View: showing 20 parts (+{omitted_count} additional parts scoped — apply focus filter)"
            f"</text>"
        )

    return _compact_svg(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 {svg_h}" width="100%" style="height:auto;" role="img" aria-label="Physical Interconnection Block Diagram">
  {_svg_defs()}
  <rect x="0" y="0" width="1280" height="{svg_h}" rx="5" fill="#ffffff" stroke="#c8d1dc" stroke-width="1.2"/>
  <rect x="0" y="0" width="335" height="26" rx="2" fill="#f1f5f9" stroke="#c8d1dc" stroke-width="1"/>
  <text x="10" y="17" font-family="Consolas, Segoe UI, sans-serif" font-size="11" font-weight="700" fill="#003e63">
    ibd [block] {_esc(soi_def)} [Port -&gt; ~Port]
  </text>
  <g font-family="Segoe UI, Arial, sans-serif" font-size="9.2" fill="#475569">
    <line x1="905" y1="14" x2="928" y2="14" stroke="#005686" stroke-width="1.6"/>
    <text x="934" y="17">Directed Flow (Port -&gt; ~Port)</text>
    <line x1="1085" y1="14" x2="1108" y2="14" stroke="#005686" stroke-width="1.3" stroke-dasharray="4,3"/>
    <text x="1114" y="17">Boundary Bind</text>
  </g>
  {scope_banner}

  <!-- System-of-Interest Boundary Frame -->
  <rect x="{soi_x}" y="{soi_y}" width="{soi_w}" height="{soi_h}" rx="4" fill="#f8fafc" stroke="#003e63" stroke-width="1.6" stroke-dasharray="6,4"/>
  <text x="{soi_x + 14}" y="{soi_y + 20}" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="#003e63">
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
