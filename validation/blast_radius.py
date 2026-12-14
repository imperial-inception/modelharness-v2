"""ModelHarness v2.1 — Transitive Change Impact & Downstream V&V Re-Test Blast Radius (`MH-SYS-09`).

Uses pure Python stdlib (`collections.deque` BFS) over the validated `sysml-sdk` AST (`LoadedModel`)
to answer the Systems Engineer's Day-2 Configuration Control Board (CCB) question:
  "If requirement(s) X change or become SUSPECT, which downstream derived specifications,
   logical modes/functions, physical LRUs, ICD ports/flows, quantitative margins, and V&V
   verification test cases must be reviewed and re-executed?"
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from core.parser_adapter import LoadedModel, load_sysml_model
from validation.semantic_diff import SemanticDiffReport


@dataclass
class BlastRadiusReport:
    model_path: str
    seed_req_ids: list[str]
    impacted_requirements: list[str] = field(default_factory=list)
    impacted_parts: list[str] = field(default_factory=list)
    impacted_logical_elements: list[str] = field(default_factory=list)
    impacted_ports_and_flows: list[str] = field(default_factory=list)
    impacted_constraints: list[str] = field(default_factory=list)
    verification_cases_to_rerun: list[dict[str, str]] = field(default_factory=list)
    traversal_hops: list[dict[str, Any]] = field(default_factory=list)

    @property
    def total_impacted_items(self) -> int:
        return (
            len(self.impacted_requirements)
            + len(self.impacted_parts)
            + len(self.impacted_logical_elements)
            + len(self.impacted_ports_and_flows)
            + len(self.impacted_constraints)
            + len(self.verification_cases_to_rerun)
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_path": self.model_path,
            "seed_req_ids": self.seed_req_ids,
            "total_impacted_items": self.total_impacted_items,
            "impacted_requirements": self.impacted_requirements,
            "impacted_parts": self.impacted_parts,
            "impacted_logical_elements": self.impacted_logical_elements,
            "impacted_ports_and_flows": self.impacted_ports_and_flows,
            "impacted_constraints": self.impacted_constraints,
            "verification_cases_to_rerun": self.verification_cases_to_rerun,
            "traversal_hops": self.traversal_hops,
        }


def _short(qn: str | None) -> str:
    if not qn:
        return ""
    return qn.split(".")[-1].split("::")[-1]


def compute_blast_radius(
    loaded: LoadedModel,
    changed_req_ids: Sequence[str] | None = None,
    *,
    diff: SemanticDiffReport | None = None,
    max_depth: int = 8,
) -> BlastRadiusReport:
    """Run deterministic BFS from changed/suspect `req_id`s across the AST traceability graph (`MH-SYS-09`)."""
    seeds: list[str] = []
    for rid in changed_req_ids or ():
        r_clean = rid.strip()
        if r_clean and r_clean not in seeds:
            seeds.append(r_clean)

    if diff is not None:
        for ch in diff.changes:
            if ch.category == "requirements" and ch.element not in seeds:
                seeds.append(ch.element)
            elif ch.category in ("satisfy", "verify"):
                req_match = next(
                    (r.req_id for r in loaded.requirements if r.qualified_name.endswith(ch.element)),
                    None,
                )
                if req_match and req_match not in seeds:
                    seeds.append(req_match)

    # Directed engineering impact graph: node_key = "<kind>:<label>"
    adj: dict[str, list[tuple[str, str]]] = defaultdict(list)

    def _add_edge(src: str, edge_kind: str, dst: str) -> None:
        if src != dst and (edge_kind, dst) not in adj[src]:
            adj[src].append((edge_kind, dst))

    # 1. Requirement derivation & trace hierarchy (parent change -> child req impacted!)
    for drv in loaded.derivations:
        p_req = loaded.req_by_qname.get(drv.original_qname)
        c_req = loaded.req_by_qname.get(drv.derived_qname)
        if p_req and c_req:
            _add_edge(f"req:{p_req.req_id}", "derives_child_req", f"req:{c_req.req_id}")

    for tr in loaded.traces:
        c_req = loaded.req_by_qname.get(tr.source_qname or "")
        p_req = loaded.req_by_qname.get(tr.target_qname or "")
        if p_req and c_req:
            _add_edge(f"req:{p_req.req_id}", "traced_by_child_req", f"req:{c_req.req_id}")

    # 2. Requirement -> Satisfying Physical Subsystems / LRUs
    for sat in loaded.satisfies:
        req_obj = loaded.req_by_qname.get(sat.requirement_qname)
        part_short = _short(sat.satisfying_qname)
        if req_obj and part_short:
            _add_edge(f"req:{req_obj.req_id}", "satisfied_by_part", f"part:{part_short}")

    # 3. Requirement / Part -> Logical Functions & Modes (`allocate` & `#refine`)
    for rf in loaded.refines:
        if (rf.target_qname or "") in loaded.req_by_qname:
            req_obj = loaded.req_by_qname[rf.target_qname]  # type: ignore[index]
            other_short = _short(rf.source_qname) or (_short(rf.source_chain[-1]) if rf.source_chain else "")
        elif (rf.source_qname or "") in loaded.req_by_qname:
            req_obj = loaded.req_by_qname[rf.source_qname]  # type: ignore[index]
            other_short = _short(rf.target_qname) or (_short(rf.target_chain[-1]) if rf.target_chain else "")
        else:
            req_obj = None
            other_short = ""
        if req_obj and other_short:
            _add_edge(f"req:{req_obj.req_id}", "refined_by_element", f"logical:{other_short}")

    for al in loaded.allocations:
        log_short = _short(al.source_qname)
        part_short = _short(al.target_qname)
        tr_rid = str(al.metadata.get("TracedTo", {}).get("req_id", "")).strip()
        if tr_rid and log_short:
            _add_edge(f"req:{tr_rid}", "allocates_logical", f"logical:{log_short}")
        if log_short and part_short:
            _add_edge(f"logical:{log_short}", "allocated_to_part", f"part:{part_short}")
            _add_edge(f"part:{part_short}", "hosts_allocated_function", f"logical:{log_short}")

    # 4. Requirement / Part -> ICD Ports & Directed Flows
    for fl in loaded.flows:
        fl_name = fl.name or _short(fl.qualified_name)
        src_part = _short(fl.source_part_qname)
        dst_part = _short(fl.target_part_qname)
        src_port = _short(fl.source_port_qname)
        dst_port = _short(fl.target_port_qname)
        payload = ",".join(fl.payload_types) if fl.payload_types else "item"
        flow_label = f"{fl_name} ({src_part}.{src_port} -> {dst_part}.{dst_port} : {payload})"
        flow_node = f"flow:{flow_label}"

        tr_rid = str(fl.metadata.get("TracedTo", {}).get("req_id", "")).strip()
        if tr_rid:
            _add_edge(f"req:{tr_rid}", "governs_icd_flow", flow_node)
        if src_part:
            _add_edge(f"part:{src_part}", "sources_icd_flow", flow_node)
        if dst_part:
            _add_edge(f"flow:{flow_label}", "delivers_to_part", f"part:{dst_part}")

    # 5. Requirement / Part -> Quantitative Constraints & Budgets
    for bc in loaded.bound_constraints:
        c_label = f"{bc.name} ({bc.lhs_expr} {bc.operator or '<='} {bc.rhs_expr})"
        c_node = f"constraint:{c_label}"
        tr_rid = str(bc.metadata.get("TracedTo", {}).get("req_id", "")).strip()
        if tr_rid:
            _add_edge(f"req:{tr_rid}", "asserts_budget", c_node)
        for p in loaded.parts:
            if not p.is_definition and p.name and f"{p.name}." in bc.lhs_expr:
                _add_edge(f"part:{p.name}", "contributes_to_budget", c_node)

    # 6. Requirement -> V&V Verification Cases (`verify`)
    ver_meta_by_key: dict[str, dict[str, str]] = {}
    for ver in loaded.verifies:
        req_obj = loaded.req_by_qname.get(ver.requirement_qname)
        if req_obj is None:
            continue
        v_short = _short(ver.verifier_qname)
        v_key = f"verify:{v_short}:{req_obj.req_id}"
        _add_edge(f"req:{req_obj.req_id}", "requires_reverification", v_key)
        ver_meta_by_key[v_key] = {
            "verifier": v_short,
            "req_id": req_obj.req_id,
            "method": ver.method or "Unspecified",
            "dal": ver.dal or "Unspecified",
        }

    # Deterministic BFS (`collections.deque`)
    visited: set[str] = set()
    queue: deque[tuple[str, int]] = deque()
    for s_rid in seeds:
        start_node = f"req:{s_rid}"
        visited.add(start_node)
        queue.append((start_node, 0))

    impacted_reqs: set[str] = set(seeds)
    impacted_parts: set[str] = set()
    impacted_logical: set[str] = set()
    impacted_flows: set[str] = set()
    impacted_constraints: set[str] = set()
    impacted_verifies: dict[str, dict[str, str]] = {}
    hops: list[dict[str, Any]] = []

    while queue:
        cur_node, depth = queue.popleft()
        if depth >= max_depth:
            continue
        for edge_kind, nxt_node in sorted(adj.get(cur_node, ())):
            # Do not bounce endlessly across peer parts beyond depth 2 for focused blast radius
            if cur_node.startswith("flow:") and nxt_node.startswith("part:") and depth >= 2:
                continue
            hops.append(
                {
                    "from_node": cur_node,
                    "edge_kind": edge_kind,
                    "to_node": nxt_node,
                    "depth": depth + 1,
                }
            )
            kind, _, label = nxt_node.partition(":")
            if kind == "req":
                impacted_reqs.add(label)
            elif kind == "part":
                impacted_parts.add(label)
            elif kind == "logical":
                impacted_logical.add(label)
            elif kind == "flow":
                impacted_flows.add(label)
            elif kind == "constraint":
                impacted_constraints.add(label)
            elif kind == "verify" and nxt_node in ver_meta_by_key:
                meta = dict(ver_meta_by_key[nxt_node])
                meta["reason"] = (
                    "Direct change on verified requirement"
                    if meta["req_id"] in seeds
                    else f"Downstream derived impact from {seeds}"
                )
                impacted_verifies[nxt_node] = meta

            if nxt_node not in visited:
                visited.add(nxt_node)
                queue.append((nxt_node, depth + 1))

    return BlastRadiusReport(
        model_path=str(loaded.source_path),
        seed_req_ids=seeds,
        impacted_requirements=sorted(impacted_reqs),
        impacted_parts=sorted(impacted_parts),
        impacted_logical_elements=sorted(impacted_logical),
        impacted_ports_and_flows=sorted(impacted_flows),
        impacted_constraints=sorted(impacted_constraints),
        verification_cases_to_rerun=[impacted_verifies[k] for k in sorted(impacted_verifies)],
        traversal_hops=hops,
    )


def compute_blast_radius_for_file(
    model_path: str | Path,
    changed_req_ids: Sequence[str],
    *,
    include_workspace_libraries: bool = True,
) -> BlastRadiusReport:
    """Load `.sysml` inside a 16 MB worker thread, close session deterministically, and compute blast radius."""
    with load_sysml_model(model_path, include_workspace_libraries=include_workspace_libraries) as loaded:
        return compute_blast_radius(loaded, changed_req_ids)


def format_blast_radius_markdown(report: BlastRadiusReport) -> str:
    """Render a Systems Engineering CCB change-impact & V&V re-test summary in Markdown."""
    lines = [
        "# ModelHarness v2.1 — Change Impact & V&V Re-Test Blast Radius",
        "",
        f"- **Model:** `{report.model_path}`",
        f"- **Changed / Suspect Seed Requirements:** `{', '.join(report.seed_req_ids) or '(none)'}`",
        f"- **Total Impacted Engineering Artifacts:** **{report.total_impacted_items}**",
        "",
        f"## 1. Impacted Requirements ({len(report.impacted_requirements)})",
        *(f"- `{r}`" for r in report.impacted_requirements),
        "",
        f"## 2. Impacted Physical Subsystems & LRUs ({len(report.impacted_parts)})",
        *((f"- `{p}`" for p in report.impacted_parts) if report.impacted_parts else ["- *(none)*"]),
        "",
        f"## 3. Impacted Logical Functions & Modes ({len(report.impacted_logical_elements)})",
        *((f"- `{l}`" for l in report.impacted_logical_elements) if report.impacted_logical_elements else ["- *(none)*"]),
        "",
        f"## 4. Impacted ICD Ports & Directed Flows ({len(report.impacted_ports_and_flows)})",
        *((f"- `{f}`" for f in report.impacted_ports_and_flows) if report.impacted_ports_and_flows else ["- *(none)*"]),
        "",
        f"## 5. Impacted Quantitative Margin Constraints ({len(report.impacted_constraints)})",
        *((f"- `{c}`" for c in report.impacted_constraints) if report.impacted_constraints else ["- *(none)*"]),
        "",
        f"## 6. Downstream V&V Verification Cases Requiring Re-Execution ({len(report.verification_cases_to_rerun)})",
    ]
    if not report.verification_cases_to_rerun:
        lines.append("- *(none)*")
    else:
        for vc in report.verification_cases_to_rerun:
            lines.append(
                f"- **`{vc['verifier']}`** (`{vc['req_id']}`, Method: `{vc['method']}`, Tier: `{vc['dal']}`) — {vc['reason']}"
            )
    return "\n".join(lines)
