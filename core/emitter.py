"""ModelHarness v2.1 — Layer 5 Multi-Projection SysML v2 Canonical Emitter (`MH-SYS-05`, `SE-7`).

Pure deterministic Python formatter (ZERO LLMs):
- Preserves 10/10 bit-for-bit identical golden SHA-256 output on legacy Pilot 1 & Pilot 2.
- Supports 3 pluggable view projections from one neutral `SemanticModelGraph`:
    1. `vanilla`: Pure unadorned OMG SysML v2.
    2. `metadata_tags`: Applies pack-configured `@ConceptTag` stereotypes + `#refine` / `#trace` + `@Rationale`.
    3. `semantic_dsl`: Emits OMG `Metaobjects::SemanticMetadata` `#domainKeyword` prefixes + `#refine` / `#trace`.
- Supports Shared Libraries `.zip` packaging (`SE-7`), federated `--partition-by owner` sharding,
  unmanaged Cameo AST slice re-injection (`--baseline`), and centralized `write_canonical_utf8_lf()`.
"""

from __future__ import annotations

import hashlib
import io
import re
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING

from core.pack_loader import PackRegistry, ProjectionMode
from core.parser_adapter import DEFAULT_LIBRARIES_DIR
from core.schemas import GraphEntity, SemanticModelGraph

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack


