"""ModelHarness v2.1 — Audit, Semantic Diff, 4-Sheet Excel & SVG-Embedded HTML Reports (`MH-SYS-10`).

All tables (`RTM`, `ICD`, `N2_Matrix`, `Audit_Log`) are extracted directly from the validated
Open-MBEE `sysml-sdk` AST (`LoadedModel`) + `ValidationReport` (zero regex):
- Fixes hybrid Cameo + ModelHarness per-requirement `@TracedTo` lookup with structural AST fallback (`Trap 3`).
- Filters ICD math budget joins strictly to flow/duration/data_rate checks so mass/power/thermal constraints
  never overwrite ICD flow latency cells.
- Preserves exact 10-column RTM & 12-rule Audit_Log shapes on legacy baselines while enabling extended
  `Refined / Traced Links` columns on pack-driven models and embedding pure-Python SE Vee & IBD SVGs in HTML.
"""

from __future__ import annotations

import csv
import html
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from core.parser_adapter import LoadedModel, compute_requirement_hash
from validation.rules import ValidationReport
from validation.semantic_diff import SemanticDiffReport
from validation.svg_views import (
    render_interconnection_ibd_svg,
    render_se_vee_closure_svg,
)

LEGACY_RTM_HEADERS: list[str] = [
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

EXTENDED_RTM_HEADERS: list[str] = [
    *LEGACY_RTM_HEADERS,
    "Refined / Traced Links",
]

_FLOW_COMPATIBLE_DIMS = frozenset({"duration", "data_rate", "frequency", "scalar", ""})


# ---------------------------------------------------------------------------
# Sprint 1 Formatters (Preserved & Unchanged Interface)
# ---------------------------------------------------------------------------


def format_validation_json(report: ValidationReport) -> str:
    """Serialize a ValidationReport to deterministic indented JSON."""
    return json.dumps(report.to_dict(), indent=2, sort_keys=False)


def format_validation_markdown(report: ValidationReport) -> str:
    """Render a concise Markdown summary for CLI and documentation output."""
    status_str = "PASS" if report.passed else "FAIL"
    rule_span = f"MH-01 .. {report.rule_summaries[-1].rule_id}" if report.rule_summaries else "MH-01 .. MH-12"
    lines: list[str] = [
        f"# ModelHarness v2 Audit Report — **{status_str}**",
        "",
        f"- **Model:** `{report.model_path}`",
        f"- **Profile:** `{report.profile}`",
        f"- **Packages:** {', '.join(report.target_packages) if report.target_packages else '(none)'}",
        (
            f"- **Element Counts:** {report.semantic_element_count} semantic / "
            f"{report.cameo_bundle_element_estimate or report.semantic_element_count} bundled est. / "
            f"{report.named_element_count} named / {report.total_ast_elements} total AST "
            f"(Cameo Community cap: 500)"
        ),
        (
            f"- **Traceability Closure:** Forward V-Model `{report.forward_coverage_pct:.1f}%` | "
            f"Backward Anti-Gold-Plating `{report.backward_traceability_pct:.1f}%`"
        ),
        f"- **Errors:** {len(report.errors)} | **Warnings:** {len(report.warnings)}",
        "",
        f"## Rule Summary ({rule_span})",
        "",
        "| Rule | Check | Status | Errors | Warnings | Notes |",
        "| :--- | :--- | :---: | :---: | :---: | :--- |",
    ]
    for r in report.rule_summaries:
        lines.append(
            f"| `{r.rule_id}` | {r.name} | **{r.status}** | {r.error_count} | {r.warning_count} | {r.notes} |"
        )

    if report.math_checks:
        lines.extend(
            [
                "",
                "## Quantitative Budget Rollups (MH-10)",
                "",
                "| Constraint | Expression | Actual | Limit | Margin | Status |",
                "| :--- | :--- | :--- | :--- | :--- | :---: |",
            ]
        )
        for mc in report.math_checks:
            mstat = "PASS" if mc["passed"] else "FAIL"
            lines.append(
                f"| `{mc['constraint']}` | `{mc['expression']}` | {mc['actual']} | {mc['limit']} | {mc['margin']} | **{mstat}** |"
            )

    if report.findings:
        lines.extend(["", "## Detailed Findings", ""])
        for f in report.findings:
            lines.append(f"- **[{f.rule_id} / {f.severity}]** `{f.element}`: {f.message}")

    return "\n".join(lines)


def format_diff_json(report: SemanticDiffReport) -> str:
    """Serialize a SemanticDiffReport to deterministic indented JSON."""
    return json.dumps(report.to_dict(), indent=2, sort_keys=False)


def format_diff_markdown(report: SemanticDiffReport) -> str:
    """Render a plain-English engineering impact summary for two `.sysml` revisions."""
    lines: list[str] = [
        "# ModelHarness v2 Semantic Diff Report",
        "",
        f"- **Baseline (Old):** `{report.old_path}`",
        f"- **Revision (New):** `{report.new_path}`",
        f"- **Total Semantic Changes:** {len(report.changes)}",
        "",
    ]
    if report.load_errors:
        lines.append("## Load Errors")
        for err in report.load_errors:
            lines.append(f"- {err}")
        return "\n".join(lines)

    if not report.changes:
        lines.append(
            "No semantic changes detected across Parts, Ports, Flows, Constraints, Requirements, satisfy, verify, States/Actions, Allocations, or Refine/Trace."
        )
        return "\n".join(lines)

    lines.append("## Plain-English Impact Summary")
    lines.append("")
    for ch in report.changes:
        lines.append(f"- **[{ch.category.upper()} / {ch.change_type}]** {ch.summary}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# AST-Driven Table Builders (`RTM`, `ICD`, `N2_Matrix`, `Audit_Log`)
# ---------------------------------------------------------------------------


def _short_label(qname: str | None) -> str:
    if not qname:
        return ""
    return qname.split("::")[-1]


def _has_pack_links(loaded: LoadedModel) -> bool:
    return bool(loaded.refines or loaded.traces or any(bool(r.req_meta) for r in loaded.requirements))


def _load_source_hashes(reqs_path: Path | None) -> dict[str, dict[str, str]]:
    if reqs_path is None or not Path(reqs_path).exists():
        return {}
    p = Path(reqs_path)
    out: dict[str, dict[str, str]] = {}
    if p.suffix.lower() in {".xlsx", ".xlsm", ".reqif", ".reqifz"}:
        from pipeline.quality_gate import load_requirements_file

        for r in load_requirements_file(p):
            out[r.req_id] = {
                "text": r.text.strip(),
                "hash": compute_requirement_hash(r.text),
                "dal": r.dal.strip(),
                "parent_req_id": r.parent_req_id.strip(),
            }
        return out

    with p.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            rid = (row.get("req_id") or "").strip()
            if rid:
                out[rid] = {
                    "text": (row.get("text") or "").strip(),
                    "hash": compute_requirement_hash(row.get("text") or ""),
                    "dal": (row.get("dal") or "").strip(),
                    "parent_req_id": (row.get("parent_req_id") or "").strip(),
                }
    return out


def build_rtm_rows(
    loaded: LoadedModel,
    report: ValidationReport,
    reqs_csv_path: Path | None = None,
    *,
    include_pack_columns: bool | None = None,
) -> list[dict[str, str]]:
    """Build Sheet 1 (RTM) rows directly from the validated `sysml-sdk` AST with per-requirement `@TracedTo` lookup."""
    use_pack_cols = _has_pack_links(loaded) if include_pack_columns is None else include_pack_columns

    parent_by_child: dict[str, list[str]] = defaultdict(list)
    for drv in loaded.derivations:
        parent_req = loaded.req_by_qname.get(drv.original_qname)
        parent_by_child[drv.derived_qname].append(
            parent_req.req_id if parent_req else _short_label(drv.original_qname)
        )

    sat_by_req: dict[str, list[str]] = defaultdict(list)
    for sat in loaded.satisfies:
        sat_by_req[sat.requirement_qname].append(_short_label(sat.satisfying_qname))

    ver_by_req: dict[str, list[tuple[str, str | None, str | None]]] = defaultdict(list)
    for ver in loaded.verifies:
        ver_by_req[ver.requirement_qname].append((_short_label(ver.verifier_qname), ver.method, ver.dal))

    allocs_by_target: dict[str, list[str]] = defaultdict(list)
    allocs_by_req: dict[str, list[str]] = defaultdict(list)
    any_traced_allocs = False
    for al in loaded.allocations:
        target_leaf = al.target_qname.split(".")[-1].split("::")[-1]
        fn_leaf = al.source_qname.split(".")[-1].split("::")[-1]
        allocs_by_target[target_leaf].append(fn_leaf)
        traced_rid = str(al.metadata.get("TracedTo", {}).get("req_id", "")).strip()
        if traced_rid:
            any_traced_allocs = True
            allocs_by_req[traced_rid].append(fn_leaf)

    refines_by_req: dict[str, list[str]] = defaultdict(list)
    for rf in loaded.refines:
        if rf.target_qname in loaded.req_by_qname:
            src_lbl = _short_label(rf.source_qname) or (_short_label(rf.source_chain[-1]) if rf.source_chain else "")
            if src_lbl:
                refines_by_req[rf.target_qname].append(f"refine:{src_lbl}")
        elif rf.source_qname in loaded.req_by_qname:
            tgt_lbl = _short_label(rf.target_qname) or (_short_label(rf.target_chain[-1]) if rf.target_chain else "")
            if tgt_lbl:
                refines_by_req[rf.source_qname].append(f"refine:{tgt_lbl}")

    traces_by_req: dict[str, list[str]] = defaultdict(list)
    for tr in loaded.traces:
        tgt_req = loaded.req_by_qname.get(tr.target_qname or "")
        tgt_lbl = tgt_req.req_id if tgt_req else _short_label(tr.target_qname)
        if tr.source_qname and tgt_lbl:
            traces_by_req[tr.source_qname].append(f"trace->{tgt_lbl}")

    suspect_ids = {
        str(f.details.get("req_id"))
        for f in report.findings
        if f.rule_id == "MH-12" and f.details.get("suspect")
    }
    csv_info = _load_source_hashes(reqs_csv_path)

    any_traced_math = any(bool(mc.get("traced_req_id")) for mc in report.math_checks)
    math_by_req: dict[str, list[dict[str, Any]]] = defaultdict(list)
    untraced_math: list[dict[str, Any]] = []
    for mc in report.math_checks:
        tr = str(mc.get("traced_req_id", "")).strip()
        if tr:
            math_by_req[tr].append(mc)
        else:
            untraced_math.append(mc)

    def _fmt_mc(mc: dict[str, Any]) -> str:
        op = str(mc.get("operator") or "<=")
        return (
            f"{mc['constraint']}: {mc['actual']} {op} {mc['limit']} "
            f"({'PASS' if mc['passed'] else 'FAIL'}, margin {mc['margin']})"
        )

    rows: list[dict[str, str]] = []
    for req in sorted(loaded.requirements, key=lambda r: r.req_id):
        parents = sorted(set(parent_by_child.get(req.qualified_name, [])))
        if not parents and req.req_id in csv_info and csv_info[req.req_id]["parent_req_id"]:
            parents = [csv_info[req.req_id]["parent_req_id"]]

        sats = sorted(set(sat_by_req.get(req.qualified_name, [])))

        # Per-requirement @TracedTo lookup with hybrid Cameo fallback (`Trap 3` fix!)
        is_governed_req = req.provenance is not None and str(req.provenance.get("rule_id", "")) != "CAMEO-BASELINE"
        if req.req_id in allocs_by_req:
            allocs = sorted(set(allocs_by_req[req.req_id]))
        elif not (any_traced_allocs and is_governed_req):
            allocs = []
            for s in sats:
                allocs.extend(allocs_by_target.get(s, []))
            allocs = sorted(set(allocs))
        else:
            allocs = []

        vers = ver_by_req.get(req.qualified_name, [])
        dal = next((d for _, _, d in vers if d), "") or csv_info.get(req.req_id, {}).get("dal", "")
        ver_str = ", ".join(
            f"{vname} ({vmethod or 'Unspecified'})" for vname, vmethod, _ in sorted(vers)
        )

        # Per-requirement @TracedTo math join with hybrid fallback for untraced Cameo constraints
        if req.req_id in math_by_req:
            matched_math = [_fmt_mc(mc) for mc in math_by_req[req.req_id]]
        elif not (any_traced_math and is_governed_req):
            candidate_mcs = untraced_math if any_traced_math else report.math_checks
            matched_math = []
            doc_lower = req.doc_text.lower()
            for mc in candidate_mcs:
                expr_lower = str(mc.get("expression", "")).lower()
                lim_lower = str(mc.get("limit") or "").lower()
                if (lim_lower and lim_lower in doc_lower) or (
                    len(candidate_mcs) == 1 and any(s.lower() in expr_lower for s in sats)
                ):
                    matched_math.append(_fmt_mc(mc))
        else:
            matched_math = []
        math_str = "; ".join(matched_math) if matched_math else "N/A"

        prov = req.provenance or {}
        is_suspect = req.req_id in suspect_ids
        if not is_suspect and req.req_id in csv_info and prov.get("source_text_hash"):
            is_suspect = str(prov["source_text_hash"]).strip() != csv_info[req.req_id]["hash"]

        approver = str(prov.get("approver_id", "")).strip()
        rationale = req.rationale_text or str(prov.get("rationale", "")).strip()
        approver_cell = f"{approver}: {rationale}".strip(": ") if (approver or rationale) else "N/A"

        row_dict: dict[str, str] = {
            "Req ID": req.req_id,
            "Parent ID": ", ".join(parents) if parents else "-",
            "DAL": dal or "-",
            "Text": req.doc_text,
            "Satisfied By": ", ".join(sats) if sats else "UNSATISFIED",
            "Allocated Functions": ", ".join(allocs) if allocs else "-",
            "Verified By (IADT)": ver_str or "UNVERIFIED",
            "Math Check": math_str,
            "Suspect Flag": "SUSPECT" if is_suspect else "CLEAN",
            "Approver & Rationale": approver_cell,
        }
        if use_pack_cols:
            rt_links = sorted(
                set(refines_by_req.get(req.qualified_name, []) + traces_by_req.get(req.qualified_name, []))
            )
            row_dict["Refined / Traced Links"] = ", ".join(rt_links) if rt_links else "-"

        rows.append(row_dict)
    return rows


def build_icd_rows(loaded: LoadedModel, report: ValidationReport) -> list[dict[str, str]]:
    """Build Sheet 2 (ICD) rows from AST FlowUsages, actual PortInfo conjugation, and flow-filtered `@TracedTo`."""
    req_by_payload: dict[str, list[str]] = defaultdict(list)
    for req in loaded.requirements:
        doc_lower = req.doc_text.lower()
        for fl in loaded.flows:
            for pt in fl.payload_types:
                spaced = "".join(f" {ch}" if ch.isupper() else ch for ch in pt).strip().lower()
                if pt.lower() in doc_lower or spaced in doc_lower:
                    if req.req_id not in req_by_payload[pt]:
                        req_by_payload[pt].append(req.req_id)

    mc_by_flow_id: dict[str, dict[str, Any]] = {}
    mc_by_req_id: dict[str, dict[str, Any]] = {}
    for mc in report.math_checks:
        fid = str(mc.get("traced_flow_id", "")).strip()
        rid = str(mc.get("traced_req_id", "")).strip()
        dim = str(mc.get("dimension", "")).strip()
        if fid:
            mc_by_flow_id[fid] = mc
        # Strictly guard `mc_by_req_id` to flow-compatible metrics so mass/power/temp never overwrite ICD flow timing!
        if rid and rid not in mc_by_req_id and dim in _FLOW_COMPATIBLE_DIMS:
            mc_by_req_id[rid] = mc

    any_traced_flow_mcs = bool(mc_by_flow_id or mc_by_req_id)

    rows: list[dict[str, str]] = []
    for fl in sorted(loaded.flows, key=lambda f: f.name or f.qualified_name):
        src_part = _short_label(fl.source_part_qname)
        dst_part = _short_label(fl.target_part_qname)
        src_port_name = _short_label(fl.source_port_qname)
        dst_port_name = _short_label(fl.target_port_qname)
        payload = ", ".join(fl.payload_types) if fl.payload_types else "-"

        src_pinfo = loaded.port_by_qname.get(fl.source_port_qname or "")
        dst_pinfo = loaded.port_by_qname.get(fl.target_port_qname or "")
        src_eff = next(
            (i.effective_direction for i in (src_pinfo.items if src_pinfo else ()) if i.name == fl.source_item_name),
            None,
        )
        if src_eff is None and src_pinfo and src_pinfo.items:
            src_eff = src_pinfo.items[0].effective_direction
        dst_eff = next(
            (i.effective_direction for i in (dst_pinfo.items if dst_pinfo else ()) if i.name == fl.target_item_name),
            None,
        )
        if dst_eff is None and dst_pinfo and dst_pinfo.items:
            dst_eff = dst_pinfo.items[0].effective_direction

        src_dir_str = src_eff or "?"
        dst_dir_str = dst_eff or "?"
        dir_cell = f"{src_dir_str} -> {dst_dir_str}"
        if src_eff != "out" or dst_eff != "in":
            dir_cell += " [MISMATCH]"

        src_port_cell = (
            f"{src_port_name} : {src_pinfo.port_def_name}"
            if (src_port_name and src_pinfo and src_pinfo.port_def_name)
            else (src_port_name or "-")
        )
        dst_port_cell = (
            f"{dst_port_name} : {dst_pinfo.port_def_name}"
            if (dst_port_name and dst_pinfo and dst_pinfo.port_def_name)
            else (dst_port_name or "-")
        )

        fa = fl.metadata.get("FlowAssurance", {})
        dal = str(fa.get("dal", "")).strip()
        if fa:
            sw_a = str(fa.get("switchA", ""))
            sw_b = str(fa.get("switchB", ""))
            ch_parts: list[str] = []
            if fa.get("ChannelA"):
                ch_parts.append(f"ChA:{sw_a}" if sw_a else "ChA")
            if fa.get("ChannelB"):
                ch_parts.append(f"ChB:{sw_b}" if sw_b else "ChB")
            channel_info = f"{dal} ({' / '.join(ch_parts)})" if ch_parts else dal
        else:
            channel_info = "Direct / Boundary"

        traced = fl.metadata.get("TracedTo", {})
        traced_req_id = str(traced.get("req_id", "")).strip()
        traced_flow_id = str(traced.get("flow_id", "")).strip()

        matched_mc: dict[str, Any] | None = None
        if traced_flow_id and traced_flow_id in mc_by_flow_id:
            matched_mc = mc_by_flow_id[traced_flow_id]
        elif traced_req_id and traced_req_id in mc_by_req_id:
            matched_mc = mc_by_req_id[traced_req_id]
        elif not traced_req_id and not any_traced_flow_mcs:
            if dal not in ("DAL-D", "DAL-E", "QM"):
                for mc in report.math_checks:
                    if str(mc.get("dimension", "")) not in _FLOW_COMPATIBLE_DIMS:
                        continue
                    expr = str(mc.get("expression", "")).lower()
                    cname = str(mc.get("constraint", "")).lower()
                    payload_match = any(
                        pt.lower().replace("frame", "").replace("sample", "") in cname for pt in fl.payload_types
                    )
                    src_in = bool(src_part) and src_part.lower() in expr
                    dst_in = bool(dst_part) and dst_part.lower() in expr
                    if (src_in and dst_in) or (payload_match and (src_in or dst_in)):
                        matched_mc = mc
                        break

        limit_str = str(matched_mc.get("limit") or "-") if matched_mc else "-"
        actual_str = str(matched_mc.get("actual") or "-") if matched_mc else "-"
        margin_str = str(matched_mc.get("margin") or "-") if matched_mc else "-"

        src_reqs: list[str] = []
        if traced_req_id:
            src_reqs.append(traced_req_id)
        if matched_mc and matched_mc.get("traced_req_id") and matched_mc["traced_req_id"] not in src_reqs:
            src_reqs.append(str(matched_mc["traced_req_id"]))
        if not src_reqs:
            for pt in fl.payload_types:
                src_reqs.extend(req_by_payload.get(pt, []))
        src_req_str = ", ".join(sorted(set(src_reqs))) if src_reqs else "-"

        rows.append(
            {
                "Flow ID": fl.name or _short_label(fl.qualified_name),
                "Source Part": src_part or "-",
                "Source Port": src_port_cell,
                "Dir": dir_cell,
                "Payload": payload,
                "Target Port": dst_port_cell,
                "Target Part": dst_part or "-",
                "Channel/Switch": channel_info,
                "Limit": limit_str,
                "Actual Rollup": actual_str,
                "Margin": margin_str,
                "Source Req": src_req_str,
            }
        )
    return rows


def build_n2_matrix(loaded: LoadedModel) -> tuple[list[str], dict[tuple[str, str], str]]:
    """Build Sheet 3 (N² Matrix): sorted component list and `(src, dst) -> payload` grid."""
    components_set: set[str] = set()
    cell_payloads: dict[tuple[str, str], list[str]] = defaultdict(list)

    for fl in loaded.flows:
        src = _short_label(fl.source_part_qname)
        dst = _short_label(fl.target_part_qname)
        if src:
            components_set.add(src)
        if dst:
            components_set.add(dst)
        if src and dst:
            for pt in fl.payload_types:
                if pt not in cell_payloads[(src, dst)]:
                    cell_payloads[(src, dst)].append(pt)

    components = sorted(components_set)
    grid = {k: ", ".join(sorted(v)) for k, v in cell_payloads.items()}
    return components, grid


def build_audit_rows(report: ValidationReport) -> list[dict[str, Any]]:
    """Build Sheet 4 (Audit_Log) rows covering evaluated rules (`MH-01`..`MH-12` or `MH-01`..`MH-14`)."""
    return [
        {
            "Rule ID": r.rule_id,
            "Check": r.name,
            "Status": r.status,
            "Errors": r.error_count,
            "Warnings": r.warning_count,
            "Notes": r.notes,
        }
        for r in report.rule_summaries
    ]


# ---------------------------------------------------------------------------
# 4-Sheet Excel Workbook Generator (`ModelHarness_Report.xlsx`)
# ---------------------------------------------------------------------------


def generate_excel_report(
    loaded: LoadedModel,
    report: ValidationReport,
    output_path: str | Path,
    *,
    reqs_csv_path: Path | None = None,
    include_pack_columns: bool | None = None,
) -> Path:
    """Generate the 4-sheet `ModelHarness_Report.xlsx` (`RTM`, `ICD`, `N2_Matrix`, `Audit_Log`) from AST."""
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    use_pack_cols = _has_pack_links(loaded) if include_pack_columns is None else include_pack_columns

    wb = Workbook()
    header_fill = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    pass_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    fail_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    warn_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    diag_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    def _style_table(
        ws: Any,
        headers: list[str],
        rows: list[dict[str, Any]],
        status_cols: set[str] | None = None,
    ) -> None:
        ws.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            cell.border = thin_border
        ws.freeze_panes = "A2"

        for r_idx, row in enumerate(rows, start=2):
            for c_idx, h in enumerate(headers, start=1):
                val = row.get(h, "")
                cell = ws.cell(row=r_idx, column=c_idx, value=val)
                cell.border = thin_border
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                if status_cols and h in status_cols:
                    sval = str(val).upper()
                    if any(tok in sval for tok in ("FAIL", "SUSPECT", "UNSATISFIED", "UNVERIFIED")):
                        cell.fill = fail_fill
                    elif any(tok in sval for tok in ("WARN", "SKIPPED")):
                        cell.fill = warn_fill
                    elif any(tok in sval for tok in ("PASS", "CLEAN")):
                        cell.fill = pass_fill

        for c_idx, h in enumerate(headers, start=1):
            col_letter = get_column_letter(c_idx)
            max_len = max([len(str(h))] + [min(len(str(r.get(h, ""))), 55) for r in rows])
            ws.column_dimensions[col_letter].width = max(12, min(max_len + 4, 58))

    # Sheet 1: RTM
    ws_rtm = wb.active
    ws_rtm.title = "RTM"
    rtm_headers = EXTENDED_RTM_HEADERS if use_pack_cols else LEGACY_RTM_HEADERS
    rtm_rows = build_rtm_rows(
        loaded,
        report,
        reqs_csv_path=reqs_csv_path,
        include_pack_columns=use_pack_cols,
    )
    _style_table(
        ws_rtm,
        rtm_headers,
        rtm_rows,
        status_cols={"Satisfied By", "Verified By (IADT)", "Math Check", "Suspect Flag"},
    )

    # Sheet 2: ICD
    ws_icd = wb.create_sheet(title="ICD")
    icd_headers = [
        "Flow ID",
        "Source Part",
        "Source Port",
        "Dir",
        "Payload",
        "Target Port",
        "Target Part",
        "Channel/Switch",
        "Limit",
        "Actual Rollup",
        "Margin",
        "Source Req",
    ]
    icd_rows = build_icd_rows(loaded, report)
    _style_table(ws_icd, icd_headers, icd_rows)

    # Sheet 3: N2_Matrix
    ws_n2 = wb.create_sheet(title="N2_Matrix")
    components, grid = build_n2_matrix(loaded)
    n2_headers = ["Source \\ Target", *components]
    ws_n2.append(n2_headers)
    for col_idx in range(1, len(n2_headers) + 1):
        cell = ws_n2.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws_n2.freeze_panes = "B2"

    for r_i, src in enumerate(components, start=2):
        row_hdr = ws_n2.cell(row=r_i, column=1, value=src)
        row_hdr.font = Font(bold=True)
        row_hdr.fill = diag_fill
        row_hdr.border = thin_border
        for c_i, dst in enumerate(components, start=2):
            if src == dst:
                cell = ws_n2.cell(row=r_i, column=c_i, value=src)
                cell.fill = diag_fill
                cell.font = Font(bold=True)
            else:
                cell = ws_n2.cell(row=r_i, column=c_i, value=grid.get((src, dst), ""))
                if cell.value:
                    cell.fill = pass_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = thin_border

    for col_idx in range(1, len(n2_headers) + 1):
        ws_n2.column_dimensions[get_column_letter(col_idx)].width = 20

    # Sheet 4: Audit_Log
    ws_audit = wb.create_sheet(title="Audit_Log")
    audit_headers = ["Rule ID", "Check", "Status", "Errors", "Warnings", "Notes"]
    audit_rows = build_audit_rows(report)
    _style_table(ws_audit, audit_headers, audit_rows, status_cols={"Status"})

    wb.save(out_path)
    return out_path


# ---------------------------------------------------------------------------
# Single-File Standalone SVG-Embedded HTML Engineering Report
# ---------------------------------------------------------------------------


def generate_html_report(
    loaded: LoadedModel,
    report: ValidationReport,
    output_path: str | Path,
    *,
    reqs_csv_path: Path | None = None,
    include_pack_columns: bool | None = None,
) -> Path:
    """Generate a self-contained single-file HTML report embedding pure-Python SE Vee & IBD SVGs + 4 MBSE tables."""
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    use_pack_cols = _has_pack_links(loaded) if include_pack_columns is None else include_pack_columns

    rtm_headers = EXTENDED_RTM_HEADERS if use_pack_cols else LEGACY_RTM_HEADERS
    rtm_rows = build_rtm_rows(
        loaded,
        report,
        reqs_csv_path=reqs_csv_path,
        include_pack_columns=use_pack_cols,
    )
    icd_rows = build_icd_rows(loaded, report)
    components, grid = build_n2_matrix(loaded)
    audit_rows = build_audit_rows(report)

    vee_svg = render_se_vee_closure_svg(loaded, report)
    ibd_svg = render_interconnection_ibd_svg(loaded, report)

    def _html_table(headers: list[str], rows: list[dict[str, Any]]) -> str:
        ths = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
        trs: list[str] = []
        for r in rows:
            tds: list[str] = []
            for h in headers:
                v = str(r.get(h, ""))
                u = v.upper()
                cls = ""
                if u in ("PASS", "CLEAN") or "PASS," in u:
                    cls = ' class="ok"'
                elif u in ("FAIL", "SUSPECT", "UNSATISFIED", "UNVERIFIED") or "FAIL," in u:
                    cls = ' class="err"'
                elif u in ("WARN", "SKIPPED"):
                    cls = ' class="warn"'
                tds.append(f"<td{cls}>{html.escape(v)}</td>")
            trs.append("<tr>" + "".join(tds) + "</tr>")
        return f"<table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>"

    n2_head = "<th>Source \\ Target</th>" + "".join(f"<th>{html.escape(c)}</th>" for c in components)
    n2_body: list[str] = []
    for src in components:
        cells = [f"<td><strong>{html.escape(src)}</strong></td>"]
        for dst in components:
            if src == dst:
                cells.append(f'<td class="diag"><strong>{html.escape(src)}</strong></td>')
            else:
                val = grid.get((src, dst), "")
                cls = ' class="ok"' if val else ""
                cells.append(f"<td{cls}>{html.escape(val)}</td>")
        n2_body.append("<tr>" + "".join(cells) + "</tr>")
    n2_table = f"<table><thead><tr>{n2_head}</tr></thead><tbody>{''.join(n2_body)}</tbody></table>"

    badge_cls = "ok" if report.passed else "err"
    badge_txt = "PASS" if report.passed else "FAIL"
    rule_span = f"MH-01 .. {report.rule_summaries[-1].rule_id}" if report.rule_summaries else "MH-01 .. MH-12"

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>ModelHarness v2.1 SE Vee Verification Report — {html.escape(', '.join(report.target_packages))}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 24px; color: #1b2430; background: #f8fafc; }}
  h1, h2 {{ color: #1f3864; }}
  .summary {{ display: flex; gap: 16px; flex-wrap: wrap; margin: 16px 0 24px 0; }}
  .card {{ background: #fff; border: 1px solid #d9e1f2; border-radius: 8px; padding: 12px 18px; min-width: 160px; }}
  .card .label {{ font-size: 12px; color: #5b6b7f; text-transform: uppercase; }}
  .card .val {{ font-size: 20px; font-weight: 700; margin-top: 4px; }}
  .svg-panel {{ background: #fff; border: 1px solid #d9e1f2; border-radius: 10px; padding: 14px; margin: 12px 0 26px 0; }}
  table {{ border-collapse: collapse; width: 100%; background: #fff; margin: 12px 0 28px 0; font-size: 13px; }}
  th, td {{ border: 1px solid #d9e1f2; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #1f3864; color: #fff; }}
  .ok {{ background: #e2efda; color: #1e4620; font-weight: 600; }}
  .err {{ background: #fce4d6; color: #9c2b23; font-weight: 600; }}
  .warn {{ background: #fff2cc; color: #7f6000; font-weight: 600; }}
  .diag {{ background: #d9e1f2; text-align: center; }}
</style>
</head>
<body>
  <h1>ModelHarness v2.1 — Systems Engineering Vee Verification Report</h1>
  <p><strong>Model:</strong> <code>{html.escape(report.model_path)}</code> | <strong>Profile:</strong> <code>{html.escape(report.profile)}</code> | <strong>Packages:</strong> {html.escape(', '.join(report.target_packages))}</p>
  <div class="summary">
    <div class="card"><div class="label">SVR Audit Verdict</div><div class="val {badge_cls}">{badge_txt}</div></div>
    <div class="card"><div class="label">Cameo Budget</div><div class="val">{report.semantic_element_count} / 500</div></div>
    <div class="card"><div class="label">Forward V-Model</div><div class="val">{report.forward_coverage_pct:.0f}%</div></div>
    <div class="card"><div class="label">Backward Trace</div><div class="val">{report.backward_traceability_pct:.0f}%</div></div>
    <div class="card"><div class="label">Requirements</div><div class="val">{len(rtm_rows)}</div></div>
    <div class="card"><div class="label">Directed Flows</div><div class="val">{len(icd_rows)}</div></div>
    <div class="card"><div class="label">Errors / Warnings</div><div class="val">{len(report.errors)} / {len(report.warnings)}</div></div>
  </div>

  <h2>1. Systems Engineering Vee Lifecycle Closure View</h2>
  <div class="svg-panel">{vee_svg}</div>

  <h2>2. Physical Interconnection &amp; Conjugation IBD View</h2>
  <div class="svg-panel">{ibd_svg}</div>

  <h2>3. Requirements Traceability Matrix (RTM)</h2>
  {_html_table(rtm_headers, rtm_rows)}

  <h2>4. Interface Control Document (ICD)</h2>
  {_html_table(["Flow ID", "Source Part", "Source Port", "Dir", "Payload", "Target Port", "Target Part", "Channel/Switch", "Limit", "Actual Rollup", "Margin", "Source Req"], icd_rows)}

  <h2>5. N&sup2; Interface Matrix</h2>
  {n2_table}

  <h2>6. Layer 4 Formal Verification Log ({html.escape(rule_span)})</h2>
  {_html_table(["Rule ID", "Check", "Status", "Errors", "Warnings", "Notes"], audit_rows)}
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")
    return out_path
