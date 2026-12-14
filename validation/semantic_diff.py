"""ModelHarness v2.1 — Scoped 10-Bucket AST Semantic Diff Engine (`MH-SYS-09`).

Compares two `.sysml` revisions purely via Open-MBEE `sysml-sdk` projections (zero regex / line diffs)
and generates a plain-English Systems Engineering impact summary covering 10 MBSE buckets:
  1. `parts` (definitions, usages, quantitative attribute budgets, and `@Metadata` stereotypes)
  2. `ports` (types & conjugation `Port` <-> `~Port`)
  3. `flows` (directed ICD flows & payloads)
  4. `constraints` (asserted quantitative rollups & pass/fail margins)
  5. `requirements` (requirement baseline & `@Provenance` text hashes)
  6. `satisfy` (physical satisfaction links)
  7. `verify` (V-model verification links & IADT methods)
  8. `states_actions` (logical operational modes & functional actions)
  9. `allocations` (`allocate` logical-to-physical mappings)
 10. `refine_trace` (`#refine`, `#trace`, and `#derivation` links)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from core.parser_adapter import LoadedModel, Quantity, load_sysml_model

DiffCategory = Literal[
    "parts",
    "ports",
    "flows",
    "constraints",
    "requirements",
    "satisfy",
    "verify",
    "states_actions",
    "allocations",
    "refine_trace",
]
ChangeType = Literal["ADDED", "REMOVED", "MODIFIED"]


@dataclass(frozen=True)
class DiffChange:
    category: DiffCategory
    change_type: ChangeType
    element: str
    summary: str
    before: Any = None
    after: Any = None


@dataclass
class SemanticDiffReport:
    old_path: str
    new_path: str
    changes: list[DiffChange] = field(default_factory=list)
    load_errors: list[str] = field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return len(self.changes) > 0

    def changes_in(self, category: DiffCategory) -> list[DiffChange]:
        return [c for c in self.changes if c.category == category]

    def to_dict(self) -> dict[str, Any]:
        return {
            "old_path": self.old_path,
            "new_path": self.new_path,
            "has_changes": self.has_changes,
            "total_changes": len(self.changes),
            "load_errors": self.load_errors,
            "changes": [
                {
                    "category": c.category,
                    "change_type": c.change_type,
                    "element": c.element,
                    "summary": c.summary,
                    "before": c.before,
                    "after": c.after,
                }
                for c in self.changes
            ],
        }


def _rel_key(qname: str, root_packages: list[str]) -> str:
    """Normalize qualified names across package renames by stripping the top-level package prefix if single-root."""
    if len(root_packages) == 1:
        prefix = f"{root_packages[0]}::"
        if qname.startswith(prefix):
            return qname[len(prefix) :]
    return qname


def _rel_dot_chain(chain: str, root_packages: list[str]) -> str:
    return ".".join(_rel_key(seg, root_packages) for seg in chain.split(".") if seg)


def _fmt_part_attrs(attrs: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k in sorted(attrs):
        v = attrs[k]
        out[k] = v.format_str() if isinstance(v, Quantity) else v
    return out


def diff_loaded_models(old_model: LoadedModel, new_model: LoadedModel) -> SemanticDiffReport:
    """Compare two `LoadedModel` instances across all 10 scoped MBSE semantic buckets."""
    report = SemanticDiffReport(
        old_path=str(old_model.source_path),
        new_path=str(new_model.source_path),
    )

    if old_model.syntax_errors:
        report.load_errors.append(f"Old model parse error: {old_model.syntax_errors[0].message}")
    if new_model.syntax_errors:
        report.load_errors.append(f"New model parse error: {new_model.syntax_errors[0].message}")
    if report.load_errors:
        return report

    old_pkgs = old_model.target_packages
    new_pkgs = new_model.target_packages

    # 1. Parts (Definitions, Usages, Attributes, and Stereotypes)
    old_parts = {_rel_key(p.qualified_name, old_pkgs): p for p in old_model.parts}
    new_parts = {_rel_key(p.qualified_name, new_pkgs): p for p in new_model.parts}
    for key in sorted(set(old_parts) | set(new_parts)):
        op, np = old_parts.get(key), new_parts.get(key)
        if op is None and np is not None:
            kind = "part def" if np.is_definition else "part"
            report.changes.append(
                DiffChange(
                    "parts",
                    "ADDED",
                    key,
                    f"Added {kind} '{key}' (types: {list(np.type_names)}).",
                    after=list(np.type_names),
                )
            )
        elif np is None and op is not None:
            kind = "part def" if op.is_definition else "part"
            report.changes.append(
                DiffChange("parts", "REMOVED", key, f"Removed {kind} '{key}'.", before=list(op.type_names))
            )
        elif op is not None and np is not None:
            if op.type_names != np.type_names or op.supertype_names != np.supertype_names:
                report.changes.append(
                    DiffChange(
                        "parts",
                        "MODIFIED",
                        key,
                        f"Retyped part '{key}': {list(op.type_names)} -> {list(np.type_names)}.",
                        before=list(op.type_names),
                        after=list(np.type_names),
                    )
                )
            oa = _fmt_part_attrs(op.attributes)
            na = _fmt_part_attrs(np.attributes)
            if oa != na:
                report.changes.append(
                    DiffChange(
                        "parts",
                        "MODIFIED",
                        key,
                        f"Modified quantitative attributes on part '{key}': {oa} -> {na}.",
                        before=oa,
                        after=na,
                    )
                )
            om = sorted(op.metadata.keys())
            nm = sorted(np.metadata.keys())
            if om != nm:
                report.changes.append(
                    DiffChange(
                        "parts",
                        "MODIFIED",
                        key,
                        f"Modified metadata stereotypes on part '{key}': {om} -> {nm}.",
                        before=om,
                        after=nm,
                    )
                )

    # 2. Ports & Conjugation
    old_ports = {_rel_key(pt.qualified_name, old_pkgs): pt for pt in old_model.ports}
    new_ports = {_rel_key(pt.qualified_name, new_pkgs): pt for pt in new_model.ports}
    for key in sorted(set(old_ports) | set(new_ports)):
        opt, npt = old_ports.get(key), new_ports.get(key)
        if opt is None and npt is not None:
            report.changes.append(
                DiffChange(
                    "ports",
                    "ADDED",
                    key,
                    f"Added port '{key}' typed as '{npt.port_def_name}' (conjugated={npt.is_conjugated}).",
                    after=npt.port_def_name,
                )
            )
        elif npt is None and opt is not None:
            report.changes.append(
                DiffChange(
                    "ports",
                    "REMOVED",
                    key,
                    f"Removed port '{key}' (was '{opt.port_def_name}').",
                    before=opt.port_def_name,
                )
            )
        elif opt is not None and npt is not None:
            if opt.is_conjugated != npt.is_conjugated:
                report.changes.append(
                    DiffChange(
                        "ports",
                        "MODIFIED",
                        key,
                        (
                            f"Port conjugation FLIPPED on '{key}': "
                            f"'{opt.port_def_name}' (conjugated={opt.is_conjugated}) -> "
                            f"'{npt.port_def_name}' (conjugated={npt.is_conjugated})."
                        ),
                        before=opt.port_def_name,
                        after=npt.port_def_name,
                    )
                )
            elif opt.base_port_def_name != npt.base_port_def_name:
                report.changes.append(
                    DiffChange(
                        "ports",
                        "MODIFIED",
                        key,
                        f"Port type changed on '{key}': '{opt.port_def_name}' -> '{npt.port_def_name}'.",
                        before=opt.port_def_name,
                        after=npt.port_def_name,
                    )
                )

    # 3. Flows
    def _flow_sig(fl: Any, pkgs: list[str]) -> tuple[str, dict[str, Any]]:
        key = fl.name or f"{_rel_key(fl.source_port_qname or '', pkgs)}->{_rel_key(fl.target_port_qname or '', pkgs)}"
        sig = {
            "payloads": list(fl.payload_types),
            "source": [_rel_key(c, pkgs) for c in fl.source_chain],
            "target": [_rel_key(c, pkgs) for c in fl.target_chain],
        }
        return key, sig

    old_flows = dict(_flow_sig(fl, old_pkgs) for fl in old_model.flows)
    new_flows = dict(_flow_sig(fl, new_pkgs) for fl in new_model.flows)
    for key in sorted(set(old_flows) | set(new_flows)):
        of, nf = old_flows.get(key), new_flows.get(key)
        if of is None and nf is not None:
            report.changes.append(
                DiffChange("flows", "ADDED", key, f"Added flow '{key}' of {nf['payloads']}.", after=nf)
            )
        elif nf is None and of is not None:
            report.changes.append(
                DiffChange("flows", "REMOVED", key, f"Removed flow '{key}' of {of['payloads']}.", before=of)
            )
        elif of != nf:
            report.changes.append(
                DiffChange("flows", "MODIFIED", key, f"Modified flow '{key}': {of} -> {nf}.", before=of, after=nf)
            )

    # 4. Constraints & Quantitative Budgets
    def _constraint_sig(bc: Any) -> dict[str, Any]:
        return {
            "operator": bc.operator,
            "lhs": bc.lhs_expr,
            "actual": bc.lhs_quantity.format_str() if bc.lhs_quantity else None,
            "limit": bc.rhs_quantity.format_str() if bc.rhs_quantity else None,
            "passed": bc.passed,
        }

    old_cons = {_rel_key(c.qualified_name, old_pkgs): _constraint_sig(c) for c in old_model.bound_constraints}
    new_cons = {_rel_key(c.qualified_name, new_pkgs): _constraint_sig(c) for c in new_model.bound_constraints}
    for key in sorted(set(old_cons) | set(new_cons)):
        oc, nc = old_cons.get(key), new_cons.get(key)
        if oc is None and nc is not None:
            report.changes.append(
                DiffChange(
                    "constraints",
                    "ADDED",
                    key,
                    f"Added bound constraint '{key}' ({nc['actual']} {nc['operator']} {nc['limit']}).",
                    after=nc,
                )
            )
        elif nc is None and oc is not None:
            report.changes.append(
                DiffChange("constraints", "REMOVED", key, f"Removed bound constraint '{key}'.", before=oc)
            )
        elif oc != nc:
            report.changes.append(
                DiffChange(
                    "constraints",
                    "MODIFIED",
                    key,
                    (
                        f"Modified constraint '{key}': "
                        f"({oc['actual']} {oc['operator']} {oc['limit']}, passed={oc['passed']}) -> "
                        f"({nc['actual']} {nc['operator']} {nc['limit']}, passed={nc['passed']})."
                    ),
                    before=oc,
                    after=nc,
                )
            )

    # 5. Requirements
    old_reqs = {r.req_id: r for r in old_model.requirements}
    new_reqs = {r.req_id: r for r in new_model.requirements}
    for rid in sorted(set(old_reqs) | set(new_reqs)):
        orq, nrq = old_reqs.get(rid), new_reqs.get(rid)
        if orq is None and nrq is not None:
            report.changes.append(
                DiffChange("requirements", "ADDED", rid, f"Added requirement '{rid}'.", after=nrq.doc_text)
            )
        elif nrq is None and orq is not None:
            report.changes.append(
                DiffChange("requirements", "REMOVED", rid, f"Removed requirement '{rid}'.", before=orq.doc_text)
            )
        elif orq is not None and nrq is not None:
            old_h = (orq.provenance or {}).get("source_text_hash")
            new_h = (nrq.provenance or {}).get("source_text_hash")
            if orq.doc_text != nrq.doc_text or old_h != new_h:
                report.changes.append(
                    DiffChange(
                        "requirements",
                        "MODIFIED",
                        rid,
                        f"Requirement '{rid}' text/provenance hash changed.",
                        before={"doc": orq.doc_text, "hash": old_h},
                        after={"doc": nrq.doc_text, "hash": new_h},
                    )
                )

    # 6. Satisfaction Links (`satisfy`)
    old_sats = {
        (_rel_key(s.requirement_qname, old_pkgs), _rel_key(s.satisfying_qname, old_pkgs))
        for s in old_model.satisfies
    }
    new_sats = {
        (_rel_key(s.requirement_qname, new_pkgs), _rel_key(s.satisfying_qname, new_pkgs))
        for s in new_model.satisfies
    }
    for req_k, sat_k in sorted(new_sats - old_sats):
        report.changes.append(
            DiffChange("satisfy", "ADDED", req_k, f"Added satisfy link: '{sat_k}' satisfies '{req_k}'.", after=sat_k)
        )
    for req_k, sat_k in sorted(old_sats - new_sats):
        report.changes.append(
            DiffChange(
                "satisfy",
                "REMOVED",
                req_k,
                f"Removed satisfy link: '{sat_k}' no longer satisfies '{req_k}'.",
                before=sat_k,
            )
        )

    # 7. Verification Links (`verify`)
    old_vers = {
        (_rel_key(v.requirement_qname, old_pkgs), _rel_key(v.verifier_qname, old_pkgs)): (v.method, v.dal)
        for v in old_model.verifies
    }
    new_vers = {
        (_rel_key(v.requirement_qname, new_pkgs), _rel_key(v.verifier_qname, new_pkgs)): (v.method, v.dal)
        for v in new_model.verifies
    }
    for key in sorted(set(old_vers) | set(new_vers)):
        ov, nv = old_vers.get(key), new_vers.get(key)
        req_k, ver_k = key
        if ov is None and nv is not None:
            report.changes.append(
                DiffChange(
                    "verify",
                    "ADDED",
                    req_k,
                    f"Added verify link: '{ver_k}' verifies '{req_k}' (method={nv[0]}, dal={nv[1]}).",
                    after=nv,
                )
            )
        elif nv is None and ov is not None:
            report.changes.append(
                DiffChange("verify", "REMOVED", req_k, f"Removed verify link: '{ver_k}' no longer verifies '{req_k}'.", before=ov)
            )
        elif ov != nv:
            report.changes.append(
                DiffChange(
                    "verify",
                    "MODIFIED",
                    req_k,
                    f"Modified verification spec on '{ver_k}' for '{req_k}': {ov} -> {nv}.",
                    before=ov,
                    after=nv,
                )
            )

    # 8. Logical States & Actions (`states_actions`)
    old_states = {_rel_key(s.qualified_name, old_pkgs): s for s in old_model.states}
    new_states = {_rel_key(s.qualified_name, new_pkgs): s for s in new_model.states}
    for key in sorted(set(old_states) | set(new_states)):
        ost, nst = old_states.get(key), new_states.get(key)
        if ost is None and nst is not None:
            report.changes.append(
                DiffChange(
                    "states_actions",
                    "ADDED",
                    key,
                    f"Added {'state def' if nst.is_definition else 'state'} '{key}'.",
                    after=list(nst.substates),
                )
            )
        elif nst is None and ost is not None:
            report.changes.append(
                DiffChange(
                    "states_actions",
                    "REMOVED",
                    key,
                    f"Removed {'state def' if ost.is_definition else 'state'} '{key}'.",
                    before=list(ost.substates),
                )
            )
        elif ost is not None and nst is not None and ost.substates != nst.substates:
            report.changes.append(
                DiffChange(
                    "states_actions",
                    "MODIFIED",
                    key,
                    f"Modified substates on '{key}': {list(ost.substates)} -> {list(nst.substates)}.",
                    before=list(ost.substates),
                    after=list(nst.substates),
                )
            )

    old_acts = {_rel_key(a.qualified_name, old_pkgs): a for a in old_model.actions}
    new_acts = {_rel_key(a.qualified_name, new_pkgs): a for a in new_model.actions}
    for key in sorted(set(old_acts) | set(new_acts)):
        oa, na = old_acts.get(key), new_acts.get(key)
        if oa is None and na is not None:
            report.changes.append(
                DiffChange(
                    "states_actions",
                    "ADDED",
                    key,
                    f"Added {'action def' if na.is_definition else 'action'} '{key}'.",
                )
            )
        elif na is None and oa is not None:
            report.changes.append(
                DiffChange(
                    "states_actions",
                    "REMOVED",
                    key,
                    f"Removed {'action def' if oa.is_definition else 'action'} '{key}'.",
                )
            )

    # 9. Logical-to-Physical Allocations (`allocations`)
    old_allocs = {
        (_rel_dot_chain(a.source_qname, old_pkgs), _rel_dot_chain(a.target_qname, old_pkgs))
        for a in old_model.allocations
    }
    new_allocs = {
        (_rel_dot_chain(a.source_qname, new_pkgs), _rel_dot_chain(a.target_qname, new_pkgs))
        for a in new_model.allocations
    }
    for src_a, dst_a in sorted(new_allocs - old_allocs):
        report.changes.append(
            DiffChange("allocations", "ADDED", src_a, f"Added allocation: '{src_a}' -> '{dst_a}'.", after=dst_a)
        )
    for src_a, dst_a in sorted(old_allocs - new_allocs):
        report.changes.append(
            DiffChange("allocations", "REMOVED", src_a, f"Removed allocation: '{src_a}' -> '{dst_a}'.", before=dst_a)
        )

    # 10. Refinement, Trace & Derivation Links (`refine_trace`)
    def _collect_rt_edges(m: LoadedModel, pkgs: list[str]) -> set[tuple[str, str, str]]:
        edges: set[tuple[str, str, str]] = set()
        for d in m.derivations:
            edges.add(("derivation", _rel_key(d.original_qname, pkgs), _rel_key(d.derived_qname, pkgs)))
        for rf in m.refines:
            edges.add(("refine", _rel_key(rf.source_qname or "", pkgs), _rel_key(rf.target_qname or "", pkgs)))
        for tr in m.traces:
            edges.add(("trace", _rel_key(tr.source_qname or "", pkgs), _rel_key(tr.target_qname or "", pkgs)))
        return edges

    old_rt = _collect_rt_edges(old_model, old_pkgs)
    new_rt = _collect_rt_edges(new_model, new_pkgs)
    for kind, src_e, dst_e in sorted(new_rt - old_rt):
        report.changes.append(
            DiffChange(
                "refine_trace",
                "ADDED",
                f"{src_e}->{dst_e}",
                f"Added #{kind} relationship: '{src_e}' -> '{dst_e}'.",
                after={"kind": kind, "source": src_e, "target": dst_e},
            )
        )
    for kind, src_e, dst_e in sorted(old_rt - new_rt):
        report.changes.append(
            DiffChange(
                "refine_trace",
                "REMOVED",
                f"{src_e}->{dst_e}",
                f"Removed #{kind} relationship: '{src_e}' -> '{dst_e}'.",
                before={"kind": kind, "source": src_e, "target": dst_e},
            )
        )

    return report


def diff_model_files(
    old_path: str | Path,
    new_path: str | Path,
    *,
    include_workspace_libraries: bool = True,
) -> SemanticDiffReport:
    """Load two `.sysml` files via `sysml-sdk`, close sessions deterministically, and compute 10-bucket diff."""
    with (
        load_sysml_model(old_path, include_workspace_libraries=include_workspace_libraries) as old_loaded,
        load_sysml_model(new_path, include_workspace_libraries=include_workspace_libraries) as new_loaded,
    ):
        return diff_loaded_models(old_loaded, new_loaded)
