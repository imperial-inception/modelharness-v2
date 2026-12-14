"""ModelHarness v2.1 — Layer 3 Lossless & Idempotent Day-2 `--baseline` Merger (`MH-SYS-06`, `SA-5`).

Enables iterative Systems Engineering round-trips with CATIA Magic / Cameo 2026x:
1. Parses an existing `.sysml` baseline `B` (LF or Windows CRLF) via `sysml-sdk 0.3.1` inside a 16 MB worker thread.
2. Slices unmanaged user-authored Cameo packages, views, enums, and comments verbatim from raw UTF-8 bytes.
3. Rehydrates surviving baseline requirements, logical states/actions, physical LRUs, conjugated ports,
   flows, quantitative constraints, and V&V cases NOT targeted by delta `SignedBaseline` `D`.
4. Overlays delta `D`, rewrites SoI / logical container paths to match `B`, resolves cross-baseline
   parent derivations & `#trace` links, and enforces the **Merge Idempotency Law (`SA-5`)**:
       `SHA256(emit(merge(merge(B, D), D))) == SHA256(emit(merge(B, D)))`
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import TYPE_CHECKING

from core.assembler import (
    AssemblyResult,
    _safe_req_names,
    _to_camel,
    assemble_signed_baseline,
)
from core.pack_loader import PackRegistry
from core.parser_adapter import (
    LoadedModel,
    PartInfo,
    Quantity,
    compute_requirement_hash,
    extract_unmanaged_slices,
    load_sysml_model,
)
from core.schemas import (
    BoundaryRole,
    GraphAction,
    GraphAllocation,
    GraphBinding,
    GraphConnection,
    GraphConstraint,
    GraphDerivation,
    GraphEntity,
    GraphEntityMetric,
    GraphFlow,
    GraphItemDef,
    GraphMathRollup,
    GraphPortDef,
    GraphPortUsage,
    GraphProvenance,
    GraphRequirement,
    GraphSatisfy,
    GraphState,
    GraphVerification,
    SemanticEdgeSpec,
    SemanticModelGraph,
    SignedBaseline,
    UnmanagedAstSlice,
)
from pipeline.adt.engine import ADTEngine

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack

_STANDARD_ENTITY_ATTRS = frozenset(
    {"switchId", "ChannelA", "ChannelB", "processingLatency", "mass", "powerDraw"}
)

_IMPLICIT_METAMODEL_SUPERS = frozenset(
    {
        "Anything",
        "Object",
        "Item",
        "Part",
        "Port",
        "Occurrence",
        "Action",
        "StateAction",
        "Calculation",
        "ConstraintCheck",
        "Connection",
        "FlowConnection",
    }
)

_DIM_TO_METRIC: dict[str, str] = {
    "duration": "latency",
    "mass": "mass",
    "power": "power",
    "temperature": "temperature",
    "ratio": "availability",
    "data_rate": "data_rate",
    "frequency": "frequency",
}


def _short_chain(chain: tuple[str, ...]) -> str:
    return ".".join(seg.split("::")[-1] for seg in chain if seg)


def _rewrite_prefix(path: str, old_prefix: str, new_prefix: str) -> str:
    if not old_prefix or old_prefix == new_prefix:
        return path
    if path == old_prefix:
        return new_prefix
    if path.startswith(f"{old_prefix}."):
        return f"{new_prefix}.{path[len(old_prefix) + 1:]}"
    return path


def _infer_constraint_metric(cdef_name: str, rhs_q: Quantity | None, pack: GovernancePack | None) -> str:
    low = cdef_name.lower()
    if pack is not None:
        for mid in pack.metric_by_id:
            if low.startswith(mid.lower().replace("_", "")):
                return mid
    for prefix, metric in (
        ("latency", "latency"),
        ("mass", "mass"),
        ("power", "power"),
        ("temperature", "temperature"),
        ("availability", "availability"),
        ("datarate", "data_rate"),
        ("frequency", "frequency"),
    ):
        if low.startswith(prefix):
            return metric
    if rhs_q is not None and rhs_q.dimension in _DIM_TO_METRIC:
        return _DIM_TO_METRIC[rhs_q.dimension]
    return "latency"


def _build_part_satisfaction_paths(
    loaded: LoadedModel,
    soi_def_name: str,
    soi_usage_name: str,
    context_container_name: str,
) -> dict[str, str]:
    """Map every `PartUsage.qualified_name` in `loaded` to its dot-path relative to `context_container_name`."""
    usages_by_owner_def: dict[str, list[PartInfo]] = {}
    for p in loaded.parts:
        if not p.is_definition:
            owner_short = p.owner_qname.split("::")[-1]
            usages_by_owner_def.setdefault(owner_short, []).append(p)

    paths: dict[str, str] = {}
    # Direct context children (SoI usage + external actors)
    for p in usages_by_owner_def.get(context_container_name, []):
        paths[p.qualified_name] = p.name

    # Top-level internal parts inside SoI definition + 1-level hosted children (e.g. `ccr.gpm`)
    for top in usages_by_owner_def.get(soi_def_name, []):
        top_path = f"{soi_usage_name}.{top.name}"
        paths[top.qualified_name] = top_path
        top_def = top.type_names[0] if top.type_names else ""
        if top_def:
            for child in usages_by_owner_def.get(top_def, []):
                paths[child.qualified_name] = f"{top_path}.{child.name}"

    return paths


def _extract_part_metrics(
    part_usage: PartInfo,
) -> tuple[
    float | None,
    float | None,
    float | None,
    str | None,
    bool | None,
    bool | None,
    tuple[GraphEntityMetric, ...],
]:
    attrs = part_usage.attributes
    lat_ms: float | None = None
    mass_kg: float | None = None
    pwr_w: float | None = None
    sw_id: str | None = part_usage.switch_id
    ch_a: bool | None = attrs["ChannelA"] if isinstance(attrs.get("ChannelA"), bool) else None
    ch_b: bool | None = attrs["ChannelB"] if isinstance(attrs.get("ChannelB"), bool) else None
    extras: list[GraphEntityMetric] = []

    lat_val = attrs.get("processingLatency")
    if isinstance(lat_val, Quantity):
        lat_ms = round(lat_val.to_unit("ms").value, 9)
    elif isinstance(lat_val, (int, float)) and not isinstance(lat_val, bool):
        lat_ms = float(lat_val)

    mass_val = attrs.get("mass")
    if isinstance(mass_val, Quantity):
        mass_kg = round(mass_val.to_unit("kg").value, 9)
    elif isinstance(mass_val, (int, float)) and not isinstance(mass_val, bool):
        mass_kg = float(mass_val)

    pwr_val = attrs.get("powerDraw")
    if isinstance(pwr_val, Quantity):
        pwr_w = round(pwr_val.to_unit("W").value, 9)
    elif isinstance(pwr_val, (int, float)) and not isinstance(pwr_val, bool):
        pwr_w = float(pwr_val)

    for k in sorted(attrs):
        if k in _STANDARD_ENTITY_ATTRS:
            continue
        v = attrs[k]
        if isinstance(v, Quantity):
            extras.append(GraphEntityMetric(attr_name=k, value=float(v.value), unit=v.unit))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            extras.append(GraphEntityMetric(attr_name=k, value=float(v), unit=""))

    return lat_ms, mass_kg, pwr_w, sw_id, ch_a, ch_b, tuple(extras)


def _merge_entity(base_ent: GraphEntity, delta_ent: GraphEntity) -> GraphEntity:
    """Merge baseline and delta `GraphEntity` attributes with delta values taking precedence."""
    extra_map: dict[str, GraphEntityMetric] = {m.attr_name: m for m in base_ent.extra_metrics}
    for m in delta_ent.extra_metrics:
        extra_map[m.attr_name] = m

    return GraphEntity(
        canonical_id=base_ent.canonical_id,
        def_name=base_ent.def_name,
        usage_name=base_ent.usage_name,
        role=delta_ent.role if delta_ent.role != "internal" else base_ent.role,
        library_type=delta_ent.library_type or base_ent.library_type,
        parent_entity=delta_ent.parent_entity if delta_ent.parent_entity is not None else base_ent.parent_entity,
        processing_latency_ms=(
            delta_ent.processing_latency_ms
            if delta_ent.processing_latency_ms is not None
            else base_ent.processing_latency_ms
        ),
        mass_kg=delta_ent.mass_kg if delta_ent.mass_kg is not None else base_ent.mass_kg,
        power_draw_w=delta_ent.power_draw_w if delta_ent.power_draw_w is not None else base_ent.power_draw_w,
        switch_id=delta_ent.switch_id if delta_ent.switch_id is not None else base_ent.switch_id,
        channel_a=delta_ent.channel_a if delta_ent.channel_a is not None else base_ent.channel_a,
        channel_b=delta_ent.channel_b if delta_ent.channel_b is not None else base_ent.channel_b,
        extra_metrics=tuple(extra_map[k] for k in sorted(extra_map)),
    )


def merge_baseline_with_delta(
    baseline_sysml_path: str | Path,
    delta_signed: SignedBaseline,
    *,
    pack: GovernancePack | None = None,
    adt_engine: ADTEngine | None = None,
    strict_adt: bool = True,
) -> AssemblyResult:
    """Losslessly merge a `SignedBaseline` delta `D` into an existing `.sysml` baseline `B` (`MH-SYS-06`).

    Guarantees:
    - Traced elements belonging to `req_id`s in `delta_signed` are surgically replaced by `D`.
    - Surviving baseline requirements, shared LRUs, conjugated ports, flows, constraints, and V&V cases remain intact.
    - Unmanaged Cameo user packages, views, enums, and comments are preserved via raw UTF-8 byte slicing (CRLF & LF safe).
    - Obeys the Merge Idempotency Law (`SA-5`): `SHA256(emit(merge(merge(B, D), D))) == SHA256(emit(merge(B, D)))`.
    """
    base_path = Path(baseline_sysml_path).resolve()
    if not base_path.is_file():
        raise FileNotFoundError(f"Baseline SysML v2 file not found: {base_path}")

    active_pack = pack
    if active_pack is None and delta_signed.pack_id and delta_signed.pack_id != "ears_incose_default":
        active_pack = PackRegistry.load(delta_signed.pack_id)

    extra_libs = list(active_pack.extra_library_files) if active_pack is not None else None

    delta_res = assemble_signed_baseline(
        delta_signed,
        pack=active_pack,
        adt_engine=adt_engine,
        strict_adt=strict_adt,
    )
    d_graph = delta_res.graph
    delta_req_ids = {b.req_id for b in delta_signed.bundles}

    with load_sysml_model(base_path, extra_library_files=extra_libs) as base_loaded:
        if base_loaded.syntax_errors:
            msgs = "; ".join(s.message for s in base_loaded.syntax_errors)
            raise ValueError(f"Cannot merge into baseline '{base_path.name}' with syntax errors: {msgs}")

        target_pkg = base_loaded.target_packages[0] if base_loaded.target_packages else d_graph.package_name

        # Detect baseline SoI definition & usage names + context/logical container names
        base_soi_def = next(
            (p.name for p in base_loaded.parts if p.is_definition and p.is_soi and p.name),
            d_graph.soi_def_name,
        )
        base_soi_usage = next(
            (p.name for p in base_loaded.parts if not p.is_definition and p.is_soi and p.name),
            d_graph.soi_usage_name,
        )
        base_context_name = base_loaded.context_container_name or d_graph.context_usage_name
        has_base_logical_container = any(
            not p.is_definition and p.owner_qname.endswith("::Logical") and not p.type_names
            for p in base_loaded.parts
        )
        target_logical_container = (
            base_loaded.logical_container_name
            if has_base_logical_container
            else d_graph.logical_container_name
        )

        # Slice unmanaged Cameo packages/comments/enums/views from raw UTF-8 bytes
        raw_slices = extract_unmanaged_slices(
            base_path,
            managed_top_package=target_pkg,
            extra_library_files=extra_libs,
        )
        dedup_slices: dict[tuple[str, str], UnmanagedAstSlice] = {}
        for idx, sl in enumerate(raw_slices):
            key = (sl.owner_package, sl.element_qname or sl.raw_sysml.strip())
            if key not in dedup_slices:
                dedup_slices[key] = UnmanagedAstSlice(
                    owner_package=sl.owner_package,
                    anchor_order=idx,
                    element_qname=sl.element_qname,
                    raw_sysml=sl.raw_sysml,
                )

        # ------------------------------------------------------------------
        # 1. Rehydrate surviving requirements & map replaced usage names
        # ------------------------------------------------------------------
        ver_by_req_qn: dict[str, tuple[str, str, str]] = {}
        for v in base_loaded.verifies:
            v_def = v.verifier_qname.split("::")[-1]
            ver_by_req_qn[v.requirement_qname] = (
                v_def,
                v.method or "Analysis",
                v.dal or "DAL-D",
            )

        parent_id_by_child_qn: dict[str, str] = {}
        for drv in base_loaded.derivations:
            orig_req = base_loaded.req_by_qname.get(drv.original_qname)
            if orig_req is not None:
                parent_id_by_child_qn[drv.derived_qname] = orig_req.req_id

        delta_req_by_id: dict[str, GraphRequirement] = {r.req_id: r for r in d_graph.requirements}
        surviving_base_req_ids: set[str] = {
            r.req_id for r in base_loaded.requirements if r.req_id not in delta_req_ids
        }
        all_base_reqs_replaced = bool(base_loaded.requirements) and not surviving_base_req_ids
        old_req_usage_to_new: dict[str, str] = {}
        replaced_req_qnames: set[str] = set()
        reqs_by_id: dict[str, GraphRequirement] = dict(delta_req_by_id)
        prov_by_id: dict[str, GraphProvenance] = {p.req_id: p for p in d_graph.provenance_records}

        for r in base_loaded.requirements:
            if r.req_id in delta_req_ids:
                replaced_req_qnames.add(r.qualified_name)
                if r.req_id in delta_req_by_id:
                    old_req_usage_to_new[r.name] = delta_req_by_id[r.req_id].usage_name
                continue

            _, v_method, v_dal = ver_by_req_qn.get(r.qualified_name, ("", "Analysis", "DAL-D"))
            p_dict = r.provenance or {}
            g_prov = GraphProvenance(
                req_id=r.req_id,
                req_version=str(p_dict.get("req_version") or "baseline"),
                source_text_hash=str(p_dict.get("source_text_hash") or compute_requirement_hash(r.doc_text)),
                rule_id=str(p_dict.get("rule_id") or "CAMEO-BASELINE"),
                approver_id=str(p_dict.get("approver_id") or d_graph.reviewer_id),
                approval_timestamp=str(p_dict.get("approval_timestamp") or d_graph.approval_timestamp),
                rationale=str(p_dict.get("rationale") or "Preserved from baseline"),
            )
            pop_slots_raw = str(r.req_meta.get("populated_slots") or "")
            pop_slots = tuple((s.strip(), "1") for s in pop_slots_raw.split(",") if s.strip())
            reqs_by_id[r.req_id] = GraphRequirement(
                req_id=r.req_id,
                def_name=r.def_name or _safe_req_names(r.req_id)[0],
                usage_name=r.name,
                doc_text=r.doc_text,
                dal=v_dal,
                verification_method=v_method,
                owner="System",
                parent_req_id=r.declared_parent_id or parent_id_by_child_qn.get(r.qualified_name),
                provenance=g_prov,
                category=str(r.req_meta.get("category") or ""),
                spec_level=str(r.req_meta.get("spec_level") or ""),
                rationale_note=r.rationale_text or "",
                populated_slots=pop_slots,
            )
            prov_by_id[r.req_id] = g_prov

        # Derivations across merged requirements (supports delta child -> baseline parent & vice versa)
        req_usage_by_id = {rid: gr.usage_name for rid, gr in reqs_by_id.items()}
        derivation_set: set[tuple[str, str]] = {
            (d.parent_usage, d.child_usage) for d in d_graph.derivations
        }
        for gr in reqs_by_id.values():
            if gr.parent_req_id and gr.parent_req_id in req_usage_by_id:
                derivation_set.add((req_usage_by_id[gr.parent_req_id], gr.usage_name))
        for drv in base_loaded.derivations:
            if drv.derived_qname in replaced_req_qnames:
                continue
            p_short = drv.original_qname.split("::")[-1]
            c_short = drv.derived_qname.split("::")[-1]
            p_mapped = old_req_usage_to_new.get(p_short, p_short)
            c_mapped = old_req_usage_to_new.get(c_short, c_short)
            derivation_set.add((p_mapped, c_mapped))

        # ------------------------------------------------------------------
        # 2. Rehydrate Logical items, states, and actions
        # ------------------------------------------------------------------
        items_by_name: dict[str, GraphItemDef] = {}
        if not all_base_reqs_replaced:
            for it in base_loaded.item_defs:
                explicit_sups = [s for s in it.direct_supertypes if s not in _IMPLICIT_METAMODEL_SUPERS]
                sup = explicit_sups[0] if explicit_sups else None
                items_by_name[it.name] = GraphItemDef(name=it.name, supertype=sup)
        for dit in d_graph.items:
            prev = items_by_name.get(dit.name)
            items_by_name[dit.name] = GraphItemDef(
                name=dit.name,
                supertype=dit.supertype or (prev.supertype if prev else None),
            )

        # Determine which logical members were ONLY allocated to replaced delta requirements
        alloc_reqs_by_logical: dict[str, set[str]] = {}
        alloc_target_by_logical: dict[str, str] = {}
        for al in base_loaded.allocations:
            log_short = al.source_qname.split(".")[-1].split("::")[-1]
            tgt_short = al.target_qname.split(".")[-1].split("::")[-1]
            alloc_target_by_logical[log_short] = tgt_short
            tr_rid = str(al.metadata.get("TracedTo", {}).get("req_id") or "").strip()
            if tr_rid:
                alloc_reqs_by_logical.setdefault(log_short, set()).add(tr_rid)

        def _logical_survives(usage_name: str) -> bool:
            if all_base_reqs_replaced:
                return False
            rids = alloc_reqs_by_logical.get(usage_name)
            if not rids:
                return True
            return any(rid not in delta_req_ids for rid in rids)

        state_defs_by_name = {s.name: s for s in base_loaded.states if s.is_definition}
        states_by_def: dict[str, GraphState] = {}
        for st_u in base_loaded.states:
            if st_u.is_definition or not st_u.type_names:
                continue
            if not _logical_survives(st_u.name):
                continue
            sdef_name = st_u.type_names[0]
            sdef_info = state_defs_by_name.get(sdef_name)
            substates = sdef_info.substates if sdef_info is not None else ()
            states_by_def[sdef_name] = GraphState(
                def_name=sdef_name,
                usage_name=st_u.name,
                states=substates,
                allocated_to=alloc_target_by_logical.get(st_u.name, base_soi_usage),
            )
        for dst in d_graph.logical_states:
            prev_st = states_by_def.get(dst.def_name)
            merged_sub = tuple(sorted(set((prev_st.states if prev_st else ()) + dst.states)))
            states_by_def[dst.def_name] = GraphState(
                def_name=dst.def_name,
                usage_name=dst.usage_name,
                states=merged_sub,
                allocated_to=dst.allocated_to,
            )

        actions_by_def: dict[str, GraphAction] = {}
        for act_u in base_loaded.actions:
            if act_u.is_definition or not act_u.type_names:
                continue
            if not _logical_survives(act_u.name):
                continue
            adef_name = act_u.type_names[0]
            actions_by_def[adef_name] = GraphAction(
                def_name=adef_name,
                usage_name=act_u.name,
                allocated_to=alloc_target_by_logical.get(act_u.name, base_soi_usage),
            )
        for dact in d_graph.logical_actions:
            actions_by_def[dact.def_name] = dact

        # ------------------------------------------------------------------
        # 3. Rehydrate Physical PortDefs, Context Actors, Parts & PortUsages
        # ------------------------------------------------------------------
        pdefs_by_name: dict[str, GraphPortDef] = {}
        if not all_base_reqs_replaced:
            for pd in base_loaded.port_defs:
                if not pd.items:
                    continue
                p_item = pd.items[0]
                item_type = p_item.item_type_names[0] if p_item.item_type_names else "FailureAlert"
                explicit_sups = [s for s in pd.direct_supertypes if s not in _IMPLICIT_METAMODEL_SUPERS]
                sup = explicit_sups[0] if explicit_sups else None
                pdefs_by_name[pd.name] = GraphPortDef(
                    name=pd.name,
                    item_name=p_item.name or "payload",
                    item_type=item_type,
                    supertype=sup,
                )
        for dpd in d_graph.port_defs:
            pdefs_by_name[dpd.name] = dpd

        part_defs_by_name: dict[str, PartInfo] = {
            p.name: p for p in base_loaded.parts if p.is_definition and not p.is_soi
        }
        actors_by_usage: dict[str, GraphEntity] = {}
        parts_by_usage: dict[str, GraphEntity] = {}

        # Map owner definition name -> parent top-level internal entity canonical_id
        top_part_cid_by_def: dict[str, str] = {}
        for p in base_loaded.parts:
            if p.is_definition or p.is_soi or not p.type_names:
                continue
            owner_short = p.owner_qname.split("::")[-1]
            def_name = p.type_names[0]
            pdef = part_defs_by_name.get(def_name)
            explicit_sups = [
                s for s in (pdef.direct_supertypes if pdef else ()) if s not in _IMPLICIT_METAMODEL_SUPERS
            ]
            lib_type = explicit_sups[0] if explicit_sups else ("ExternalActor" if p.is_external else "LRU")

            if owner_short == base_context_name and p.is_external:
                actors_by_usage[p.name] = GraphEntity(
                    canonical_id=def_name,
                    def_name=def_name,
                    usage_name=p.name,
                    role="external",
                    library_type=lib_type if lib_type != def_name else "ExternalActor",
                )
            elif owner_short == base_soi_def:
                lat_ms, mass_kg, pwr_w, sw_id, ch_a, ch_b, extras = _extract_part_metrics(p)
                cid = def_name
                top_part_cid_by_def[def_name] = cid
                parts_by_usage[p.name] = GraphEntity(
                    canonical_id=cid,
                    def_name=def_name,
                    usage_name=p.name,
                    role="internal",
                    library_type=lib_type,
                    parent_entity=None,
                    processing_latency_ms=lat_ms,
                    mass_kg=mass_kg,
                    power_draw_w=pwr_w,
                    switch_id=sw_id,
                    channel_a=ch_a,
                    channel_b=ch_b,
                    extra_metrics=extras,
                )

        # Hosted 2nd-level child parts (e.g. `part gpm : SysGPM` inside `part def SysCCR`)
        for p in base_loaded.parts:
            if p.is_definition or p.is_soi or not p.type_names:
                continue
            owner_short = p.owner_qname.split("::")[-1]
            if owner_short in top_part_cid_by_def:
                def_name = p.type_names[0]
                pdef = part_defs_by_name.get(def_name)
                explicit_sups = [
                    s for s in (pdef.direct_supertypes if pdef else ()) if s not in _IMPLICIT_METAMODEL_SUPERS
                ]
                lib_type = explicit_sups[0] if explicit_sups else "LRU"
                lat_ms, mass_kg, pwr_w, sw_id, ch_a, ch_b, extras = _extract_part_metrics(p)
                parts_by_usage[p.name] = GraphEntity(
                    canonical_id=def_name,
                    def_name=def_name,
                    usage_name=p.name,
                    role="internal",
                    library_type=lib_type,
                    parent_entity=top_part_cid_by_def[owner_short],
                    processing_latency_ms=lat_ms,
                    mass_kg=mass_kg,
                    power_draw_w=pwr_w,
                    switch_id=sw_id,
                    channel_a=ch_a,
                    channel_b=ch_b,
                    extra_metrics=extras,
                )

        # Overlay delta actors & physical parts (matching by `usage_name` so shared LRUs reuse existing `def_name`!)
        delta_def_to_base_def: dict[str, str] = {d_graph.soi_def_name: base_soi_def}
        for d_act in d_graph.context_actors:
            if d_act.usage_name in actors_by_usage:
                base_act = actors_by_usage[d_act.usage_name]
                delta_def_to_base_def[d_act.def_name] = base_act.def_name
                actors_by_usage[d_act.usage_name] = _merge_entity(base_act, d_act)
            else:
                actors_by_usage[d_act.usage_name] = d_act

        base_cid_by_usage = {u: ent.canonical_id for u, ent in parts_by_usage.items()}
        delta_cid_to_base_cid: dict[str, str] = {}
        for d_part in d_graph.physical_parts:
            if d_part.usage_name in parts_by_usage:
                base_part = parts_by_usage[d_part.usage_name]
                delta_def_to_base_def[d_part.def_name] = base_part.def_name
                delta_cid_to_base_cid[d_part.canonical_id] = base_part.canonical_id
                merged_part = _merge_entity(base_part, d_part)
                if merged_part.parent_entity and merged_part.parent_entity in delta_cid_to_base_cid:
                    merged_part = merged_part.model_copy(
                        update={"parent_entity": delta_cid_to_base_cid[merged_part.parent_entity]}
                    )
                parts_by_usage[d_part.usage_name] = merged_part
            else:
                parent_ref = d_part.parent_entity
                if parent_ref and parent_ref in delta_cid_to_base_cid:
                    parent_ref = delta_cid_to_base_cid[parent_ref]
                elif parent_ref:
                    for bu, bcid in base_cid_by_usage.items():
                        if bu.lower() == parent_ref.lower():
                            parent_ref = bcid
                            break
                parts_by_usage[d_part.usage_name] = d_part.model_copy(update={"parent_entity": parent_ref})

        # Port usages on PartDefinitions (excluding inherited ports inside PartUsages)
        valid_def_owners = (
            {base_soi_def}
            | {e.def_name for e in actors_by_usage.values()}
            | {e.def_name for e in parts_by_usage.values()}
        )
        port_usages_map: dict[tuple[str, str], GraphPortUsage] = {}
        if not all_base_reqs_replaced:
            for pu in base_loaded.ports:
                owner_short = pu.owner_qname.split("::")[-1]
                if owner_short not in valid_def_owners or not pu.base_port_def_name:
                    continue
                if pu.base_port_def_name not in pdefs_by_name:
                    continue
                port_usages_map[(owner_short, pu.name)] = GraphPortUsage(
                    owner_def=owner_short,
                    port_name=pu.name,
                    port_def=pu.base_port_def_name,
                    is_conjugated=pu.is_conjugated,
                )
        for dpu in d_graph.part_ports:
            mapped_owner = delta_def_to_base_def.get(dpu.owner_def, dpu.owner_def)
            port_usages_map[(mapped_owner, dpu.port_name)] = GraphPortUsage(
                owner_def=mapped_owner,
                port_name=dpu.port_name,
                port_def=dpu.port_def,
                is_conjugated=dpu.is_conjugated,
            )

        # ------------------------------------------------------------------
        # 4. Rehydrate Bindings, Connections, Flows, Allocations, Satisfies, Refines
        # ------------------------------------------------------------------
        bindings_map: dict[tuple[str, str, str], GraphBinding] = {}
        conns_map: dict[tuple[str, str, str], GraphConnection] = {}
        if not all_base_reqs_replaced:
            for c in base_loaded.connections:
                if c.kind == "binding" and c.source_chain and len(c.target_chain) >= 2:
                    soi_p = c.source_chain[0].split("::")[-1]
                    int_path = ".".join(s.split("::")[-1] for s in c.target_chain[:-1])
                    int_p = c.target_chain[-1].split("::")[-1]
                    bindings_map[(soi_p, int_path, int_p)] = GraphBinding(
                        soi_port=soi_p,
                        internal_part_path=int_path,
                        internal_port=int_p,
                    )
                elif c.kind == "connection" and c.source_chain and c.target_chain:
                    owner_short = c.owner_qname.split("::")[-1]
                    scope = "soi" if owner_short == base_soi_def else "context"
                    s_path = _short_chain(c.source_chain)
                    t_path = _short_chain(c.target_chain)
                    conns_map[(scope, s_path, t_path)] = GraphConnection(
                        scope=scope,
                        source_path=s_path,
                        target_path=t_path,
                    )

        for db in d_graph.bindings:
            bindings_map[(db.soi_port, db.internal_part_path, db.internal_port)] = db
        for dc in d_graph.connections:
            s_path = _rewrite_prefix(dc.source_path, d_graph.soi_usage_name, base_soi_usage)
            t_path = _rewrite_prefix(dc.target_path, d_graph.soi_usage_name, base_soi_usage)
            conns_map[(dc.scope, s_path, t_path)] = GraphConnection(
                scope=dc.scope,
                source_path=s_path,
                target_path=t_path,
            )

        flows_map: dict[tuple[str, str], GraphFlow] = {}
        if not all_base_reqs_replaced:
            for fl in base_loaded.flows:
                tr_rid = str(fl.metadata.get("TracedTo", {}).get("req_id") or "").strip()
                if tr_rid and tr_rid in delta_req_ids:
                    continue
                owner_short = fl.owner_qname.split("::")[-1]
                scope = "soi" if owner_short == base_soi_def else "context"
                s_base = _short_chain(fl.source_chain)
                t_base = _short_chain(fl.target_chain)
                s_path = f"{s_base}.{fl.source_item_name}" if fl.source_item_name else s_base
                t_path = f"{t_base}.{fl.target_item_name}" if fl.target_item_name else t_base
                fa = fl.metadata.get("FlowAssurance", {})
                tr = fl.metadata.get("TracedTo", {})
                fname = fl.name or "flow"
                flows_map[(scope, fname)] = GraphFlow(
                    scope=scope,
                    flow_name=fname,
                    payload=fl.payload_types[0] if fl.payload_types else "FailureAlert",
                    source_path=s_path,
                    target_path=t_path,
                    dal=str(fa["dal"]) if "dal" in fa else None,
                    channel_a=bool(fa["ChannelA"]) if "ChannelA" in fa else None,
                    channel_b=bool(fa["ChannelB"]) if "ChannelB" in fa else None,
                    switch_a=str(fa.get("switchA") or "") if "switchA" in fa else None,
                    switch_b=str(fa.get("switchB") or "") if "switchB" in fa else None,
                    source_req_id=tr_rid,
                    logical_flow_id=str(tr.get("flow_id") or ""),
                )
        for dfl in d_graph.flows:
            s_path = _rewrite_prefix(dfl.source_path, d_graph.soi_usage_name, base_soi_usage)
            t_path = _rewrite_prefix(dfl.target_path, d_graph.soi_usage_name, base_soi_usage)
            flows_map[(dfl.scope, dfl.flow_name)] = dfl.model_copy(
                update={"source_path": s_path, "target_path": t_path}
            )

        valid_logical_usages = {s.usage_name for s in states_by_def.values()} | {
            a.usage_name for a in actions_by_def.values()
        }
        allocs_map: dict[tuple[str, str], GraphAllocation] = {}
        if not all_base_reqs_replaced:
            for al in base_loaded.allocations:
                tr_rid = str(al.metadata.get("TracedTo", {}).get("req_id") or "").strip()
                if tr_rid and tr_rid in delta_req_ids:
                    continue
                log_chain = ".".join(seg.split("::")[-1] for seg in al.source_qname.split(".") if seg)
                if log_chain.split(".")[-1] not in valid_logical_usages:
                    continue
                tgt_chain = ".".join(seg.split("::")[-1] for seg in al.target_qname.split(".") if seg)
                log_chain = _rewrite_prefix(log_chain, base_loaded.logical_container_name, target_logical_container)
                allocs_map[(log_chain, tgt_chain)] = GraphAllocation(
                    logical_member=log_chain,
                    physical_target_path=tgt_chain,
                    source_req_id=tr_rid,
                )
        for dal_item in d_graph.allocations:
            log_chain = _rewrite_prefix(
                dal_item.logical_member, d_graph.logical_container_name, target_logical_container
            )
            tgt_chain = _rewrite_prefix(dal_item.physical_target_path, d_graph.soi_usage_name, base_soi_usage)
            allocs_map[(log_chain, tgt_chain)] = GraphAllocation(
                logical_member=log_chain,
                physical_target_path=tgt_chain,
                source_req_id=dal_item.source_req_id,
            )

        part_paths = _build_part_satisfaction_paths(
            base_loaded, base_soi_def, base_soi_usage, base_context_name
        )
        sats_map: dict[tuple[str, str], GraphSatisfy] = {}
        for sat in base_loaded.satisfies:
            if sat.requirement_qname in replaced_req_qnames:
                continue
            req_u = sat.requirement_qname.split("::")[-1]
            sat_path = part_paths.get(sat.satisfying_qname)
            if not sat_path:
                short_sat = sat.satisfying_qname.split("::")[-1]
                sat_path = short_sat if short_sat == base_soi_usage else f"{base_soi_usage}.{short_sat}"
            sats_map[(req_u, sat_path)] = GraphSatisfy(req_usage_name=req_u, satisfying_path=sat_path)
        for dsat in d_graph.satisfies:
            sat_path = _rewrite_prefix(dsat.satisfying_path, d_graph.soi_usage_name, base_soi_usage)
            sats_map[(dsat.req_usage_name, sat_path)] = GraphSatisfy(
                req_usage_name=dsat.req_usage_name,
                satisfying_path=sat_path,
            )

        # Semantic edges (`trace` and `refine`)
        edges_map: dict[tuple[str, str, str], SemanticEdgeSpec] = {}
        for te in base_loaded.traces:
            if te.source_qname in replaced_req_qnames:
                continue
            s_u = te.source_qname.split("::")[-1] if te.source_qname else _short_chain(te.source_chain)
            t_u = te.target_qname.split("::")[-1] if te.target_qname else _short_chain(te.target_chain)
            t_u = old_req_usage_to_new.get(t_u, t_u)
            s_ref = s_u.split("::")[-1]
            t_ref = t_u.split("::")[-1]
            edges_map[("trace", s_ref, t_ref)] = SemanticEdgeSpec(
                edge_kind="trace",
                source_ref=s_ref,
                target_ref=t_ref,
                rule_id="BASELINE-TRACE",
            )
        for re_info in base_loaded.refines:
            if re_info.source_qname in replaced_req_qnames or re_info.target_qname in replaced_req_qnames:
                continue
            if (re_info.source_qname or "") in base_loaded.req_by_qname:
                req_short = (re_info.source_qname or "").split("::")[-1]
                s_ref = f"Requirements::{req_short}"
                t_raw = _short_chain(re_info.target_chain)
                if t_raw and not t_raw.startswith(f"{base_soi_usage}.") and t_raw != base_soi_usage:
                    # Constraint inside SoI (`commonCoreSystem.ccrCabinetMassBudget`) if single segment
                    if "." not in t_raw and any(bc.name == t_raw for bc in base_loaded.bound_constraints):
                        t_raw = f"{base_soi_usage}.{t_raw}"
                t_ref = _rewrite_prefix(t_raw, base_loaded.logical_container_name, target_logical_container)
            else:
                s_raw = _short_chain(re_info.source_chain)
                s_ref = _rewrite_prefix(s_raw, base_loaded.logical_container_name, target_logical_container)
                t_u = re_info.target_qname.split("::")[-1] if re_info.target_qname else _short_chain(re_info.target_chain)
                t_ref = f"Requirements::{t_u}" if not t_u.startswith("Requirements::") else t_u
            if s_ref and t_ref:
                edges_map[("refine", s_ref, t_ref)] = SemanticEdgeSpec(
                    edge_kind="refine",
                    source_ref=s_ref,
                    target_ref=t_ref,
                    rule_id="BASELINE-REFINE",
                )
        for de in d_graph.semantic_edges:
            s_ref = _rewrite_prefix(de.source_ref, d_graph.logical_container_name, target_logical_container)
            s_ref = _rewrite_prefix(s_ref, d_graph.soi_usage_name, base_soi_usage)
            t_ref = _rewrite_prefix(de.target_ref, d_graph.soi_usage_name, base_soi_usage)
            edges_map[(de.edge_kind, s_ref, t_ref)] = de.model_copy(
                update={"source_ref": s_ref, "target_ref": t_ref}
            )
        # Also synthesize `#trace` edge if a delta pack requirement derives from an existing baseline parent
        if active_pack is not None and "ConceptProfileLibrary" in active_pack.ontology.library_packages:
            for d_req in d_graph.requirements:
                if d_req.parent_req_id and d_req.parent_req_id in req_usage_by_id:
                    s_ref = d_req.usage_name
                    t_ref = req_usage_by_id[d_req.parent_req_id]
                    if ("trace", s_ref, t_ref) not in edges_map:
                        edges_map[("trace", s_ref, t_ref)] = SemanticEdgeSpec(
                            edge_kind="trace",
                            source_ref=s_ref,
                            target_ref=t_ref,
                            rule_id="REL-TRACE-DERIVE",
                            req_id=d_req.req_id,
                        )

        # ------------------------------------------------------------------
        # 5. Rehydrate Constraints, Math Rollups & Verifications
        # ------------------------------------------------------------------
        constraints_by_usage: dict[str, GraphConstraint] = {}
        rollups_by_cname: dict[str, GraphMathRollup] = {}
        if not all_base_reqs_replaced:
            for bc in base_loaded.bound_constraints:
                tr_rid = str(bc.metadata.get("TracedTo", {}).get("req_id") or "").strip()
                if tr_rid and tr_rid in delta_req_ids:
                    continue
                if bc.rhs_quantity is None or not bc.operator:
                    continue
                cdef_short = (bc.constraint_def_qname or "LatencyLeBudgetConstraint").split("::")[-1]
                metric = _infer_constraint_metric(cdef_short, bc.rhs_quantity, active_pack)
                sep = " * " if " * " in bc.lhs_expr else " + "
                expr_parts = tuple(seg.strip() for seg in bc.lhs_expr.split(sep) if seg.strip())
                if not expr_parts:
                    continue
                tr_fid = str(bc.metadata.get("TracedTo", {}).get("flow_id") or "").strip() or None
                constraints_by_usage[bc.name] = GraphConstraint(
                    def_name=cdef_short,
                    usage_name=bc.name,
                    metric=metric,
                    operator=bc.operator,  # type: ignore[arg-type]
                    path_expr_parts=expr_parts,
                    limit_value=float(bc.rhs_quantity.value),
                    limit_unit=bc.rhs_quantity.unit,
                    source_req_id=tr_rid,
                    target_flow_id=tr_fid,
                )
                if bc.lhs_quantity is not None and bc.margin is not None and bc.passed is not None:
                    rollups_by_cname[bc.name] = GraphMathRollup(
                        constraint_name=bc.name,
                        source_req_id=tr_rid,
                        actual_value=round(bc.lhs_quantity.value, 6),
                        limit_value=round(bc.rhs_quantity.value, 6),
                        unit=bc.rhs_quantity.unit,
                        margin=round(bc.margin.value, 6),
                        passed=bool(bc.passed),
                    )

        for dcon in d_graph.constraints:
            constraints_by_usage[dcon.usage_name] = dcon
        for dmr in d_graph.math_rollups:
            rollups_by_cname[dmr.constraint_name] = dmr

        vers_by_def: dict[str, GraphVerification] = {}
        for v in base_loaded.verifies:
            if v.requirement_qname in replaced_req_qnames:
                continue
            v_def = v.verifier_qname.split("::")[-1]
            req_u = v.requirement_qname.split("::")[-1]
            vers_by_def[v_def] = GraphVerification(
                def_name=v_def,
                usage_name=_to_camel(v_def),
                req_usage_name=req_u,
                method=v.method or "Analysis",
                dal=v.dal or "DAL-D",
            )
        for dv in d_graph.verifications:
            vers_by_def[dv.def_name] = dv

        merged_graph = SemanticModelGraph(
            package_name=target_pkg,
            soi_name=base_soi_def,
            soi_def_name=base_soi_def,
            soi_usage_name=base_soi_usage,
            context_usage_name=base_context_name,
            logical_container_name=target_logical_container,
            req_version=d_graph.req_version,
            reviewer_id=d_graph.reviewer_id,
            approval_timestamp=d_graph.approval_timestamp,
            rationale=d_graph.rationale,
            context_actors=tuple(actors_by_usage[k] for k in sorted(actors_by_usage)),
            physical_parts=tuple(parts_by_usage[k] for k in sorted(parts_by_usage)),
            items=tuple(items_by_name[k] for k in sorted(items_by_name)),
            port_defs=tuple(pdefs_by_name[k] for k in sorted(pdefs_by_name)),
            part_ports=tuple(port_usages_map[k] for k in sorted(port_usages_map)),
            bindings=tuple(bindings_map[k] for k in sorted(bindings_map)),
            connections=tuple(conns_map[k] for k in sorted(conns_map)),
            flows=tuple(flows_map[k] for k in sorted(flows_map)),
            logical_states=tuple(states_by_def[k] for k in sorted(states_by_def)),
            logical_actions=tuple(actions_by_def[k] for k in sorted(actions_by_def)),
            allocations=tuple(allocs_map[k] for k in sorted(allocs_map)),
            requirements=tuple(reqs_by_id[k] for k in sorted(reqs_by_id)),
            derivations=tuple(
                GraphDerivation(parent_usage=p, child_usage=c) for p, c in sorted(derivation_set)
            ),
            satisfies=tuple(sats_map[k] for k in sorted(sats_map)),
            constraints=tuple(constraints_by_usage[k] for k in sorted(constraints_by_usage)),
            verifications=tuple(vers_by_def[k] for k in sorted(vers_by_def)),
            provenance_records=tuple(prov_by_id[k] for k in sorted(prov_by_id)),
            math_rollups=tuple(rollups_by_cname[k] for k in sorted(rollups_by_cname)),
            conflicts=d_graph.conflicts,
            directives_applied=d_graph.directives_applied,
            pack_id=d_graph.pack_id,
            semantic_edges=tuple(edges_map[k] for k in sorted(edges_map)),
            qualitative_specs=d_graph.qualitative_specs,
            element_stereotypes=d_graph.element_stereotypes,
            unmanaged_slices=tuple(dedup_slices.values()),
        )

    return AssemblyResult(
        graph=merged_graph,
        unmapped_patterns=delta_res.unmapped_patterns,
        directives=delta_res.directives,
    )
