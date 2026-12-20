"""ModelHarness v2.1 — Studio Operations Facade (`service/studio_ops.py`).

Powers the interactive 3-pane ModelHarness Studio Web App and Cameo CE sidecar:
- Full AST model snapshot builder (`tree`, `elements` with SysML snippets, TPM budgets, SVGs, RTM/ICD/N2).
- Reference Project & Fault Sample loader (`pilot1`, `pilot2`, `pilot3`, `demo_mixed`, `broken_*`).
- Interactive What-If ECR Simulator (requirement text diff + Suspect Links + live budget margin + switch SPOF drill).
- Layer 1 AI Extraction + Gate 1 Table-to-Seal-and-Compile bridge + binary report export (`xlsx`/`html`/`sysml`/`zip`).
- Cameo CE Folder-Watch scanner (`mh watch` and Studio live folder polling).
"""

from __future__ import annotations

import csv
import difflib
import io
import json
import re
import tempfile
import textwrap
from pathlib import Path
from typing import Any, Sequence

from core.assembler import assemble_signed_baseline
from core.baseline_merger import merge_baseline_with_delta
from core.emitter import (
    build_shared_libraries_zip,
    emit_and_hash,
    write_canonical_utf8_lf,
)
from core.pack_loader import GovernancePack, PackRegistry, ProjectionMode
from core.parser_adapter import UNIT_TABLE, LoadedModel, Quantity, load_sysml_model
from core.schemas import IntentBundle, RequirementRow, SignedBaseline
from pipeline.adt.engine import ADTEngine
from pipeline.extraction_cache import ExtractionCache
from pipeline.extractor import extract_batch
from pipeline.human_gate import AllocationTablesView, Gate1Session
from pipeline.llm_adapter import DualProviderLLMAdapter, LLMConfig
from pipeline.quality_gate import (
    detect_column_mapping,
    load_requirements_csv_text,
    load_requirements_file,
    screen_batch,
)
from pipeline.retriever import ThreeStoreRetriever
from validation.blast_radius import compute_blast_radius
from validation.reports import (
    build_audit_rows,
    build_icd_rows,
    build_n2_matrix,
    build_rtm_rows,
    generate_excel_report,
    generate_html_report,
)
from validation.rules import ValidationProfile, ValidationReport, validate_loaded_model
from validation.svg_views import (
    render_interconnection_ibd_svg,
    render_requirement_linkage_svg,
    render_se_vee_closure_svg,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
INPUTS_DIR = REPO_ROOT / "tests" / "inputs"
GOLDEN_DIR = REPO_ROOT / "tests" / "golden"
BROKEN_DIR = REPO_ROOT / "tests" / "broken_models"
PILOT3_BUNDLED = REPO_ROOT / "outputs" / "pilot3_ccs" / "Pilot3_ModularAvionics_CCS_bundled.sysml"

REFERENCE_PROJECTS: dict[str, dict[str, Any]] = {
    "pilot3": {
        "id": "pilot3",
        "title": "Common Core Avionics (8 LRUs)",
        "subtitle": "9 tiered specs (L1->L2->L3), 4 categories, 8 LRU archetypes, 9 TPM budgets",
        "pack_id": "structured_slot_profile",
        "signed_path": INPUTS_DIR / "pilot3_ccs_signed.json",
        "csv_path": INPUTS_DIR / "pilot3_ccs_reqs.csv",
        "sysml_path": PILOT3_BUNDLED,
    },
    "pilot2": {
        "id": "pilot2",
        "title": "ARINC 664 IMA Platform",
        "subtitle": "7 IMA specs, dual-channel ACS_A/ACS_B DAL-A redundancy + DAL-D exemption",
        "pack_id": "ears_incose_default",
        "signed_path": INPUTS_DIR / "pilot2_signed.json",
        "csv_path": INPUTS_DIR / "pilot2_reqs.csv",
        "sysml_path": GOLDEN_DIR / "pilot2_arinc664.sysml",
    },
    "pilot1": {
        "id": "pilot1",
        "title": "Flight Alert (FMC -> CAS)",
        "subtitle": "2 derived specs, SensorFailure state, ~AlertPort conjugation, 150 <= 200 ms",
        "pack_id": "ears_incose_default",
        "signed_path": INPUTS_DIR / "pilot1_signed.json",
        "csv_path": INPUTS_DIR / "pilot1_reqs.csv",
        "sysml_path": GOLDEN_DIR / "pilot1_fmc_cas.sysml",
    },
    "demo_mixed": {
        "id": "demo_mixed",
        "title": "Incoming Draft Specs (Quarantine Demo)",
        "subtitle": "7 incoming specs: 5 PASS, 2 blocked at SRR Gate (vague/incomplete)",
        "pack_id": "ears_incose_default",
        "signed_path": None,
        "csv_path": INPUTS_DIR / "demo_mixed_reqs.csv",
        "sysml_path": None,
    },
}


def _short(qname: str | None) -> str:
    if not qname:
        return ""
    return qname.split(".")[-1].split("::")[-1]


def _extract_sysml_snippet(sysml_text: str, token: str, max_lines: int = 24) -> str:
    """Locate the SysML v2 block declaring `token` so the Element Inspector shows live source."""
    if not sysml_text or not token:
        return ""
    lines = sysml_text.splitlines()
    patterns = [
        re.compile(rf"<'?{re.escape(token)}'?>"),
        re.compile(rf"\b(?:part|port|item|state|action|requirement|verification|assert\s+constraint|flow|allocate)\b[^\n;{{]*\b{re.escape(token)}\b"),
    ]
    start_idx = -1
    for pat in patterns:
        for i, ln in enumerate(lines):
            if pat.search(ln):
                start_idx = i
                break
        if start_idx >= 0:
            break
    if start_idx < 0:
        return ""
    # Capture balanced braces if block-opened, else single statement
    out: list[str] = []
    depth = 0
    opened = False
    for ln in lines[start_idx : start_idx + max_lines]:
        out.append(ln)
        depth += ln.count("{") - ln.count("}")
        if "{" in ln:
            opened = True
        if opened and depth <= 0:
            break
        if not opened and ";" in ln:
            break
    return textwrap.dedent("\n".join(out)).strip("\n")


def _format_attr_val(val: Any) -> str:
    if isinstance(val, Quantity):
        return val.format_str()
    return str(val)


def _parse_qty_str(txt: str) -> Quantity | None:
    m = re.match(r"^\s*([-+]?\d+(?:\.\d+)?)\s*([A-Za-z%°/_]+)?\s*$", txt.strip())
    if not m:
        return None
    val = float(m.group(1))
    unit = (m.group(2) or "").strip()
    spec = UNIT_TABLE.get(unit)
    if spec is not None:
        return Quantity(val, spec.canonical_symbol, spec.dimension)
    return Quantity(val, unit, "scalar")


def _parse_numeric_pair(actual_s: str, limit_s: str) -> tuple[float | None, float | None, str]:
    q_a = _parse_qty_str(actual_s)
    q_l = _parse_qty_str(limit_s)
    if q_a is not None and q_l is not None:
        try:
            a_in_l = q_a.to_unit(q_l.unit).value if q_a.dimension == q_l.dimension and q_l.unit in UNIT_TABLE else q_a.value
            return round(a_in_l, 4), round(q_l.value, 4), q_l.unit
        except Exception:
            return round(q_a.value, 4), round(q_l.value, 4), q_l.unit
    return None, None, ""


def list_presets_catalog(packs_root: Path | None = None) -> dict[str, Any]:
    """Return all built-in Reference Projects, Fault Samples, Governance Packs, and AI config."""
    packs = PackRegistry.discover(packs_root=packs_root) if packs_root else PackRegistry.discover()
    llm_cfg = LLMConfig.from_env()
    projects = [
        {
            "id": meta["id"],
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "pack_id": meta["pack_id"],
            "has_compiled_baseline": meta["signed_path"] is not None,
        }
        for meta in REFERENCE_PROJECTS.values()
    ]
    fault_samples = [
        {
            "key": f"fault:{bf.name}",
            "name": bf.name,
            "rule_hint": bf.stem.replace("broken_", "").upper(),
        }
        for bf in sorted(BROKEN_DIR.glob("*.sysml"))
    ]
    return {
        "ok": True,
        "projects": projects,
        "fault_samples": fault_samples,
        "packs": [
            {
                "pack_id": p.pack_id,
                "name": p.name,
                "version": p.version,
                "description": p.description,
                "default_projection": p.ontology.projection_mode,
                "assurance_levels": list(p.assurance_levels),
                "verification_methods": list(p.verification_methods),
                "categories": [c.category_id for c in p.categories],
                "hierarchy_levels": list(p.hierarchy.levels),
            }
            for p in packs
        ],
        "llm": {
            "provider": llm_cfg.provider,
            "model": llm_cfg.model,
            "base_url": llm_cfg.base_url,
            "embedding_model": llm_cfg.embedding_model,
        },
    }


def build_model_snapshot(
    loaded: LoadedModel,
    report: ValidationReport,
    sysml_text: str,
    *,
    reqs_csv_path: Path | None = None,
    focus_req_id: str | None = None,
    ibd_filter: str | None = None,
) -> dict[str, Any]:
    """Build a complete, click-to-inspect JSON snapshot of a loaded & validated SysML v2 model."""
    pkg_name = report.target_packages[0] if report.target_packages else loaded.source_path.stem
    rtm_rows = build_rtm_rows(loaded, report, reqs_csv_path=reqs_csv_path)
    icd_rows = build_icd_rows(loaded, report)
    n2_comps, n2_grid = build_n2_matrix(loaded)
    audit_rows = build_audit_rows(report)

    # Index findings by short/full element name for fast inspector cross-linking
    findings_by_el: dict[str, list[dict[str, Any]]] = {}
    suspect_ids: set[str] = set()
    for f in report.findings:
        fd = {
            "rule_id": f.rule_id,
            "severity": "SUSPECT LINK" if f.details.get("suspect") else f.severity,
            "element": f.element,
            "message": f.message,
            "details": f.details,
        }
        for k in {f.element, _short(f.element), str(f.details.get("req_id") or "")}:
            if k:
                findings_by_el.setdefault(k, []).append(fd)
        if f.rule_id == "MH-12" and f.details.get("suspect") and f.details.get("req_id"):
            suspect_ids.add(str(f.details["req_id"]))

    # Parent map from derivations + declared_parent_id
    parent_by_req_id: dict[str, str | None] = {r.req_id: r.declared_parent_id for r in loaded.requirements}
    children_by_req_id: dict[str, list[str]] = {r.req_id: [] for r in loaded.requirements}
    for d in loaded.derivations:
        child = loaded.req_by_qname.get(d.derived_qname)
        parent = loaded.req_by_qname.get(d.original_qname)
        if child and parent:
            parent_by_req_id[child.req_id] = parent.req_id
            if child.req_id not in children_by_req_id[parent.req_id]:
                children_by_req_id[parent.req_id].append(child.req_id)

    sat_by_rqn: dict[str, list[str]] = {}
    reqs_by_part: dict[str, list[str]] = {}
    for s in loaded.satisfies:
        sp = _short(s.satisfying_qname)
        sat_by_rqn.setdefault(s.requirement_qname, []).append(sp)
        req_obj = loaded.req_by_qname.get(s.requirement_qname)
        if req_obj and sp:
            reqs_by_part.setdefault(sp, []).append(req_obj.req_id)

    ver_by_rqn: dict[str, list[dict[str, str]]] = {}
    for v in loaded.verifies:
        ver_by_rqn.setdefault(v.requirement_qname, []).append(
            {"name": _short(v.verifier_qname), "method": v.method or "IADT", "dal": v.dal or ""}
        )

    allocs_by_part: dict[str, list[str]] = {}
    alloc_target_by_src: dict[str, list[str]] = {}
    for a in loaded.allocations:
        src = _short(a.source_qname)
        dst = _short(a.target_qname)
        if dst:
            allocs_by_part.setdefault(dst, []).append(src)
        if src:
            alloc_target_by_src.setdefault(src, []).append(dst)

    # Structured TPM budgets for visual dashboard progress bars
    tpm_budgets: list[dict[str, Any]] = []
    elements: dict[str, dict[str, Any]] = {}

    for mc in report.math_checks:
        cname = str(mc.get("constraint") or "")
        actual_s = str(mc.get("actual") or "")
        limit_s = str(mc.get("limit") or "")
        op = str(mc.get("operator") or "<=")
        margin_s = str(mc.get("margin") or "")
        passed_b = bool(mc.get("passed"))
        a_num, l_num, unit = _parse_numeric_pair(actual_s, limit_s)
        utilization_pct: float | None = None
        if a_num is not None and l_num is not None and l_num > 0:
            if op in ("<=", "<"):
                utilization_pct = round(min(130.0, (a_num / l_num) * 100.0), 1)
            elif op in (">=", ">"):
                utilization_pct = round(min(130.0, (a_num / l_num) * 100.0), 1)
        tone = "fail" if not passed_b else (
            "warn" if (utilization_pct is not None and op in ("<=", "<") and utilization_pct >= 90.0) else "ok"
        )
        # Match bound constraint metadata for req traceability
        bc_obj = next((b for b in loaded.bound_constraints if b.name == cname), None)
        traced_req = str(bc_obj.metadata.get("TracedTo", {}).get("req_id", "")) if bc_obj else ""
        budget_item = {
            "id": cname,
            "constraint": cname,
            "expression": str(mc.get("expression") or ""),
            "operator": op,
            "actual": actual_s,
            "limit": limit_s,
            "margin": margin_s,
            "unit": unit,
            "actual_num": a_num,
            "limit_num": l_num,
            "utilization_pct": utilization_pct,
            "passed": passed_b,
            "tone": tone,
            "traced_req_id": traced_req,
        }
        tpm_budgets.append(budget_item)
        elements[cname] = {
            "id": cname,
            "kind": "budget",
            "title": cname,
            "stereotype": "«assert constraint»",
            "subtitle": f"{actual_s} {op} {limit_s} (Margin: {margin_s})",
            "status": "PASS" if passed_b else "FAIL",
            "attributes": {
                "Expression": budget_item["expression"],
                "Actual": actual_s,
                "Limit": f"{op} {limit_s}",
                "Margin": margin_s,
                "Traced Requirement": traced_req or "—",
            },
            "links": {"requirements": [traced_req] if traced_req else []},
            "findings": findings_by_el.get(cname, []),
            "sysml_snippet": _extract_sysml_snippet(sysml_text, cname),
        }

    # Tree: Requirements
    tree_reqs: list[dict[str, Any]] = []
    for r in sorted(loaded.requirements, key=lambda x: x.req_id):
        vers = ver_by_rqn.get(r.qualified_name, [])
        sats = sorted(set(sat_by_rqn.get(r.qualified_name, [])))
        dal_val = (vers[0]["dal"] if vers and vers[0]["dal"] else "") or str(r.req_meta.get("dal") or "")
        req_findings = findings_by_el.get(r.req_id, []) + findings_by_el.get(r.name, [])
        item = {
            "id": r.req_id,
            "name": r.name,
            "parent_id": parent_by_req_id.get(r.req_id),
            "children": sorted(children_by_req_id.get(r.req_id, [])),
            "doc_text": r.doc_text,
            "category": str(r.req_meta.get("category") or ""),
            "spec_level": str(r.req_meta.get("spec_level") or ""),
            "dal": dal_val,
            "satisfied_by": sats,
            "verified_by": vers,
            "is_suspect": r.req_id in suspect_ids,
            "has_error": any(f["severity"] in ("ERROR", "SUSPECT LINK") for f in req_findings),
        }
        tree_reqs.append(item)
        elements[r.req_id] = {
            "id": r.req_id,
            "kind": "req",
            "title": f"{r.req_id} — {r.name}",
            "stereotype": "«requirement»",
            "subtitle": r.doc_text,
            "status": "SUSPECT" if item["is_suspect"] else ("FAIL" if item["has_error"] else "PASS"),
            "attributes": {
                "Requirement ID": r.req_id,
                "Parent": item["parent_id"] or "(Top-Level)",
                "Category": item["category"] or "governed_requirement",
                "Spec Tier": item["spec_level"] or "—",
                "DAL": dal_val or "—",
                "Rationale": r.rationale_text or str((r.provenance or {}).get("rationale") or "—"),
                "Approver": str((r.provenance or {}).get("approver_id") or "—"),
            },
            "links": {
                "satisfied_by": sats,
                "verified_by": [f"{v['name']} ({v['method']})" for v in vers],
                "children": item["children"],
                "budgets": [b["constraint"] for b in tpm_budgets if b["traced_req_id"] == r.req_id],
            },
            "findings": req_findings,
            "sysml_snippet": _extract_sysml_snippet(sysml_text, r.req_id) or _extract_sysml_snippet(sysml_text, r.name),
        }

    # Tree: Physical Parts
    containers = {loaded.context_container_name, loaded.logical_container_name}
    tree_parts: list[dict[str, Any]] = []
    ports_by_owner_type: dict[str, list[dict[str, Any]]] = {}
    for po in loaded.ports:
        owner_short = _short(po.owner_qname)
        ports_by_owner_type.setdefault(owner_short, []).append(
            {
                "name": po.name,
                "port_def": po.base_port_def_name or po.port_def_name or "",
                "conjugated": po.is_conjugated,
                "direction": "in (~)" if po.is_conjugated else "out",
            }
        )

    flows_by_part: dict[str, list[dict[str, str]]] = {}
    for fl in loaded.flows:
        sp = _short(fl.source_part_qname)
        dp = _short(fl.target_part_qname)
        payload = fl.payload_types[0] if fl.payload_types else "item"
        fl_info = {
            "name": fl.name or "flow",
            "from": f"{sp}.{_short(fl.source_port_qname)}",
            "to": f"{dp}.~{_short(fl.target_port_qname)}",
            "payload": payload,
            "dal": str(fl.metadata.get("FlowAssurance", {}).get("dal") or ""),
        }
        if sp:
            flows_by_part.setdefault(sp, []).append(fl_info)
        if dp and dp != sp:
            flows_by_part.setdefault(dp, []).append(fl_info)

    for pt in sorted(
        [p for p in loaded.parts if not p.is_definition and p.name and p.name not in containers],
        key=lambda p: (0 if p.is_soi else (1 if p.is_external else (2 if p.is_switch else 3)), p.name),
    ):
        stereo = "«soi»" if pt.is_soi else ("«external»" if pt.is_external else ("«switch»" if pt.is_switch else "«block»"))
        type_name = pt.type_names[0] if pt.type_names else "Block"
        part_ports = ports_by_owner_type.get(type_name, [])
        part_findings = findings_by_el.get(pt.name, []) + findings_by_el.get(type_name, [])
        attrs_fmt = {k: _format_attr_val(v) for k, v in pt.attributes.items()}
        tree_parts.append(
            {
                "id": pt.name,
                "name": pt.name,
                "type_name": type_name,
                "stereotype": stereo,
                "is_soi": pt.is_soi,
                "is_external": pt.is_external,
                "is_switch": pt.is_switch,
                "switch_id": pt.switch_id,
                "port_count": len(part_ports),
                "has_error": any(f["severity"] == "ERROR" for f in part_findings),
            }
        )
        elements[pt.name] = {
            "id": pt.name,
            "kind": "part",
            "title": f"{pt.name} : {type_name}",
            "stereotype": stereo,
            "subtitle": f"Physical architecture element ({', '.join(pt.supertype_names[:3]) or type_name})",
            "status": "FAIL" if any(f["severity"] == "ERROR" for f in part_findings) else "PASS",
            "attributes": {
                "Type Definition": type_name,
                "Supertypes": ", ".join(pt.direct_supertypes or pt.supertype_names[:3]) or "—",
                **attrs_fmt,
            },
            "ports": part_ports,
            "flows": flows_by_part.get(pt.name, []),
            "links": {
                "allocated_functions": sorted(set(allocs_by_part.get(pt.name, []))),
                "satisfied_requirements": sorted(set(reqs_by_part.get(pt.name, []))),
            },
            "findings": part_findings,
            "sysml_snippet": _extract_sysml_snippet(sysml_text, pt.name) or _extract_sysml_snippet(sysml_text, type_name),
        }

    # Tree: Logical & Verification
    tree_logical: list[dict[str, Any]] = []
    for st_obj in sorted([s for s in loaded.states if s.is_definition], key=lambda s: s.name):
        tree_logical.append({"id": st_obj.name, "name": st_obj.name, "stereotype": "«stateMachine»", "substates": list(st_obj.substates)})
        elements[st_obj.name] = {
            "id": st_obj.name,
            "kind": "state",
            "title": st_obj.name,
            "stereotype": "«stateMachine»",
            "subtitle": f"Operational modes: {', '.join(st_obj.substates) or '—'}",
            "status": "PASS",
            "attributes": {"Substates": ", ".join(st_obj.substates) or "—"},
            "links": {"allocated_to": alloc_target_by_src.get(st_obj.name, [])},
            "findings": [],
            "sysml_snippet": _extract_sysml_snippet(sysml_text, st_obj.name),
        }
    for act in sorted([a for a in loaded.actions if not a.is_definition], key=lambda a: a.name):
        targets = alloc_target_by_src.get(act.name, [])
        tree_logical.append({"id": act.name, "name": act.name, "stereotype": "«action»", "allocated_to": targets})
        elements[act.name] = {
            "id": act.name,
            "kind": "action",
            "title": act.name,
            "stereotype": "«action»",
            "subtitle": f"Allocated to: {', '.join(targets) or 'Unallocated'}",
            "status": "PASS" if targets else "WARN",
            "attributes": {"Action Def": act.type_names[0] if act.type_names else act.name, "Allocated To": ", ".join(targets) or "—"},
            "links": {"allocated_to": targets},
            "findings": [],
            "sysml_snippet": _extract_sysml_snippet(sysml_text, act.name),
        }

    tree_vers: list[dict[str, Any]] = []
    for v in sorted(loaded.verifies, key=lambda x: x.verifier_qname):
        vname = _short(v.verifier_qname)
        req_obj = loaded.req_by_qname.get(v.requirement_qname)
        rid = req_obj.req_id if req_obj else _short(v.requirement_qname)
        tree_vers.append({"id": vname, "name": vname, "method": v.method or "IADT", "dal": v.dal or "", "req_id": rid})
        elements[vname] = {
            "id": vname,
            "kind": "verification",
            "title": vname,
            "stereotype": "«verify»",
            "subtitle": f"Verifies {rid} via {v.method or 'IADT'} ({v.dal or '—'})",
            "status": "PASS",
            "attributes": {"Requirement": rid, "IADT Method": v.method or "—", "DAL": v.dal or "—"},
            "links": {"requirements": [rid]},
            "findings": findings_by_el.get(vname, []),
            "sysml_snippet": _extract_sysml_snippet(sysml_text, vname),
        }

    # Render all 3 interactive SVGs
    eff_focus = focus_req_id if (focus_req_id and focus_req_id in loaded.req_by_id) else (tree_reqs[0]["id"] if tree_reqs else None)
    svgs = {
        "se_vee_closure": render_se_vee_closure_svg(loaded, report),
        "requirement_linkage": render_requirement_linkage_svg(loaded, req_id=eff_focus),
        "interconnection_ibd": render_interconnection_ibd_svg(loaded, report, focus_filter=ibd_filter or None),
    }

    seed_rids = sorted(suspect_ids) or ([tree_reqs[0]["id"]] if tree_reqs else [])
    default_blast = compute_blast_radius(loaded, seed_rids).to_dict() if seed_rids else None

    return {
        "ok": True,
        "package_name": pkg_name,
        "sysml_text": sysml_text,
        "validation": report.to_dict(),
        "tpm_budgets": tpm_budgets,
        "tree": {
            "requirements": tree_reqs,
            "logical": tree_logical,
            "physical": tree_parts,
            "port_defs": [pd.name for pd in sorted(loaded.port_defs, key=lambda p: p.name)],
            "verifications": tree_vers,
        },
        "elements": elements,
        "rtm_rows": rtm_rows,
        "icd_rows": icd_rows,
        "n2": {"components": n2_comps, "grid": {f"{s}||{d}": v for (s, d), v in n2_grid.items()}},
        "audit_rows": audit_rows,
        "svgs": svgs,
        "focus_req_id": eff_focus,
        "blast_radius": default_blast,
    }


def _bundles_with_tables(gate: Gate1Session) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for rid in sorted(gate.bundles.keys()):
        b = gate.bundles[rid]
        tv = gate.bundle_to_se_tables(rid)
        out.append(
            {
                "req_id": rid,
                "bundle": b.model_dump(mode="json"),
                "tables": {
                    "architecture_rows": tv.architecture_rows,
                    "interface_rows": tv.interface_rows,
                    "budget_rows": tv.budget_rows,
                    "anatomy_rows": tv.anatomy_rows,
                },
            }
        )
    return out


def load_preset_workspace(preset_id: str, *, projection_mode: ProjectionMode | None = None) -> dict[str, Any]:
    """Load a complete Reference Project or Draft Spec Table for ModelHarness Studio."""
    if preset_id not in REFERENCE_PROJECTS:
        raise ValueError(f"Unknown preset_id '{preset_id}'. Valid presets: {list(REFERENCE_PROJECTS)}")
    meta = REFERENCE_PROJECTS[preset_id]
    pack = PackRegistry.load(meta["pack_id"])
    csv_path: Path = meta["csv_path"]
    csv_text = csv_path.read_text(encoding="utf-8")
    raw_rows = load_requirements_file(csv_path)
    passed, quarantined = screen_batch(raw_rows, pack=pack)

    header_line = csv_text.splitlines()[0] if csv_text.splitlines() else ""
    col_map = detect_column_mapping([c.strip() for c in next(csv.reader([header_line]), [])])

    resp: dict[str, Any] = {
        "ok": True,
        "preset_id": preset_id,
        "title": meta["title"],
        "pack_id": pack.pack_id,
        "projection_mode": projection_mode or pack.ontology.projection_mode,
        "csv_text": csv_text,
        "column_mapping": col_map,
        "raw_rows": [r.model_dump(mode="json") for r in raw_rows],
        "screening": {
            "total": len(raw_rows),
            "passed_count": len(passed),
            "quarantined_count": len(quarantined),
            "passed": [r.model_dump(mode="json") for r in passed],
            "quarantined": [r.model_dump(mode="json") for r in quarantined],
        },
        "gate": None,
        "snapshot": None,
    }

    signed_path: Path | None = meta["signed_path"]
    if signed_path is not None and signed_path.is_file():
        baseline = SignedBaseline.model_validate_json(signed_path.read_text(encoding="utf-8"))
        gate = Gate1Session.from_extraction(
            package_name=baseline.package_name,
            soi_name=baseline.soi_name,
            extracted_bundles=baseline.bundles,
            layer0_quarantined_ids=[q.req_id for q in quarantined],
            pack_id=pack.pack_id,
            pack_sha256=baseline.pack_sha256 or ("" if pack.pack_id == "ears_incose_default" else pack.pack_sha256),
        )
        eff_proj = projection_mode or pack.ontology.projection_mode
        is_legacy = pack.pack_id == "ears_incose_default" and not baseline.pack_sha256 and eff_proj == "vanilla"
        eff_pack = None if is_legacy else pack
        adt = ADTEngine(auto_compile=False) if eff_pack is None else ADTEngine.from_pack(eff_pack)
        asm = assemble_signed_baseline(baseline, pack=eff_pack, adt_engine=adt, strict_adt=True)
        std_text, std_sha = emit_and_hash(asm.graph, bundle_libraries=False, pack=eff_pack, projection_mode=eff_proj)
        bnd_text, bnd_sha = emit_and_hash(asm.graph, bundle_libraries=True, pack=eff_pack, projection_mode=eff_proj)

        with tempfile.TemporaryDirectory(prefix="mh_studio_preset_") as td:
            out_f = write_canonical_utf8_lf(Path(td) / f"{asm.graph.package_name}_bundled.sysml", bnd_text)
            with load_sysml_model(out_f, include_workspace_libraries=False) as loaded:
                rep = validate_loaded_model(loaded, profile="strict", reqs_csv_path=csv_path, pack=eff_pack)
                snap = build_model_snapshot(loaded, rep, std_text, reqs_csv_path=csv_path)

        resp["gate"] = {
            "package_name": baseline.package_name,
            "soi_name": baseline.soi_name,
            "signed_baseline": baseline.model_dump(mode="json"),
            "bundle_sha256": baseline.bundle_sha256,
            "standard_sha256": std_sha,
            "bundled_sha256": bnd_sha,
            "standard_sysml": std_text,
            "bundled_sysml": bnd_text,
            "items": _bundles_with_tables(gate),
        }
        resp["snapshot"] = snap
    return resp


def _resolve_model_key(model_key: str) -> tuple[Path, Path | None, str | None, bool]:
    """Resolve a built-in model key (`pilot1`/`pilot2`/`pilot3`/`fault:<name>`) to `(sysml_path, csv_path, pack_id, is_bundled)`."""
    if model_key in REFERENCE_PROJECTS and REFERENCE_PROJECTS[model_key]["sysml_path"] is not None:
        m = REFERENCE_PROJECTS[model_key]
        sp = Path(m["sysml_path"])
        return sp, Path(m["csv_path"]), m["pack_id"] if m["pack_id"] != "ears_incose_default" else None, "_bundled.sysml" in sp.name.lower()
    if model_key.startswith("fault:"):
        fname = Path(model_key.removeprefix("fault:")).name
        target = BROKEN_DIR / fname
        if not target.is_file():
            raise ValueError(f"Fault sample not found: {fname}")
        return target, None, None, False
    raise ValueError(f"Unknown model_key '{model_key}'.")


def inspect_target_model(
    *,
    sysml_text: str | None = None,
    model_key: str | None = None,
    profile: ValidationProfile = "general",
    pack_id: str | None = None,
    reqs_csv_text: str | None = None,
    focus_req_id: str | None = None,
    ibd_filter: str | None = None,
) -> dict[str, Any]:
    """Inspect any `.sysml` text or built-in preset/fault model and return a full Studio Model Snapshot."""
    with tempfile.TemporaryDirectory(prefix="mh_studio_inspect_") as td:
        td_path = Path(td)
        is_bundled = False
        csv_path: Path | None = None
        eff_pack_id = pack_id

        if model_key:
            src_sysml, default_csv, default_pack, is_bundled = _resolve_model_key(model_key)
            raw_sysml = src_sysml.read_text(encoding="utf-8")
            model_file = src_sysml
            csv_path = default_csv
            if eff_pack_id is None:
                eff_pack_id = default_pack
        else:
            if not sysml_text or not sysml_text.strip():
                raise ValueError("Provide either 'sysml_text' or 'model_key'.")
            raw_sysml = sysml_text
            is_bundled = "package AvionicsLibrary" in raw_sysml and "package TraceabilityLibrary" in raw_sysml
            model_file = write_canonical_utf8_lf(td_path / "inspect_target.sysml", raw_sysml)

        if reqs_csv_text is not None and reqs_csv_text.strip():
            csv_path = td_path / "reqs.csv"
            csv_path.write_text(reqs_csv_text, encoding="utf-8", newline="\n")

        pack = PackRegistry.load(eff_pack_id) if eff_pack_id else None
        extra_libs = list(pack.extra_library_files) if (pack is not None and not is_bundled) else None
        with load_sysml_model(model_file, include_workspace_libraries=not is_bundled, extra_library_files=extra_libs) as loaded:
            report = validate_loaded_model(loaded, profile=profile, reqs_csv_path=csv_path, pack=pack)
            return build_model_snapshot(
                loaded,
                report,
                raw_sysml,
                reqs_csv_path=csv_path,
                focus_req_id=focus_req_id,
                ibd_filter=ibd_filter,
            )


def run_what_if_ecr(
    *,
    sysml_text: str | None = None,
    model_key: str | None = None,
    reqs_csv_text: str | None = None,
    pack_id: str | None = None,
    edited_req_id: str | None = None,
    edited_req_text: str | None = None,
    disable_switch: str | None = None,
) -> dict[str, Any]:
    """Interactive Day-2 ECR What-If Simulator (Suspect Link diff + Budget preview + Switch SPOF drill)."""
    with tempfile.TemporaryDirectory(prefix="mh_studio_whatif_") as td:
        td_path = Path(td)
        is_bundled = False
        eff_pack_id = pack_id
        csv_text_orig = reqs_csv_text or ""

        if model_key:
            src_sysml, default_csv, default_pack, is_bundled = _resolve_model_key(model_key)
            raw_sysml = src_sysml.read_text(encoding="utf-8")
            if not csv_text_orig and default_csv and default_csv.is_file():
                csv_text_orig = default_csv.read_text(encoding="utf-8")
            if eff_pack_id is None:
                eff_pack_id = default_pack
        else:
            if not sysml_text or not sysml_text.strip():
                raise ValueError("Provide 'sysml_text' or 'model_key'.")
            raw_sysml = sysml_text
            is_bundled = "package AvionicsLibrary" in raw_sysml and "package TraceabilityLibrary" in raw_sysml

        mutated_sysml = raw_sysml
        switch_drill_note = ""
        if disable_switch and disable_switch.strip():
            sw = disable_switch.strip()
            # Reroute disabled switch flows onto primary switch (e.g. acsB -> acsA) to test DAL-A SPOF (MH-09)
            replacement_usage = "acsA" if sw.lower() != "acsa" else "acsB"
            replacement_id = "ACS_A" if sw.upper() != "ACS_A" else "ACS_B"
            sw_camel = sw[0].lower() + sw[1:] if "_" not in sw else "".join(
                p.lower() if i == 0 else p.capitalize() for i, p in enumerate(sw.split("_"))
            )
            mutated_sysml = re.sub(rf"\b{re.escape(sw_camel)}\b", replacement_usage, mutated_sysml)
            mutated_sysml = mutated_sysml.replace(f'"{sw}"', f'"{replacement_id}"')
            switch_drill_note = f"Simulated outage of '{sw}' -> traffic routed solely via '{replacement_id}'."

        word_diff: list[dict[str, str]] = []
        mutated_csv_path: Path | None = None
        orig_text = ""
        if csv_text_orig.strip():
            rows = load_requirements_csv_text(csv_text_orig)
            out_buf = io.StringIO()
            writer = csv.DictWriter(
                out_buf,
                fieldnames=["req_id", "parent_req_id", "text", "dal", "verification_method", "owner", "category", "spec_level", "doc_section", "rationale_note"],
            )
            writer.writeheader()
            for r in rows:
                txt = r.text
                if edited_req_id and r.req_id == edited_req_id and edited_req_text is not None:
                    orig_text = r.text
                    txt = edited_req_text
                    for tok in difflib.ndiff(orig_text.split(), txt.split()):
                        if tok.startswith("- "):
                            word_diff.append({"op": "del", "text": tok[2:]})
                        elif tok.startswith("+ "):
                            word_diff.append({"op": "add", "text": tok[2:]})
                        elif tok.startswith("  "):
                            word_diff.append({"op": "eq", "text": tok[2:]})
                writer.writerow(
                    {
                        "req_id": r.req_id,
                        "parent_req_id": r.parent_req_id or "",
                        "text": txt,
                        "dal": r.dal,
                        "verification_method": r.verification_method,
                        "owner": r.owner,
                        "category": r.category,
                        "spec_level": r.spec_level,
                        "doc_section": r.doc_section,
                        "rationale_note": r.rationale_note,
                    }
                )
            mutated_csv_path = td_path / "whatif_reqs.csv"
            mutated_csv_path.write_text(out_buf.getvalue(), encoding="utf-8", newline="\n")

        model_file = write_canonical_utf8_lf(td_path / "whatif_model.sysml", mutated_sysml)
        pack = PackRegistry.load(eff_pack_id) if eff_pack_id else None
        extra_libs = list(pack.extra_library_files) if (pack is not None and not is_bundled) else None

        with load_sysml_model(model_file, include_workspace_libraries=not is_bundled, extra_library_files=extra_libs) as loaded:
            report = validate_loaded_model(loaded, profile="strict", reqs_csv_path=mutated_csv_path, pack=pack)
            seed_ids = [edited_req_id] if (edited_req_id and edited_req_id in loaded.req_by_id) else (
                [loaded.requirements[0].req_id] if loaded.requirements else []
            )
            blast = compute_blast_radius(loaded, seed_ids).to_dict() if seed_ids else None

            # Live proposed budget preview if edited_req_text carries a new numeric bound
            proposed_budget_impact: list[dict[str, Any]] = []
            if edited_req_id and edited_req_text:
                m_bound = re.search(
                    r"(?:<=|>=|<|>|within|not\s+exceed|at\s+least)\s*([-+]?\d+(?:\.\d+)?)\s*(ms|s|kg|W|degC|K|pct|%)\b",
                    edited_req_text,
                    re.IGNORECASE,
                )
                if m_bound:
                    new_val = float(m_bound.group(1))
                    new_unit = "pct" if m_bound.group(2) == "%" else m_bound.group(2)
                    for bc in loaded.bound_constraints:
                        if str(bc.metadata.get("TracedTo", {}).get("req_id", "")) == edited_req_id and bc.lhs_quantity and bc.rhs_quantity:
                            try:
                                actual_q = bc.lhs_quantity.to_unit(new_unit)
                                op = bc.operator or "<="
                                ok_new = (actual_q.value <= new_val) if op in ("<=", "<") else (actual_q.value >= new_val)
                                margin_new = (new_val - actual_q.value) if op in ("<=", "<") else (actual_q.value - new_val)
                                proposed_budget_impact.append(
                                    {
                                        "constraint": bc.name,
                                        "actual": actual_q.format_str(),
                                        "old_limit": bc.rhs_quantity.format_str(),
                                        "new_limit": f"{new_val:g} {new_unit}",
                                        "new_margin": f"{margin_new:g} {new_unit}",
                                        "passed": ok_new,
                                    }
                                )
                            except Exception:
                                pass

        return {
            "ok": True,
            "switch_drill_note": switch_drill_note,
            "original_text": orig_text,
            "edited_text": edited_req_text or "",
            "word_diff": word_diff,
            "validation": report.to_dict(),
            "blast_radius": blast,
            "proposed_budget_impact": proposed_budget_impact,
        }


def run_rag_preview_api(
    *,
    rows: Sequence[dict[str, Any]],
    pack_id: str = "ears_incose_default",
) -> dict[str, Any]:
    """Run offline 3-Store BM25 retrieval preview for requirements."""
    pack = PackRegistry.load(pack_id)
    req_rows = [RequirementRow.model_validate_json(json.dumps(r)) for r in rows]
    passed, _ = screen_batch(req_rows, pack=pack)
    ret = ThreeStoreRetriever.from_pack(pack, embedding_model="")
    items = []
    for p in passed:
        res = ret.retrieve(f"{p.req_id} {p.raw_text}")
        items.append({"req_id": p.req_id, "mode": res.mode, "citations": list(res.rag_citations[:6])})
    return {"ok": True, "pack_id": pack.pack_id, "items": items}


def run_extract_api(
    *,
    rows: Sequence[dict[str, Any]],
    pack_id: str = "ears_incose_default",
    package_name: str = "ModelHarness_Build",
    soi_name: str = "CommonCoreSystem",
    slot_profile: str = "standard",
) -> dict[str, Any]:
    """Run Layer 1 RAG-grounded AI extraction and return bundles + editable SE tables."""
    pack = PackRegistry.load(pack_id)
    req_rows = [RequirementRow.model_validate_json(json.dumps(r)) for r in rows]
    passed, quarantined = screen_batch(req_rows, pack=pack, slot_profile="strict" if slot_profile == "strict" else "standard")
    if not passed:
        raise ValueError("No PASS requirements available for extraction. Resolve Quarantine rows first.")
    llm_cfg = LLMConfig.from_env()
    cache = ExtractionCache()
    before_hits = cache.stats()["hits"]
    retriever = ThreeStoreRetriever.from_pack(pack, embedding_model=llm_cfg.embedding_model)
    adapter = DualProviderLLMAdapter(config=llm_cfg)
    extracted = extract_batch(passed, retriever=retriever, adapter=adapter, pack=pack, cache=cache)
    after_stats = cache.stats()
    gate = Gate1Session.from_extraction(
        package_name=package_name,
        soi_name=soi_name,
        extracted_bundles=extracted,
        layer0_quarantined_ids=[q.req_id for q in quarantined],
        pack_id=pack.pack_id,
        pack_sha256=pack.pack_sha256,
    )
    return {
        "ok": True,
        "package_name": package_name,
        "soi_name": soi_name,
        "pack_id": pack.pack_id,
        "pack_sha256": pack.pack_sha256,
        "model_used": adapter.last_model_used,
        "cache_hits_delta": after_stats["hits"] - before_hits,
        "items": _bundles_with_tables(gate),
    }


def seal_and_compile_studio(
    *,
    package_name: str,
    soi_name: str,
    items: Sequence[dict[str, Any]],
    reviewer_id: str = "lead_systems_eng",
    rationale: str = "Approved in ModelHarness Studio.",
    pack_id: str = "ears_incose_default",
    projection_mode: ProjectionMode | None = None,
    reqs_csv_text: str | None = None,
    baseline_sysml_text: str | None = None,
    verify_repeatability: bool = False,
) -> dict[str, Any]:
    """Apply optional table edits, seal SHA-256 baseline, compile deterministically & return full snapshot."""
    pack = PackRegistry.load(pack_id)
    raw_bundles = [IntentBundle.model_validate_json(json.dumps(it["bundle"])) for it in items]
    gate = Gate1Session.from_extraction(
        package_name=package_name,
        soi_name=soi_name,
        extracted_bundles=raw_bundles,
        pack_id=pack.pack_id,
        pack_sha256=pack.pack_sha256,
    )
    for it in items:
        if it.get("tables") and it.get("edited"):
            tv = it["tables"]
            gate.apply_se_tables_edit(
                it["req_id"],
                AllocationTablesView(
                    anatomy_rows=list(tv.get("anatomy_rows") or []),
                    architecture_rows=list(tv.get("architecture_rows") or []),
                    interface_rows=list(tv.get("interface_rows") or []),
                    budget_rows=list(tv.get("budget_rows") or []),
                ),
                rationale=str(it.get("override_rationale") or ""),
            )
    eff_proj = projection_mode or pack.ontology.projection_mode
    is_legacy = pack.pack_id == "ears_incose_default" and eff_proj == "vanilla" and not baseline_sysml_text
    sealed = gate.seal(
        reviewer_id=reviewer_id,
        rationale=rationale,
        pack_id=pack.pack_id,
        pack_sha256="" if is_legacy else pack.pack_sha256,
    )
    eff_pack = None if is_legacy else pack
    adt = ADTEngine(auto_compile=False) if eff_pack is None else ADTEngine.from_pack(eff_pack)

    with tempfile.TemporaryDirectory(prefix="mh_studio_compile_") as td:
        td_path = Path(td)
        if baseline_sysml_text and baseline_sysml_text.strip():
            bf = td_path / "base.sysml"
            bf.write_bytes(baseline_sysml_text.encode("utf-8"))
            asm = merge_baseline_with_delta(bf, sealed, pack=eff_pack, adt_engine=adt, strict_adt=True)
        else:
            asm = assemble_signed_baseline(sealed, pack=eff_pack, adt_engine=adt, strict_adt=True)

        std_text, std_sha = emit_and_hash(asm.graph, bundle_libraries=False, pack=eff_pack, projection_mode=eff_proj)
        bnd_text, bnd_sha = emit_and_hash(asm.graph, bundle_libraries=True, pack=eff_pack, projection_mode=eff_proj)
        rep_hashes = (
            [emit_and_hash(asm.graph, bundle_libraries=True, pack=eff_pack, projection_mode=eff_proj)[1] for _ in range(5)]
            if verify_repeatability
            else []
        )
        csv_path: Path | None = None
        if reqs_csv_text and reqs_csv_text.strip():
            csv_path = td_path / "reqs.csv"
            csv_path.write_text(reqs_csv_text, encoding="utf-8", newline="\n")
        out_f = write_canonical_utf8_lf(td_path / f"{asm.graph.package_name}_bundled.sysml", bnd_text)
        with load_sysml_model(out_f, include_workspace_libraries=False) as loaded:
            report = validate_loaded_model(loaded, profile="strict", reqs_csv_path=csv_path, pack=eff_pack)
            snap = build_model_snapshot(loaded, report, std_text, reqs_csv_path=csv_path)

    return {
        "ok": True,
        "bundle_sha256": sealed.bundle_sha256,
        "standard_sha256": std_sha,
        "bundled_sha256": bnd_sha,
        "standard_sysml": std_text,
        "bundled_sysml": bnd_text,
        "repeatability_hashes": rep_hashes,
        "signed_baseline": sealed.model_dump(mode="json"),
        "items": _bundles_with_tables(gate),
        "snapshot": snap,
    }


def build_binary_report(
    *,
    report_format: str,
    sysml_text: str | None = None,
    model_key: str | None = None,
    reqs_csv_text: str | None = None,
    pack_id: str | None = None,
    profile: ValidationProfile = "strict",
) -> tuple[bytes, str, str]:
    """Generate binary download payload `(bytes, content_type, filename)` for Excel/HTML/SysML/Libraries."""
    if report_format == "libraries_zip":
        pack = PackRegistry.load(pack_id) if pack_id else None
        return build_shared_libraries_zip(pack), "application/zip", f"{pack_id or 'avionics'}_libraries.zip"

    with tempfile.TemporaryDirectory(prefix="mh_studio_dl_") as td:
        td_path = Path(td)
        is_bundled = False
        eff_pack_id = pack_id
        csv_path: Path | None = None
        if model_key:
            src_sysml, default_csv, default_pack, is_bundled = _resolve_model_key(model_key)
            raw_sysml = src_sysml.read_text(encoding="utf-8")
            model_file = src_sysml
            csv_path = default_csv
            eff_pack_id = eff_pack_id or default_pack
        else:
            if not sysml_text:
                raise ValueError("Provide 'sysml_text' or 'model_key'.")
            raw_sysml = sysml_text
            is_bundled = "package AvionicsLibrary" in raw_sysml and "package TraceabilityLibrary" in raw_sysml
            model_file = write_canonical_utf8_lf(td_path / "model.sysml", raw_sysml)

        if reqs_csv_text and reqs_csv_text.strip():
            csv_path = td_path / "reqs.csv"
            csv_path.write_text(reqs_csv_text, encoding="utf-8", newline="\n")

        if report_format in ("bundled_sysml", "modular_sysml"):
            fname = "ModelHarness_bundled.sysml" if report_format == "bundled_sysml" else "ModelHarness.sysml"
            return raw_sysml.encode("utf-8"), "text/plain; charset=utf-8", fname

        pack = PackRegistry.load(eff_pack_id) if eff_pack_id else None
        extra_libs = list(pack.extra_library_files) if (pack is not None and not is_bundled) else None
        with load_sysml_model(model_file, include_workspace_libraries=not is_bundled, extra_library_files=extra_libs) as loaded:
            report = validate_loaded_model(loaded, profile=profile, reqs_csv_path=csv_path, pack=pack)
            if report_format == "xlsx":
                out = generate_excel_report(loaded, report, td_path / "ModelHarness_Report.xlsx", reqs_csv_path=csv_path)
                return out.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "ModelHarness_Report.xlsx"
            if report_format == "html":
                out = generate_html_report(loaded, report, td_path / "ModelHarness_Report.html", reqs_csv_path=csv_path)
                return out.read_bytes(), "text/html; charset=utf-8", "ModelHarness_Report.html"
    raise ValueError(f"Unsupported report_format '{report_format}'.")


def scan_watch_directory(
    directory: str,
    *,
    profile: ValidationProfile = "general",
    pack_id: str | None = None,
    reqs_csv_path: str | None = None,
) -> dict[str, Any]:
    """Scan a local Cameo `.sysml` export folder and audit the most recently modified `.sysml` file."""
    target_dir = Path(directory).expanduser().resolve()
    if not target_dir.is_dir():
        raise ValueError(f"Watch directory does not exist: {target_dir}")
    sysml_files = sorted(target_dir.glob("*.sysml"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not sysml_files:
        return {"ok": True, "directory": str(target_dir), "files": [], "latest": None, "snapshot": None}
    newest = sysml_files[0]
    raw_sysml = newest.read_text(encoding="utf-8", errors="replace")
    is_bundled = "package AvionicsLibrary" in raw_sysml and "package TraceabilityLibrary" in raw_sysml
    pack = PackRegistry.load(pack_id) if pack_id else None
    extra_libs = list(pack.extra_library_files) if (pack is not None and not is_bundled) else None
    csv_p = Path(reqs_csv_path) if (reqs_csv_path and Path(reqs_csv_path).is_file()) else None
    with load_sysml_model(newest, include_workspace_libraries=not is_bundled, extra_library_files=extra_libs) as loaded:
        report = validate_loaded_model(loaded, profile=profile, reqs_csv_path=csv_p, pack=pack)
        snap = build_model_snapshot(loaded, report, raw_sysml, reqs_csv_path=csv_p)
    return {
        "ok": True,
        "directory": str(target_dir),
        "files": [{"name": f.name, "mtime": f.stat().st_mtime, "size": f.stat().st_size} for f in sysml_files[:20]],
        "latest": {"name": newest.name, "path": str(newest), "mtime": newest.stat().st_mtime},
        "snapshot": snap,
    }