def _escape_str(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ")


def _escape_doc(text: str) -> str:
    return text.replace("*/", "* /").replace("\r", " ").replace("\n", " ").strip()


def _fmt_num(val: float) -> str:
    if float(val).is_integer():
        return str(int(val))
    return f"{val:g}"


def write_canonical_utf8_lf(path: str | Path, content: str) -> Path:
    """Centralized deterministic LF UTF-8 writer ensuring on-disk bytes match `emit_and_hash` (`SA-5`)."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    out.write_text(normalized, encoding="utf-8", newline="\n")
    return out


def build_shared_libraries_zip(
    pack: GovernancePack | None = None,
    *,
    libraries_dir: Path = DEFAULT_LIBRARIES_DIR,
) -> bytes:
    """Build a 1-time importable `.zip` archive of shared SysML v2 libraries (`SE-7`)."""
    lib_files = list(pack.all_library_files) if pack is not None else [
        libraries_dir / "AvionicsLibrary.sysml",
        libraries_dir / "TraceabilityLibrary.sysml",
    ]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for lp in lib_files:
            if lp.is_file():
                txt = lp.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
                zf.writestr(lp.name, txt)
    return buf.getvalue()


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
    for em in ent.extra_metrics:
        unit_part = f" [{em.unit}]" if em.unit else ""
        lines.append(f"{indent}attribute :>> {em.attr_name} = {_fmt_num(em.value)}{unit_part};")
    return lines


def _resolve_value_type(metric: str, pack: GovernancePack | None) -> str:
    if pack is not None and metric in pack.metric_by_id:
        return pack.metric_by_id[metric].sysml_value_type
    if metric == "latency":
        return "DurationValue"
    if metric == "mass":
        return "MassValue"
    if metric == "power":
        return "PowerValue"
    if metric == "temperature":
        return "ThermodynamicTemperatureValue"
    if metric == "availability":
        return "ScalarQuantityValue"
    if metric == "data_rate":
        return "TransferRateValue"
    return "ScalarQuantityValue"


def _indent_slice(raw_sysml: str, target_indent: str) -> list[str]:
    raw_lines = [ln for ln in raw_sysml.replace("\r\n", "\n").splitlines() if ln.strip() != "" or True]
    while raw_lines and not raw_lines[0].strip():
        raw_lines.pop(0)
    while raw_lines and not raw_lines[-1].strip():
        raw_lines.pop()
    if not raw_lines:
        return []
    non_empty_indents = [len(ln) - len(ln.lstrip(" ")) for ln in raw_lines if ln.strip()]
    min_indent = min(non_empty_indents) if non_empty_indents else 0
    return [
        (f"{target_indent}{ln[min_indent:]}" if ln.strip() else "")
        for ln in raw_lines
    ]


def emit_sysml(
    graph: SemanticModelGraph,
    *,
    bundle_libraries: bool = False,
    libraries_dir: Path = DEFAULT_LIBRARIES_DIR,
    pack: GovernancePack | None = None,
    projection_mode: ProjectionMode | None = None,
) -> str:
    """Emit canonical, deterministic OMG SysML v2 textual syntax from a SemanticModelGraph."""
    active_pack = pack
    if active_pack is None and graph.pack_id and graph.pack_id != "ears_incose_default":
        active_pack = PackRegistry.load(graph.pack_id)

    eff_mode: ProjectionMode = (
        projection_mode
        if projection_mode is not None
        else (active_pack.ontology.projection_mode if active_pack is not None else "vanilla")
    )
    concept_tags = active_pack.ontology.concept_tags if (active_pack and eff_mode == "metadata_tags") else {}
    sem_keywords = active_pack.ontology.semantic_keywords if (active_pack and eff_mode == "semantic_dsl") else {}

    lib_packages = (
        list(active_pack.ontology.library_packages)
        if active_pack is not None
        else ["AvionicsLibrary", "TraceabilityLibrary"]
    )
    has_profile_connections = "ConceptProfileLibrary" in lib_packages or bool(
        active_pack and any((p.read_text(encoding="utf-8").find("<refine>") >= 0) for p in active_pack.extra_library_files)
    )

    sections: list[str] = []
    if bundle_libraries:
        if active_pack is not None:
            for lib_path in active_pack.all_library_files:
                if lib_path.exists():
                    sections.append(lib_path.read_text(encoding="utf-8").strip())
        else:
            for lib_name in ("AvionicsLibrary.sysml", "TraceabilityLibrary.sysml"):
                lib_path = libraries_dir / lib_name
                if lib_path.exists():
                    sections.append(lib_path.read_text(encoding="utf-8").strip())

    # Unmanaged root-level packages preserved outside main package (`--baseline`)
    root_slices = [s for s in graph.unmanaged_slices if s.owner_package == "__root__"]

    lines: list[str] = []
    lines.append(f"package {graph.package_name} {{")
    lines.append(
        f"    doc /* Deterministically compiled by ModelHarness v2 (SoI: {graph.soi_def_name}, "
        f"Approver: {_escape_doc(graph.reviewer_id)}). */"
    )
    lines.append("")
    lines.append("    private import ScalarValues::*;")
    if any(c.metric in ("availability",) for c in graph.constraints):
        lines.append("    private import Quantities::*;")
    lines.append("    private import RequirementDerivation::*;")
    for lpkg in lib_packages:
        lines.append(f"    private import {lpkg}::*;")
    lines.append("")

    def _tag_line(key: str, indent: str) -> list[str]:
        tag = concept_tags.get(key)
        return [f"{indent}@{tag};"] if tag else []

    def _kw_prefix(key: str) -> str:
        kw = sem_keywords.get(key)
        return f"#{kw} " if kw else ""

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
        if req.rationale_note and has_profile_connections:
            lines.append("            @Rationale {")
            lines.append(f'                text = "{_escape_str(req.rationale_note)}";')
            lines.append("            }")
        if (req.category or req.populated_slots) and has_profile_connections and eff_mode != "vanilla":
            slot_names = ",".join(sid for sid, _ in req.populated_slots)
            lines.append("            @RequirementMeta {")
            lines.append(f'                category = "{_escape_str(req.category)}";')
            lines.append(f'                spec_level = "{_escape_str(req.spec_level)}";')
            lines.append('                doc_section = "";')
            lines.append(f'                populated_slots = "{_escape_str(slot_names)}";')
            lines.append("            }")
        lines.append("        }")
    if graph.derivations:
        lines.append("")
        for drv in graph.derivations:
            lines.append("        #derivation connection {")
            lines.append(f"            end #original ::> {drv.parent_usage};")
            lines.append(f"            end #derive ::> {drv.child_usage};")
            lines.append("        }")

    trace_edges = [e for e in graph.semantic_edges if e.edge_kind == "trace"]
    if trace_edges and has_profile_connections:
        lines.append("")
        for te in trace_edges:
            lines.append(f"        #trace connection connect {te.source_ref} to {te.target_ref};")

    for sl in [s for s in graph.unmanaged_slices if s.owner_package == "Requirements"]:
        lines.append("")
        lines.extend(_indent_slice(sl.raw_sysml, "        "))
    lines.append("    }")
    lines.append("")

    # ------------------------------------------------------------------
    # 2. Logical Package (Genuine items, states, actions ONLY)
    # ------------------------------------------------------------------
    lines.append("    package Logical {")
    sig_kw = _kw_prefix("signal_item")
    for item in graph.items:
        sig_tags = _tag_line("signal_item", "            ")
        super_part = f" :> {item.supertype}" if item.supertype else ""
        if sig_tags:
            lines.append(f"        {sig_kw}item def {item.name}{super_part} {{")
            lines.extend(sig_tags)
            lines.append("        }")
        else:
            lines.append(f"        {sig_kw}item def {item.name}{super_part};")
    if graph.items and (graph.logical_states or graph.logical_actions):
        lines.append("")

    for st in graph.logical_states:
        lines.append(f"        state def {st.def_name} {{")
        lines.extend(_tag_line("operational_state", "            "))
        for sub in st.states:
            lines.append(f"            state {sub};")
        lines.append("        }")

    for act in graph.logical_actions:
        act_tags = _tag_line("function_action", "            ")
        if act_tags:
            lines.append(f"        action def {act.def_name} {{")
            lines.extend(act_tags)
            lines.append("        }")
        else:
            lines.append(f"        action def {act.def_name};")

    if graph.logical_states or graph.logical_actions:
        lines.append("")
        lines.append(f"        part {graph.logical_container_name} {{")
        st_kw = _kw_prefix("operational_state")
        fn_kw = _kw_prefix("function_action")
        for st in graph.logical_states:
            lines.append(f"            {st_kw}exhibit state {st.usage_name} : {st.def_name};")
        for act in graph.logical_actions:
            lines.append(f"            {fn_kw}perform action {act.usage_name} : {act.def_name};")
        lines.append("        }")

    for sl in [s for s in graph.unmanaged_slices if s.owner_package == "Logical"]:
        lines.append("")
        lines.extend(_indent_slice(sl.raw_sysml, "        "))
    lines.append("    }")
    lines.append("")

    # ------------------------------------------------------------------
    # 3. Physical Package
    # ------------------------------------------------------------------
    lines.append("    package Physical {")
    lines.append("        private import Logical::*;")
    lines.append("")

    for pdef in graph.port_defs:
        if pdef.supertype:
            lines.append(f"        port def {pdef.name} :> {pdef.supertype} {{")
        else:
            lines.append(f"        port def {pdef.name} {{")
        lines.extend(_tag_line("interface_port", "            "))
        lines.append(f"            out item {pdef.item_name} : {pdef.item_type};")
        lines.append("        }")
    if graph.port_defs:
        lines.append("")

    ports_by_def: dict[str, list[tuple[str, str, bool]]] = {}
    for pp in graph.part_ports:
        ports_by_def.setdefault(pp.owner_def, []).append((pp.port_name, pp.port_def, pp.is_conjugated))
    for k in ports_by_def:
        ports_by_def[k].sort()

    hosted_children: dict[str, list[GraphEntity]] = {}
    top_internal_parts: list[GraphEntity] = []
    for ent in graph.physical_parts:
        if ent.parent_entity:
            hosted_children.setdefault(ent.parent_entity, []).append(ent)
        else:
            top_internal_parts.append(ent)

    emitted_defs: dict[str, tuple[str, str | None, bool]] = {}
    for ext in graph.context_actors:
        emitted_defs[ext.def_name] = (ext.library_type, None, True)
    for ent in graph.physical_parts:
        if ent.def_name not in emitted_defs:
            emitted_defs[ent.def_name] = (
                ent.library_type,
                ent.canonical_id if ent.canonical_id in hosted_children else None,
                False,
            )

    part_kw = _kw_prefix("internal_part")
    for def_name in sorted(emitted_defs):
        lib_type, host_cid, is_ext_def = emitted_defs[def_name]
        def_ports = ports_by_def.get(def_name, [])
        children = sorted(hosted_children.get(host_cid, []), key=lambda c: c.usage_name) if host_cid else []
        def_tags = _tag_line("external_actor" if is_ext_def else "internal_part", "            ")

        if not def_ports and not children and not def_tags:
            lines.append(f"        part def {def_name} :> {lib_type};")
        else:
            lines.append(f"        part def {def_name} :> {lib_type} {{")
            lines.extend(def_tags)
            for pname, pdef_name, is_conj in def_ports:
                tilde = "~" if is_conj else ""
                lines.append(f"            port {pname} : {tilde}{pdef_name};")
            for child in children:
                c_kw = part_kw if child.library_type != "ExternalActor" else ""
                attr_lines = _emit_entity_attributes(child, "                ")
                if attr_lines:
                    lines.append(f"            {c_kw}part {child.usage_name} : {child.def_name} {{")
                    lines.extend(attr_lines)
                    lines.append("            }")
                else:
                    lines.append(f"            {c_kw}part {child.usage_name} : {child.def_name};")
            lines.append("        }")
    lines.append("")

    emitted_cdefs: dict[str, tuple[str, str]] = {}
    for con in graph.constraints:
        if con.def_name not in emitted_cdefs:
            val_type = _resolve_value_type(con.metric, active_pack)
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
    lines.extend(_tag_line("system_of_interest", "            "))
    for pname, pdef_name, is_conj in ports_by_def.get(graph.soi_def_name, []):
        tilde = "~" if is_conj else ""
        lines.append(f"            port {pname} : {tilde}{pdef_name};")

    for ent in sorted(top_internal_parts, key=lambda e: e.usage_name):
        attr_lines = _emit_entity_attributes(ent, "                ")
        if attr_lines:
            lines.append(f"            {part_kw}part {ent.usage_name} : {ent.def_name} {{")
            lines.extend(attr_lines)
            lines.append("            }")
        else:
            lines.append(f"            {part_kw}part {ent.usage_name} : {ent.def_name};")

    if graph.bindings:
        lines.append("")
        for b in graph.bindings:
            lines.append(f"            bind {b.soi_port} = {b.internal_part_path}.{b.internal_port};")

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

    con_kw = _kw_prefix("constraint_budget")
    if graph.constraints:
        lines.append("")
        for con in graph.constraints:
            conservation = (
                active_pack.hierarchy.conservation_laws.get(con.metric, "additive")
                if active_pack is not None
                else "additive"
            )
            if len(con.path_expr_parts) == 1:
                rhs_expr = con.path_expr_parts[0]
            elif conservation == "probabilistic_product":
                rhs_expr = " * ".join(con.path_expr_parts)
            elif conservation in ("worst_case_min", "worst_case_max"):
                rhs_expr = con.path_expr_parts[0]
            else:
                rhs_expr = " + ".join(con.path_expr_parts)

            lines.append(f"            {con_kw}assert constraint {con.usage_name} : {con.def_name} {{")
            lines.extend(_tag_line("constraint_budget", "                "))
            if con.source_req_id:
                lines.append("                @TracedTo {")
                lines.append(f'                    req_id = "{_escape_str(con.source_req_id)}";')
                lines.append(f'                    flow_id = "{_escape_str(con.target_flow_id or "")}";')
                lines.append("                }")
            lines.append(f"                in actualValue = {rhs_expr};")
            lines.append(f"                in maxValue = {_fmt_num(con.limit_value)} [{con.limit_unit}];")
            lines.append("            }")

    lines.append("        }")
    lines.append("")

    # System Context Assembly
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

    refine_edges = [e for e in graph.semantic_edges if e.edge_kind == "refine"]
    if refine_edges and has_profile_connections:
        lines.append("")
        for re_edge in refine_edges:
            lines.append(f"            #refine connection connect {re_edge.source_ref} to {re_edge.target_ref};")

    lines.append("        }")

    for sl in [s for s in graph.unmanaged_slices if s.owner_package == "Physical"]:
        lines.append("")
        lines.extend(_indent_slice(sl.raw_sysml, "        "))
    lines.append("    }")
    lines.append("")

    # ------------------------------------------------------------------
    # 4. Verification Package
    # ------------------------------------------------------------------
    lines.append("    package Verification {")
    for ver in graph.verifications:
        lines.append(f"        verification def {ver.def_name} {{")
        lines.extend(_tag_line("verification_case", "            "))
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

    for sl in [s for s in graph.unmanaged_slices if s.owner_package == "Verification"]:
        lines.append("")
        lines.extend(_indent_slice(sl.raw_sysml, "        "))
    lines.append("    }")

    # Preserved unmanaged subpackages/comments inside main root package (`UserExtensions`, etc.)
    for sl in [s for s in graph.unmanaged_slices if s.owner_package == "__top_package__"]:
        lines.append("")
        lines.extend(_indent_slice(sl.raw_sysml, "    "))

    lines.append("}")

    sections.append("\n".join(lines))
    for rsl in root_slices:
        sections.append("\n".join(_indent_slice(rsl.raw_sysml, "")))

    return "\n\n".join(sections) + "\n"


def emit_and_hash(
    graph: SemanticModelGraph,
    *,
    bundle_libraries: bool = False,
    libraries_dir: Path = DEFAULT_LIBRARIES_DIR,
    pack: GovernancePack | None = None,
    projection_mode: ProjectionMode | None = None,
) -> tuple[str, str]:
    """Emit canonical `.sysml` text and return `(sysml_text, sha256_hex)`."""
    text = emit_sysml(
        graph,
        bundle_libraries=bundle_libraries,
        libraries_dir=libraries_dir,
        pack=pack,
        projection_mode=projection_mode,
    )
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return text, digest


def emit_partitioned_packages(
    graph: SemanticModelGraph,
    *,
    pack: GovernancePack | None = None,
    projection_mode: ProjectionMode | None = None,
) -> dict[str, str]:
    """Shard a `SemanticModelGraph` by requirement `owner` into federated SysML v2 files (`MH-SYS-05`)."""
    owners = sorted({r.owner.strip() or "System" for r in graph.requirements})
    if len(owners) <= 1:
        text = emit_sysml(graph, bundle_libraries=False, pack=pack, projection_mode=projection_mode)
        return {f"{graph.package_name}.sysml": text}

    files: dict[str, str] = {}
    # 1. SharedInterfaces.sysml
    shared_lines = [
        f"package {graph.package_name}_SharedInterfaces {{",
        "    private import ScalarValues::*;",
    ]
    lib_pkgs = (
        list(pack.ontology.library_packages)
        if pack is not None
        else ["AvionicsLibrary", "TraceabilityLibrary"]
    )
    for lpkg in lib_pkgs:
        shared_lines.append(f"    private import {lpkg}::*;")
    shared_lines.append("")
    for item in graph.items:
        sup = f" :> {item.supertype}" if item.supertype else ""
        shared_lines.append(f"    item def {item.name}{sup};")
    for pdef in graph.port_defs:
        sup = f" :> {pdef.supertype}" if pdef.supertype else ""
        shared_lines.append(f"    port def {pdef.name}{sup} {{")
        shared_lines.append(f"        out item {pdef.item_name} : {pdef.item_type};")
        shared_lines.append("    }")
    shared_lines.append("}")
    files["SharedInterfaces.sysml"] = "\n".join(shared_lines) + "\n"

    # 2. Per-Owner Subsystem Packages
    for owner in owners:
        safe_owner = re.sub(r"[^A-Za-z0-9_]", "_", owner).strip("_") or "Core"
        owner_reqs = tuple(r for r in graph.requirements if (r.owner.strip() or "System") == owner)
        owner_req_ids = {r.req_id for r in owner_reqs}
        owner_req_usages = {r.usage_name for r in owner_reqs}

        sub_graph = graph.model_copy(
            update={
                "package_name": f"{graph.package_name}_{safe_owner}",
                "requirements": owner_reqs,
                "derivations": tuple(
                    d for d in graph.derivations
                    if d.parent_usage in owner_req_usages and d.child_usage in owner_req_usages
                ),
                "satisfies": tuple(s for s in graph.satisfies if s.req_usage_name in owner_req_usages),
                "verifications": tuple(v for v in graph.verifications if v.req_usage_name in owner_req_usages),
                "constraints": tuple(c for c in graph.constraints if c.source_req_id in owner_req_ids),
                "semantic_edges": tuple(e for e in graph.semantic_edges if e.req_id in owner_req_ids),
            }
        )
        files[f"Subsystem_{safe_owner}.sysml"] = emit_sysml(
            sub_graph,
            bundle_libraries=False,
            pack=pack,
            projection_mode=projection_mode,
        )
    return files
