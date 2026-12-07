"""ModelHarness v2 — Layer 5 Deterministic SysML v2 Canonical Emitter.

Pure deterministic Python formatter (ZERO LLMs).
- All SysML v2 syntax templates are centralized here matching the exact verified
  OMG SysML v2 dialect from Sprint 1's Golden Pilots.
- Lexicographically sorted emission ensures 10/10 bit-for-bit identical SHA-256 output.
- Supports two output modes:
    1. Standard modular output (`bundle_libraries=False`) importing `AvionicsLibrary` & `TraceabilityLibrary`.
    2. Single-file self-contained `--bundle` export (`bundle_libraries=True`) for 1-click CATIA Magic import.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from core.parser_adapter import DEFAULT_LIBRARIES_DIR
from core.schemas import GraphEntity, SemanticModelGraph


def _escape_str(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ")


def _escape_doc(text: str) -> str:
    return text.replace("*/", "* /").replace("\r", " ").replace("\n", " ").strip()


def _fmt_num(val: float) -> str:
    if float(val).is_integer():
        return str(int(val))
    return f"{val:g}"


def _emit_entity_attributes(ent: GraphEntity, indent: str) -> list[str]:
    lines: list[str] = []
    if ent.switch_id is not None:
        lines.append(f'{indent}attribute :>> switchId = "{_escape_str(ent.switch_id)}";')
    if ent.channel_a is not None:
        lines.append(f"{indent}attribute :>> ChannelA = {'true' if ent.channel_a else 'false'};")
    if ent.channel_b is not None:
        lines.append(f"{indent}attribute :>> ChannelB = {'true' if ent.channel_b else 'false'};")
    if ent.processing_latency_ms is not None:
        lines.append(f"{indent}attribute :>> processingLatency = {_fmt_num(ent.processing_latency_ms)} [ms];")
    if ent.mass_kg is not None:
        lines.append(f"{indent}attribute :>> mass = {_fmt_num(ent.mass_kg)} [kg];")
    if ent.power_draw_w is not None:
        lines.append(f"{indent}attribute :>> powerDraw = {_fmt_num(ent.power_draw_w)} [W];")
    return lines


def emit_sysml(
    graph: SemanticModelGraph,
    *,
    bundle_libraries: bool = False,
    libraries_dir: Path = DEFAULT_LIBRARIES_DIR,
) -> str:
    """Emit canonical, deterministic OMG SysML v2 textual syntax from a SemanticModelGraph."""
    sections: list[str] = []

    if bundle_libraries:
        for lib_name in ("AvionicsLibrary.sysml", "TraceabilityLibrary.sysml"):
            lib_path = libraries_dir / lib_name
            if lib_path.exists():
                sections.append(lib_path.read_text(encoding="utf-8").strip())

    lines: list[str] = []
    lines.append(f"package {graph.package_name} {{")
    lines.append(
        f"    doc /* Deterministically compiled by ModelHarness v2 (SoI: {graph.soi_def_name}, "
        f"Approver: {_escape_doc(graph.reviewer_id)}). */"
    )
    lines.append("")
    lines.append("    private import ScalarValues::*;")
    lines.append("    private import RequirementDerivation::*;")
    lines.append("    private import AvionicsLibrary::*;")
    lines.append("    private import TraceabilityLibrary::*;")
    lines.append("")

    # ------------------------------------------------------------------
    # 1. Requirements Package
    # ------------------------------------------------------------------
    lines.append("    package Requirements {")
    for req in graph.requirements:
        lines.append(f"        requirement def {req.def_name} {{")
        lines.append(f"            doc /* {_escape_doc(req.doc_text)} */")
        lines.append("        }")
    if graph.requirements:
        lines.append("")
    for req in graph.requirements:
        p = req.provenance
        lines.append(f"        requirement <'{req.req_id}'> {req.usage_name} : {req.def_name} {{")
        lines.append("            @Provenance {")
        lines.append(f'                req_id = "{_escape_str(p.req_id)}";')
        lines.append(f'                req_version = "{_escape_str(p.req_version)}";')
        lines.append(f'                source_text_hash = "{_escape_str(p.source_text_hash)}";')
        lines.append(f'                rule_id = "{_escape_str(p.rule_id)}";')
        lines.append(f'                approver_id = "{_escape_str(p.approver_id)}";')
        lines.append(f'                approval_timestamp = "{_escape_str(p.approval_timestamp)}";')
        lines.append(f'                rationale = "{_escape_str(p.rationale)}";')
        lines.append("            }")
        lines.append("        }")
    if graph.derivations:
        lines.append("")
        for drv in graph.derivations:
            lines.append("        #derivation connection {")
            lines.append(f"            end #original ::> {drv.parent_usage};")
            lines.append(f"            end #derive ::> {drv.child_usage};")
            lines.append("        }")
    lines.append("    }")
    lines.append("")

    # ------------------------------------------------------------------
    # 2. Logical Package (Genuine items, states, actions ONLY — zero fake mirror boxes)
    # ------------------------------------------------------------------
    lines.append("    package Logical {")
    for item in graph.items:
        if item.supertype:
            lines.append(f"        item def {item.name} :> {item.supertype};")
        else:
            lines.append(f"        item def {item.name};")
    if graph.items and (graph.logical_states or graph.logical_actions):
        lines.append("")

    for st in graph.logical_states:
        lines.append(f"        state def {st.def_name} {{")
        for sub in st.states:
            lines.append(f"            state {sub};")
        lines.append("        }")

    for act in graph.logical_actions:
        lines.append(f"        action def {act.def_name};")

    if graph.logical_states or graph.logical_actions:
        lines.append("")
        lines.append(f"        part {graph.logical_container_name} {{")
        for st in graph.logical_states:
            lines.append(f"            exhibit state {st.usage_name} : {st.def_name};")
        for act in graph.logical_actions:
            lines.append(f"            perform action {act.usage_name} : {act.def_name};")
        lines.append("        }")
    lines.append("    }")
    lines.append("")

    # ------------------------------------------------------------------
    # 3. Physical Package
    # ------------------------------------------------------------------
    lines.append("    package Physical {")
    lines.append("        private import Logical::*;")
    lines.append("")

    # Port definitions
    for pdef in graph.port_defs:
        if pdef.supertype:
            lines.append(f"        port def {pdef.name} :> {pdef.supertype} {{")
        else:
            lines.append(f"        port def {pdef.name} {{")
        lines.append(f"            out item {pdef.item_name} : {pdef.item_type};")
        lines.append("        }")
    if graph.port_defs:
        lines.append("")

    # Group ports by owning definition
    ports_by_def: dict[str, list[tuple[str, str, bool]]] = {}
    for pp in graph.part_ports:
        ports_by_def.setdefault(pp.owner_def, []).append((pp.port_name, pp.port_def, pp.is_conjugated))
    for k in ports_by_def:
        ports_by_def[k].sort()

    # Group hosted sub-parts by parent canonical_id
    hosted_children: dict[str, list[GraphEntity]] = {}
    top_internal_parts: list[GraphEntity] = []
    for ent in graph.physical_parts:
        if ent.parent_entity:
            hosted_children.setdefault(ent.parent_entity, []).append(ent)
        else:
            top_internal_parts.append(ent)

    # Deduplicated part definitions (external actors + physical parts)
    emitted_defs: dict[str, tuple[str, str | None]] = {}  # def_name -> (library_type, parent_cid_owner_for_hosted)
    for ext in graph.context_actors:
        emitted_defs[ext.def_name] = (ext.library_type, None)
    for ent in graph.physical_parts:
        if ent.def_name not in emitted_defs:
            emitted_defs[ent.def_name] = (ent.library_type, ent.canonical_id if ent.canonical_id in hosted_children else None)

    for def_name in sorted(emitted_defs):
        lib_type, host_cid = emitted_defs[def_name]
        def_ports = ports_by_def.get(def_name, [])
        children = sorted(hosted_children.get(host_cid, []), key=lambda c: c.usage_name) if host_cid else []

        if not def_ports and not children:
            lines.append(f"        part def {def_name} :> {lib_type};")
        else:
            lines.append(f"        part def {def_name} :> {lib_type} {{")
            for pname, pdef_name, is_conj in def_ports:
                tilde = "~" if is_conj else ""
                lines.append(f"            port {pname} : {tilde}{pdef_name};")
            for child in children:
                attr_lines = _emit_entity_attributes(child, "                ")
                if attr_lines:
                    lines.append(f"            part {child.usage_name} : {child.def_name} {{")
                    lines.extend(attr_lines)
                    lines.append("            }")
                else:
                    lines.append(f"            part {child.usage_name} : {child.def_name};")
            lines.append("        }")
    lines.append("")

    # Bound constraint definitions (deduplicated by def_name)
    emitted_cdefs: dict[str, tuple[str, str]] = {}
    for con in graph.constraints:
        if con.def_name not in emitted_cdefs:
            val_type = (
                "DurationValue"
                if con.metric == "latency"
                else ("MassValue" if con.metric == "mass" else "PowerValue")
            )
            emitted_cdefs[con.def_name] = (val_type, con.operator)

    for cdef_name in sorted(emitted_cdefs):
        val_type, op = emitted_cdefs[cdef_name]
        lines.append(f"        constraint def {cdef_name} {{")
        lines.append(f"            in actualValue : {val_type};")
        lines.append(f"            in maxValue : {val_type};")
        lines.append(f"            actualValue {op} maxValue")
        lines.append("        }")
    if emitted_cdefs:
        lines.append("")

    # System-of-Interest definition
    lines.append(f"        part def {graph.soi_def_name} :> SystemOfInterest {{")
    for pname, pdef_name, is_conj in ports_by_def.get(graph.soi_def_name, []):
        tilde = "~" if is_conj else ""
        lines.append(f"            port {pname} : {tilde}{pdef_name};")

    for ent in sorted(top_internal_parts, key=lambda e: e.usage_name):
        attr_lines = _emit_entity_attributes(ent, "                ")
        if attr_lines:
            lines.append(f"            part {ent.usage_name} : {ent.def_name} {{")
            lines.extend(attr_lines)
            lines.append("            }")
        else:
            lines.append(f"            part {ent.usage_name} : {ent.def_name};")

    # Boundary port bindings inside SoI
    if graph.bindings:
        lines.append("")
        for b in graph.bindings:
            lines.append(f"            bind {b.soi_port} = {b.internal_part_path}.{b.internal_port};")

    # Internal SoI connections & flows
    soi_conns = [c for c in graph.connections if c.scope == "soi"]
    if soi_conns:
        lines.append("")
        for c in soi_conns:
            lines.append(f"            connect {c.source_path} to {c.target_path};")

    soi_flows = [f for f in graph.flows if f.scope == "soi"]
    if soi_flows:
        lines.append("")
        for fl in soi_flows:
            has_body = fl.dal is not None or bool(fl.source_req_id)
            if has_body:
                lines.append(f"            flow {fl.flow_name} of {fl.payload} from {fl.source_path} to {fl.target_path} {{")
                if fl.dal is not None:
                    lines.append("                @FlowAssurance {")
                    lines.append(f'                    dal = "{fl.dal}";')
                    lines.append(f"                    ChannelA = {'true' if fl.channel_a else 'false'};")
                    lines.append(f"                    ChannelB = {'true' if fl.channel_b else 'false'};")
                    lines.append(f'                    switchA = "{_escape_str(fl.switch_a or "")}";')
                    lines.append(f'                    switchB = "{_escape_str(fl.switch_b or "")}";')
                    lines.append("                }")
                if fl.source_req_id:
                    lines.append("                @TracedTo {")
                    lines.append(f'                    req_id = "{_escape_str(fl.source_req_id)}";')
                    lines.append(f'                    flow_id = "{_escape_str(fl.logical_flow_id or fl.flow_name)}";')
                    lines.append("                }")
                lines.append("            }")
            else:
                lines.append(f"            flow {fl.flow_name} of {fl.payload} from {fl.source_path} to {fl.target_path};")

    # Bound quantitative constraints inside SoI
    if graph.constraints:
        lines.append("")
        for con in graph.constraints:
            sum_expr = " + ".join(con.path_expr_parts)
            lines.append(f"            assert constraint {con.usage_name} : {con.def_name} {{")
            if con.source_req_id:
                lines.append("                @TracedTo {")
                lines.append(f'                    req_id = "{_escape_str(con.source_req_id)}";')
                lines.append(f'                    flow_id = "{_escape_str(con.target_flow_id or "")}";')
                lines.append("                }")
            lines.append(f"                in actualValue = {sum_expr};")
            lines.append(f"                in maxValue = {_fmt_num(con.limit_value)} [{con.limit_unit}];")
            lines.append("            }")

    lines.append("        }")
    lines.append("")

    # System Context Assembly (External actors + SoI + Context flows + Allocations + Satisfy)
    lines.append(f"        part {graph.context_usage_name} {{")
    for ext in sorted(graph.context_actors, key=lambda e: e.usage_name):
        lines.append(f"            part {ext.usage_name} : {ext.def_name};")
    lines.append(f"            part {graph.soi_usage_name} : {graph.soi_def_name};")

    ctx_conns = [c for c in graph.connections if c.scope == "context"]
    ctx_flows = [f for f in graph.flows if f.scope == "context"]
    if ctx_conns or ctx_flows:
        lines.append("")
        for c in ctx_conns:
            lines.append(f"            connect {c.source_path} to {c.target_path};")
        for fl in ctx_flows:
            if fl.source_req_id:
                lines.append(f"            flow {fl.flow_name} of {fl.payload} from {fl.source_path} to {fl.target_path} {{")
                lines.append("                @TracedTo {")
                lines.append(f'                    req_id = "{_escape_str(fl.source_req_id)}";')
                lines.append(f'                    flow_id = "{_escape_str(fl.logical_flow_id or fl.flow_name)}";')
                lines.append("                }")
                lines.append("            }")
            else:
                lines.append(f"            flow {fl.flow_name} of {fl.payload} from {fl.source_path} to {fl.target_path};")

    if graph.allocations:
        lines.append("")
        for al in graph.allocations:
            if al.source_req_id:
                lines.append(f"            allocate {al.logical_member} to {al.physical_target_path} {{")
                lines.append("                @TracedTo {")
                lines.append(f'                    req_id = "{_escape_str(al.source_req_id)}";')
                lines.append('                    flow_id = "";')
                lines.append("                }")
                lines.append("            }")
            else:
                lines.append(f"            allocate {al.logical_member} to {al.physical_target_path};")

    if graph.satisfies:
        lines.append("")
        for sat in graph.satisfies:
            lines.append(f"            satisfy Requirements::{sat.req_usage_name} by {sat.satisfying_path};")

    lines.append("        }")
    lines.append("    }")
    lines.append("")

    # ------------------------------------------------------------------
    # 4. Verification Package
    # ------------------------------------------------------------------
    lines.append("    package Verification {")
    for ver in graph.verifications:
        lines.append(f"        verification def {ver.def_name} {{")
        lines.append("            @VerificationSpec {")
        lines.append(f'                method = "{ver.method}";')
        lines.append(f'                dal = "{ver.dal}";')
        lines.append("            }")
        lines.append("            objective {")
        lines.append(f"                verify Requirements::{ver.req_usage_name};")
        lines.append("            }")
        lines.append("        }")
    if graph.verifications:
        lines.append("")
        for ver in graph.verifications:
            lines.append(f"        verification {ver.usage_name} : {ver.def_name};")
    lines.append("    }")
    lines.append("}")

    sections.append("\n".join(lines))
    return "\n\n".join(sections) + "\n"


def emit_and_hash(
    graph: SemanticModelGraph,
    *,
    bundle_libraries: bool = False,
    libraries_dir: Path = DEFAULT_LIBRARIES_DIR,
) -> tuple[str, str]:
    """Emit canonical `.sysml` text and return `(sysml_text, sha256_hex)`."""
    text = emit_sysml(graph, bundle_libraries=bundle_libraries, libraries_dir=libraries_dir)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return text, digest
