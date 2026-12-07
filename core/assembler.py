"""ModelHarness v2 — Layer 3 Deterministic Multi-Requirement Canonical Assembler.

Pure deterministic Python + GoRules zen-engine ADT evaluation (ZERO LLMs):
1. Verifies SignedBaseline SHA-256 signature (refuses unsigned or tampered baselines).
2. Normalizes entity aliases & boundary roles from `libraries/domain_glossary.yaml`.
3. Evaluates every claim through Layer 2 `ADTEngine` (`zen-engine`), quarantining any `UNMAPPED_PATTERN`.
4. Merges multiple requirements into ONE deduplicated, lexicographically sorted `SemanticModelGraph`
   preserving Logical vs. Physical hygiene, port conjugation, boundary bindings, DAL-gated dual switches,
   unit-aware quantitative math rollups, conflict detection, and 4-chain traceability.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from core.parser_adapter import DEFAULT_LIBRARIES_DIR, UNIT_TABLE, Quantity
from core.schemas import (
    BehaviorStateClaim,
    BoundaryRole,
    ConstraintClaim,
    ConstructDirective,
    EntityClaim,
    GraphAction,
    GraphAllocation,
    GraphBinding,
    GraphConflict,
    GraphConnection,
    GraphConstraint,
    GraphDerivation,
    GraphEntity,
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
    InterfaceFlowClaim,
    SemanticModelGraph,
    SignedBaseline,
    UnmappedPatternRecord,
    VerificationClaim,
)
from pipeline.adt.engine import ADTEngine, UnmappedPatternError

GLOSSARY_PATH = DEFAULT_LIBRARIES_DIR / "domain_glossary.yaml"


@dataclass
class GlossaryEntry:
    canonical_id: str
    library_type: str
    role: BoundaryRole
    aliases: tuple[str, ...]


@dataclass
class AssemblyResult:
    graph: SemanticModelGraph
    unmapped_patterns: list[UnmappedPatternRecord] = field(default_factory=list)
    directives: list[ConstructDirective] = field(default_factory=list)


OP_NAME_SUFFIX: dict[str, str] = {
    "<=": "Le",
    "<": "Lt",
    ">=": "Ge",
    ">": "Gt",
    "==": "Eq",
}


def _to_camel(identifier: str) -> str:
    """Convert PascalCase / acronym-prefixed / snake_case ID to clean lowerCamelCase SysML usage name."""
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", identifier).strip("_")
    if not cleaned:
        return "item"
    parts = [p for p in cleaned.split("_") if p]
    if len(parts) == 1:
        word = parts[0]
        if word.isupper():
            return word.lower()
        # Handle leading uppercase acronyms cleanly: IMAPlatform -> imaPlatform
        acronym_match = re.match(r"^([A-Z]+)([A-Z][a-z].*)$", word)
        if acronym_match:
            return acronym_match.group(1).lower() + acronym_match.group(2)
        return word[0].lower() + word[1:]
    head = parts[0].lower() if parts[0].isupper() else parts[0][0].lower() + parts[0][1:]
    tail = [p[0].upper() + p[1:].lower() if p.isupper() else p[0].upper() + p[1:] for p in parts[1:]]
    return head + "".join(tail)


def _to_pascal(identifier: str) -> str:
    """Convert arbitrary identifier to clean PascalCase SysML definition name."""
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", identifier).strip("_")
    if not cleaned:
        return "Element"
    parts = [p for p in cleaned.split("_") if p]
    if len(parts) == 1:
        word = parts[0]
        return word[0].upper() + word[1:]
    return "".join(p[0].upper() + p[1:].lower() if p.isupper() else p[0].upper() + p[1:] for p in parts)


def _safe_req_names(req_id: str) -> tuple[str, str]:
    """Derive deterministic (def_name, usage_name) from a requirement ID like REQ-FMC-001."""
    tokens = [t for t in re.split(r"[^A-Za-z0-9]+", req_id) if t]
    pascal = "".join(t[0].upper() + t[1:].lower() if t.isupper() else t[0].upper() + t[1:] for t in tokens)
    def_name = f"{pascal}Req"
    if pascal.startswith("Req"):
        usage_name = pascal[0].lower() + pascal[1:]
    else:
        usage_name = f"req{pascal}"
    return def_name, usage_name


def load_domain_glossary(glossary_path: Path = GLOSSARY_PATH) -> tuple[dict[str, GlossaryEntry], dict[str, str]]:
    """Load canonical entities and case-insensitive alias -> canonical_id mapping."""
    entries: dict[str, GlossaryEntry] = {}
    alias_map: dict[str, str] = {}
    if not glossary_path.exists():
        return entries, alias_map

    data = yaml.safe_load(glossary_path.read_text(encoding="utf-8")) or {}
    for item in data.get("entities", []):
        cid = str(item["canonical_id"]).strip()
        raw_lib = str(item.get("library_type", "LRU"))
        lib_short = raw_lib.split("::")[-1]
        role: BoundaryRole = item.get("role", "internal")
        aliases = tuple(str(a).strip() for a in item.get("aliases", []))
        entries[cid] = GlossaryEntry(canonical_id=cid, library_type=lib_short, role=role, aliases=aliases)
        alias_map[cid.lower()] = cid
        full_name = str(item.get("full_name", "")).strip()
        if full_name:
            alias_map[full_name.lower()] = cid
        for alias in aliases:
            alias_map[alias.lower()] = cid
    return entries, alias_map


def _canonicalize_name(raw_name: str, alias_map: dict[str, str]) -> str:
    key = " ".join(raw_name.strip().split()).lower()
    if key in alias_map:
        return alias_map[key]
    return re.sub(r"[^A-Za-z0-9_]", "", raw_name.strip()) or raw_name.strip()


def _entity_def_name(canonical_id: str, library_type: str) -> str:
    """Choose a collision-free SysML PartDefinition name (avoid colliding with AvionicsLibrary base names)."""
    reserved_lib_names = {"LRU", "CCR", "GPM", "ACS", "ARS", "RDC", "ExternalActor", "SystemOfInterest"}
    if canonical_id in reserved_lib_names:
        return f"Sys{canonical_id}"
    if canonical_id.startswith("ACS_") or canonical_id.startswith("ARS_"):
        # Shared switch definition for core/remote switches unless specialized
        return "CoreSwitch" if library_type == "ACS" else "RemoteSwitch"
    return _to_pascal(canonical_id)


def _entity_usage_name(canonical_id: str) -> str:
    if canonical_id == "ACS_A":
        return "acsA"
    if canonical_id == "ACS_B":
        return "acsB"
    return _to_camel(canonical_id)


def _port_item_field(payload: str) -> str:
    return _to_camel(payload)


def _default_port_def_name(payload: str) -> str:
    base = _to_pascal(payload)
    if base.endswith("Port"):
        return base
    return f"{base}Port"


def assemble_signed_baseline(
    baseline: SignedBaseline,
    *,
    adt_engine: ADTEngine | None = None,
    glossary_path: Path = GLOSSARY_PATH,
    strict_adt: bool = False,
) -> AssemblyResult:
    """Deterministically compile a SignedBaseline through Layer 2 ADT & Layer 3 Assembler."""
    # Mandatory Gate 1 cryptographic verification — refuses unsigned/tampered JSON
    baseline.assert_valid_signature()

    adt = adt_engine or ADTEngine(auto_compile=False)
    glossary, alias_map = load_domain_glossary(glossary_path)

    unmapped: list[UnmappedPatternRecord] = []
    directives: list[ConstructDirective] = []
    conflicts: list[GraphConflict] = []

    soi_canonical = _canonicalize_name(baseline.soi_name, alias_map)
    soi_def_name = _to_pascal(soi_canonical)
    soi_usage_name = _to_camel(soi_canonical)
    context_usage_name = "systemContext"
    logical_container_name = "logicalFunctions"

    # Mutable canonical registries (deduplicated by canonical key, sorted on final freeze)
    entities: dict[str, dict[str, Any]] = {}
    entity_req_origins: dict[str, list[str]] = {}
    items: dict[str, GraphItemDef] = {}
    port_defs: dict[str, GraphPortDef] = {}
    part_ports: dict[tuple[str, str], GraphPortUsage] = {}
    bindings: dict[tuple[str, str, str], GraphBinding] = {}
    connections: dict[tuple[str, str, str], GraphConnection] = {}
    flows: dict[str, GraphFlow] = {}
    logical_states: dict[str, GraphState] = {}
    logical_actions: dict[str, GraphAction] = {}
    allocations: dict[tuple[str, str], GraphAllocation] = {}
    requirements: dict[str, GraphRequirement] = {}
    derivations: dict[tuple[str, str], GraphDerivation] = {}
    satisfies: dict[tuple[str, str], GraphSatisfy] = {}
    constraints: dict[str, GraphConstraint] = {}
    verifications: dict[str, GraphVerification] = {}
    provenance_map: dict[str, GraphProvenance] = {}
    math_rollups: dict[str, GraphMathRollup] = {}

    def _register_entity(
        raw_name: str,
        *,
        req_id: str,
        role: BoundaryRole | None = None,
        library_type: str | None = None,
        parent_entity: str | None = None,
        processing_latency_ms: float | None = None,
        mass_kg: float | None = None,
        power_draw_w: float | None = None,
        switch_id: str | None = None,
        channel: str = "None",
    ) -> str:
        cid = _canonicalize_name(raw_name, alias_map)
        g_entry = glossary.get(cid)

        resolved_role: BoundaryRole = role if role is not None else (g_entry.role if g_entry else "internal")
        resolved_lib = (
            library_type if library_type is not None else (g_entry.library_type if g_entry else "LRU")
        ).split("::")[-1].strip()
        if resolved_role == "external":
            resolved_lib = "ExternalActor"
        elif resolved_role == "soi" or cid == soi_canonical:
            resolved_role = "soi"
            resolved_lib = "SystemOfInterest"

        resolved_parent = _canonicalize_name(parent_entity, alias_map) if parent_entity else None
        if resolved_parent == soi_canonical:
            resolved_parent = None

        ch_a: bool | None = None
        ch_b: bool | None = None
        resolved_sw_id = switch_id
        if resolved_lib in ("ACS", "ARS"):
            resolved_sw_id = switch_id or cid
            if channel == "ChannelA" or cid.endswith("_A"):
                ch_a, ch_b = True, False
            elif channel == "ChannelB" or cid.endswith("_B"):
                ch_a, ch_b = False, True

        if cid not in entities:
            entities[cid] = {
                "canonical_id": cid,
                "def_name": soi_def_name if resolved_role == "soi" else _entity_def_name(cid, resolved_lib),
                "usage_name": soi_usage_name if resolved_role == "soi" else _entity_usage_name(cid),
                "role": resolved_role,
                "library_type": resolved_lib,
                "parent_entity": resolved_parent,
                "processing_latency_ms": processing_latency_ms,
                "mass_kg": mass_kg,
                "power_draw_w": power_draw_w,
                "switch_id": resolved_sw_id,
                "channel_a": ch_a,
                "channel_b": ch_b,
            }
            entity_req_origins[cid] = [req_id]
        else:
            existing = entities[cid]
            if req_id not in entity_req_origins[cid]:
                entity_req_origins[cid].append(req_id)
            if resolved_parent and not existing["parent_entity"]:
                existing["parent_entity"] = resolved_parent
            if processing_latency_ms is not None:
                if (
                    existing["processing_latency_ms"] is not None
                    and abs(existing["processing_latency_ms"] - processing_latency_ms) > 1e-9
                ):
                    conflicts.append(
                        GraphConflict(
                            conflict_type="budget",
                            req_ids=tuple(sorted(set(entity_req_origins[cid]))),
                            message=(
                                f"Conflicting processingLatency on '{cid}': "
                                f"{existing['processing_latency_ms']} ms vs {processing_latency_ms} ms."
                            ),
                        )
                    )
                else:
                    existing["processing_latency_ms"] = processing_latency_ms
            if mass_kg is not None:
                if existing["mass_kg"] is not None and abs(existing["mass_kg"] - mass_kg) > 1e-9:
                    conflicts.append(
                        GraphConflict(
                            conflict_type="budget",
                            req_ids=tuple(sorted(set(entity_req_origins[cid]))),
                            message=f"Conflicting mass on '{cid}': {existing['mass_kg']} kg vs {mass_kg} kg.",
                        )
                    )
                else:
                    existing["mass_kg"] = mass_kg
            if power_draw_w is not None:
                if existing["power_draw_w"] is not None and abs(existing["power_draw_w"] - power_draw_w) > 1e-9:
                    conflicts.append(
                        GraphConflict(
                            conflict_type="budget",
                            req_ids=tuple(sorted(set(entity_req_origins[cid]))),
                            message=f"Conflicting powerDraw on '{cid}': {existing['power_draw_w']} W vs {power_draw_w} W.",
                        )
                    )
                else:
                    existing["power_draw_w"] = power_draw_w
            if resolved_sw_id and not existing["switch_id"]:
                existing["switch_id"] = resolved_sw_id
            if ch_a is not None and existing["channel_a"] is None:
                existing["channel_a"] = ch_a
                existing["channel_b"] = ch_b

        return cid

    def _add_port_usage(owner_def: str, port_name: str, port_def: str, is_conjugated: bool, req_id: str) -> None:
        key = (owner_def, port_name)
        if key in part_ports:
            existing = part_ports[key]
            if existing.is_conjugated != is_conjugated or existing.port_def != port_def:
                conflicts.append(
                    GraphConflict(
                        conflict_type="port_direction",
                        req_ids=(req_id,),
                        message=(
                            f"Port conflict on {owner_def}::{port_name}: "
                            f"({existing.port_def}, conj={existing.is_conjugated}) vs "
                            f"({port_def}, conj={is_conjugated})."
                        ),
                    )
                )
            return
        part_ports[key] = GraphPortUsage(
            owner_def=owner_def,
            port_name=port_name,
            port_def=port_def,
            is_conjugated=is_conjugated,
        )

    def _soi_internal_path(cid: str) -> str:
        ent = entities[cid]
        if ent["role"] == "soi":
            return soi_usage_name
        parent = ent["parent_entity"]
        if parent and parent in entities and entities[parent]["role"] == "internal":
            return f"{_soi_internal_path(parent)}.{ent['usage_name']}"
        return ent["usage_name"]

    def _context_path(cid: str) -> str:
        ent = entities[cid]
        if ent["role"] == "soi":
            return soi_usage_name
        if ent["role"] == "external":
            return ent["usage_name"]
        return f"{soi_usage_name}.{_soi_internal_path(cid)}"

    # Always ensure SoI exists in registry
    _register_entity(soi_canonical, req_id="BASELINE", role="soi", library_type="SystemOfInterest")

    # Sort bundles deterministically by req_id before processing
    ordered_bundles = sorted(baseline.bundles, key=lambda b: b.req_id)

    # Pass 1: Register all Requirements + EntityClaims (so parent hosting & roles are resolved before flows/constraints)
    bundle_primary_rule: dict[str, str] = {}
    for bundle in ordered_bundles:
        req_dir = adt.evaluate_requirement_meta(
            req_id=bundle.req_id,
            has_parent=bundle.parent_req_id is not None,
            dal=bundle.dal,
        )
        directives.append(req_dir)
        bundle_primary_rule[bundle.req_id] = req_dir.rule_id

        for claim in bundle.claims:
            if isinstance(claim, EntityClaim):
                try:
                    d = adt.evaluate_claim(claim, req_id=bundle.req_id, req_dal=bundle.dal)
                    directives.append(d)
                except UnmappedPatternError as exc:
                    if strict_adt:
                        raise
                    unmapped.append(exc.record)
                    continue
                _register_entity(
                    claim.name,
                    req_id=bundle.req_id,
                    role=claim.role,
                    library_type=claim.library_type,
                    parent_entity=claim.parent_entity,
                    processing_latency_ms=claim.processing_latency_ms,
                    mass_kg=claim.mass_kg,
                    power_draw_w=claim.power_draw_w,
                    switch_id=claim.switch_id,
                    channel=claim.channel,
                )

    # Pass 2: Evaluate & assemble Interfaces, Behaviors, Constraints, Verifications, Satisfy, Derive
    used_ver_def_names: set[str] = set()
    used_ver_usage_names: set[str] = set()

    def _reserve_unique_ver_names(raw_name: str, req_def_name: str) -> tuple[str, str]:
        v_def = _to_pascal(raw_name)
        v_usage = _to_camel(raw_name)
        if v_def in used_ver_def_names or v_usage in used_ver_usage_names:
            v_def = f"{v_def}_{req_def_name}"
            v_usage = f"{v_usage}_{req_def_name}"
        used_ver_def_names.add(v_def)
        used_ver_usage_names.add(v_usage)
        return v_def, v_usage

    for bundle in ordered_bundles:
        req_def_name, req_usage_name = _safe_req_names(bundle.req_id)
        primary_rule_id = bundle_primary_rule[bundle.req_id]
        has_explicit_verification = False
        candidate_satisfier: str | None = (
            _canonicalize_name(bundle.satisfied_by, alias_map) if bundle.satisfied_by else None
        )

        for claim in bundle.claims:
            if isinstance(claim, EntityClaim):
                ent_cid = _canonicalize_name(claim.name, alias_map)
                if candidate_satisfier is None and entities.get(ent_cid, {}).get("role") == "internal":
                    candidate_satisfier = ent_cid
                continue

            try:
                directive = adt.evaluate_claim(claim, req_id=bundle.req_id, req_dal=bundle.dal)
                directives.append(directive)
                # Use the most specific architectural mapping rule as requirement provenance rule_id
                if isinstance(claim, (InterfaceFlowClaim, ConstraintClaim)):
                    primary_rule_id = directive.rule_id
            except UnmappedPatternError as exc:
                if strict_adt:
                    raise
                unmapped.append(exc.record)
                continue

            if isinstance(claim, InterfaceFlowClaim):
                src_cid = _register_entity(claim.source_entity, req_id=bundle.req_id)
                dst_cid = _register_entity(claim.target_entity, req_id=bundle.req_id)

                # Guard against invalid SoI self-reference inside part def SoI (CRITICAL-2a)
                if src_cid == soi_canonical or dst_cid == soi_canonical:
                    conflicts.append(
                        GraphConflict(
                            conflict_type="boundary",
                            req_ids=(bundle.req_id,),
                            message=(
                                f"Flow '{claim.flow_id}' references System-of-Interest '{soi_canonical}' "
                                f"directly as endpoint ({src_cid} -> {dst_cid}); specify concrete internal/external entities."
                            ),
                        )
                    )
                    continue

                if candidate_satisfier is None:
                    candidate_satisfier = dst_cid if entities[src_cid]["role"] == "external" else src_cid

                payload_name = _to_pascal(claim.payload)
                item_field = _port_item_field(payload_name)
                port_def_name = _to_pascal(claim.port_type_name) if claim.port_type_name else _default_port_def_name(payload_name)
                src_ent = entities[src_cid]
                dst_ent = entities[dst_cid]
                is_boundary = (
                    claim.is_boundary_crossing
                    or src_ent["role"] == "external"
                    or dst_ent["role"] == "external"
                )

                if payload_name not in items:
                    items[payload_name] = GraphItemDef(
                        name=payload_name,
                        supertype=None if is_boundary else "ARINC664Frame",
                    )
                if port_def_name not in port_defs:
                    port_defs[port_def_name] = GraphPortDef(
                        name=port_def_name,
                        item_name=item_field,
                        item_type=payload_name,
                        supertype=None if is_boundary else "ARINC664Port",
                    )

                logical_fid = _to_camel(claim.flow_id)

                # Case A1: Inbound External Actor -> Internal LRU crossing SoI boundary port (`bind` + context flow)
                if is_boundary and src_ent["role"] == "external" and dst_ent["role"] == "internal":
                    ext_port = f"{item_field}Out"
                    soi_port = f"{item_field}BoundaryIn"
                    dst_port = f"{item_field}In"

                    _add_port_usage(src_ent["def_name"], ext_port, port_def_name, False, bundle.req_id)
                    _add_port_usage(soi_def_name, soi_port, port_def_name, True, bundle.req_id)
                    _add_port_usage(dst_ent["def_name"], dst_port, port_def_name, True, bundle.req_id)

                    dst_internal = _soi_internal_path(dst_cid)
                    bindings[(soi_port, dst_internal, dst_port)] = GraphBinding(
                        soi_port=soi_port,
                        internal_part_path=dst_internal,
                        internal_port=dst_port,
                    )

                    ctx_src = f"{src_ent['usage_name']}.{ext_port}"
                    ctx_dst = f"{soi_usage_name}.{soi_port}"
                    connections[("context", ctx_src, ctx_dst)] = GraphConnection(
                        scope="context", source_path=ctx_src, target_path=ctx_dst
                    )
                    flows[logical_fid] = GraphFlow(
                        scope="context",
                        flow_name=logical_fid,
                        payload=payload_name,
                        source_path=f"{ctx_src}.{item_field}",
                        target_path=f"{ctx_dst}.{item_field}",
                        dal=None,
                        source_req_id=bundle.req_id,
                        logical_flow_id=logical_fid,
                    )
                    continue

                # Case A2: Outbound Internal LRU -> External Actor crossing SoI boundary port (HIGH-2)
                if is_boundary and dst_ent["role"] == "external" and src_ent["role"] == "internal":
                    src_port = f"{item_field}Out"
                    soi_port = f"{item_field}BoundaryOut"
                    ext_port = f"{item_field}In"

                    _add_port_usage(src_ent["def_name"], src_port, port_def_name, False, bundle.req_id)
                    _add_port_usage(soi_def_name, soi_port, port_def_name, False, bundle.req_id)
                    _add_port_usage(dst_ent["def_name"], ext_port, port_def_name, True, bundle.req_id)

                    src_internal = _soi_internal_path(src_cid)
                    bindings[(soi_port, src_internal, src_port)] = GraphBinding(
                        soi_port=soi_port,
                        internal_part_path=src_internal,
                        internal_port=src_port,
                    )

                    ctx_src = f"{soi_usage_name}.{soi_port}"
                    ctx_dst = f"{dst_ent['usage_name']}.{ext_port}"
                    connections[("context", ctx_src, ctx_dst)] = GraphConnection(
                        scope="context", source_path=ctx_src, target_path=ctx_dst
                    )
                    flows[logical_fid] = GraphFlow(
                        scope="context",
                        flow_name=logical_fid,
                        payload=payload_name,
                        source_path=f"{ctx_src}.{item_field}",
                        target_path=f"{ctx_dst}.{item_field}",
                        dal=None,
                        source_req_id=bundle.req_id,
                        logical_flow_id=logical_fid,
                    )
                    continue

                # Case B: Internal ARINC 664 switched flow (Dual-Channel or Single-Channel)
                sw_a_cid = _register_entity(claim.channel_a_switch, req_id=bundle.req_id, library_type="ACS", channel="ChannelA") if claim.channel_a_switch else None
                sw_b_cid = _register_entity(claim.channel_b_switch, req_id=bundle.req_id, library_type="ACS", channel="ChannelB") if claim.channel_b_switch else None

                if claim.dal in ("DAL-A", "DAL-B") and sw_a_cid and (not sw_b_cid or sw_a_cid == sw_b_cid):
                    conflicts.append(
                        GraphConflict(
                            conflict_type="redundancy",
                            req_ids=(bundle.req_id,),
                            message=(
                                f"{claim.dal} flow '{claim.flow_id}' lacks two distinct switches "
                                f"(switchA={sw_a_cid}, switchB={sw_b_cid})."
                            ),
                        )
                    )

                src_path = _soi_internal_path(src_cid)
                dst_path = _soi_internal_path(dst_cid)
                base_flow = logical_fid

                if sw_a_cid is not None:
                    sw_a_ent = entities[sw_a_cid]
                    sw_a_path = _soi_internal_path(sw_a_cid)
                    sw_in_port = f"{item_field}In"
                    sw_out_port = f"{item_field}Out"
                    src_port_a = f"{item_field}OutA"
                    dst_port_a = f"{item_field}InA"

                    _add_port_usage(src_ent["def_name"], src_port_a, port_def_name, False, bundle.req_id)
                    _add_port_usage(sw_a_ent["def_name"], sw_in_port, port_def_name, True, bundle.req_id)
                    _add_port_usage(sw_a_ent["def_name"], sw_out_port, port_def_name, False, bundle.req_id)
                    _add_port_usage(dst_ent["def_name"], dst_port_a, port_def_name, True, bundle.req_id)

                    has_ch_b = sw_b_cid is not None
                    sw_a_id = sw_a_ent["switch_id"] or sw_a_cid
                    sw_b_id = (entities[sw_b_cid]["switch_id"] or sw_b_cid) if sw_b_cid else ""

                    # Channel A connections & flows
                    c1 = (f"{src_path}.{src_port_a}", f"{sw_a_path}.{sw_in_port}")
                    c2 = (f"{sw_a_path}.{sw_out_port}", f"{dst_path}.{dst_port_a}")
                    connections[("soi", c1[0], c1[1])] = GraphConnection(scope="soi", source_path=c1[0], target_path=c1[1])
                    connections[("soi", c2[0], c2[1])] = GraphConnection(scope="soi", source_path=c2[0], target_path=c2[1])

                    fl_a_in = f"{base_flow}ChAIn"
                    fl_a_out = f"{base_flow}ChAOut"
                    flows[fl_a_in] = GraphFlow(
                        scope="soi",
                        flow_name=fl_a_in,
                        payload=payload_name,
                        source_path=f"{c1[0]}.{item_field}",
                        target_path=f"{c1[1]}.{item_field}",
                        dal=claim.dal,
                        channel_a=True,
                        channel_b=has_ch_b,
                        switch_a=sw_a_id,
                        switch_b=sw_b_id,
                        source_req_id=bundle.req_id,
                        logical_flow_id=base_flow,
                    )
                    flows[fl_a_out] = GraphFlow(
                        scope="soi",
                        flow_name=fl_a_out,
                        payload=payload_name,
                        source_path=f"{c2[0]}.{item_field}",
                        target_path=f"{c2[1]}.{item_field}",
                        dal=claim.dal,
                        channel_a=True,
                        channel_b=has_ch_b,
                        switch_a=sw_a_id,
                        switch_b=sw_b_id,
                        source_req_id=bundle.req_id,
                        logical_flow_id=base_flow,
                    )

                    # Channel B connections & flows (if specified)
                    if sw_b_cid is not None:
                        sw_b_ent = entities[sw_b_cid]
                        sw_b_path = _soi_internal_path(sw_b_cid)
                        src_port_b = f"{item_field}OutB"
                        dst_port_b = f"{item_field}InB"

                        _add_port_usage(src_ent["def_name"], src_port_b, port_def_name, False, bundle.req_id)
                        _add_port_usage(sw_b_ent["def_name"], sw_in_port, port_def_name, True, bundle.req_id)
                        _add_port_usage(sw_b_ent["def_name"], sw_out_port, port_def_name, False, bundle.req_id)
                        _add_port_usage(dst_ent["def_name"], dst_port_b, port_def_name, True, bundle.req_id)

                        c3 = (f"{src_path}.{src_port_b}", f"{sw_b_path}.{sw_in_port}")
                        c4 = (f"{sw_b_path}.{sw_out_port}", f"{dst_path}.{dst_port_b}")
                        connections[("soi", c3[0], c3[1])] = GraphConnection(scope="soi", source_path=c3[0], target_path=c3[1])
                        connections[("soi", c4[0], c4[1])] = GraphConnection(scope="soi", source_path=c4[0], target_path=c4[1])

                        fl_b_in = f"{base_flow}ChBIn"
                        fl_b_out = f"{base_flow}ChBOut"
                        flows[fl_b_in] = GraphFlow(
                            scope="soi",
                            flow_name=fl_b_in,
                            payload=payload_name,
                            source_path=f"{c3[0]}.{item_field}",
                            target_path=f"{c3[1]}.{item_field}",
                            dal=claim.dal,
                            channel_a=True,
                            channel_b=True,
                            switch_a=sw_a_id,
                            switch_b=sw_b_id,
                            source_req_id=bundle.req_id,
                            logical_flow_id=base_flow,
                        )
                        flows[fl_b_out] = GraphFlow(
                            scope="soi",
                            flow_name=fl_b_out,
                            payload=payload_name,
                            source_path=f"{c4[0]}.{item_field}",
                            target_path=f"{c4[1]}.{item_field}",
                            dal=claim.dal,
                            channel_a=True,
                            channel_b=True,
                            switch_a=sw_a_id,
                            switch_b=sw_b_id,
                            source_req_id=bundle.req_id,
                            logical_flow_id=base_flow,
                        )
                else:
                    # Direct point-to-point internal flow (no switch)
                    src_port = f"{item_field}Out"
                    dst_port = f"{item_field}In"
                    _add_port_usage(src_ent["def_name"], src_port, port_def_name, False, bundle.req_id)
                    _add_port_usage(dst_ent["def_name"], dst_port, port_def_name, True, bundle.req_id)
                    p1, p2 = f"{src_path}.{src_port}", f"{dst_path}.{dst_port}"
                    connections[("soi", p1, p2)] = GraphConnection(scope="soi", source_path=p1, target_path=p2)
                    flows[base_flow] = GraphFlow(
                        scope="soi",
                        flow_name=base_flow,
                        payload=payload_name,
                        source_path=f"{p1}.{item_field}",
                        target_path=f"{p2}.{item_field}",
                        dal=None,
                        source_req_id=bundle.req_id,
                        logical_flow_id=base_flow,
                    )

            elif isinstance(claim, BehaviorStateClaim):
                alloc_cid = _register_entity(claim.allocated_to, req_id=bundle.req_id)
                if candidate_satisfier is None and entities[alloc_cid]["role"] == "internal":
                    candidate_satisfier = alloc_cid
                def_name = _to_pascal(claim.name)
                usage_name = _to_camel(claim.name)
                if claim.behavior_kind == "state":
                    substates = tuple(claim.states) if claim.states else ("Normal", "Active")
                    logical_states[def_name] = GraphState(
                        def_name=def_name,
                        usage_name=usage_name,
                        states=substates,
                        allocated_to=alloc_cid,
                    )
                else:
                    logical_actions[def_name] = GraphAction(
                        def_name=def_name,
                        usage_name=usage_name,
                        allocated_to=alloc_cid,
                    )
                phys_target = _context_path(alloc_cid)
                allocations[(f"{logical_container_name}.{usage_name}", phys_target)] = GraphAllocation(
                    logical_member=f"{logical_container_name}.{usage_name}",
                    physical_target_path=phys_target,
                    source_req_id=bundle.req_id,
                )

            elif isinstance(claim, ConstraintClaim):
                c_usage = _to_camel(claim.name)
                op_suffix = OP_NAME_SUFFIX.get(claim.operator, "Cmp")
                c_def = f"{_to_pascal(claim.metric)}{op_suffix}BudgetConstraint"
                attr_name = "processingLatency" if claim.metric == "latency" else (
                    "mass" if claim.metric == "mass" else "powerDraw"
                )
                path_exprs: list[str] = []
                total_base = 0.0
                all_have_values = True
                for pe in claim.path_entities:
                    pe_cid = _register_entity(pe, req_id=bundle.req_id)
                    if pe_cid == soi_canonical or entities[pe_cid]["role"] != "internal":
                        conflicts.append(
                            GraphConflict(
                                conflict_type="budget",
                                req_ids=(bundle.req_id,),
                                message=(
                                    f"Constraint '{c_usage}' references non-internal entity '{pe_cid}'; "
                                    f"quantitative path attributes must target internal LRUs/switches."
                                ),
                            )
                        )
                        continue
                    path_exprs.append(f"{_soi_internal_path(pe_cid)}.{attr_name}")
                    if claim.metric == "latency":
                        val_ms = entities[pe_cid]["processing_latency_ms"]
                        if val_ms is None:
                            all_have_values = False
                        else:
                            total_base += Quantity(val_ms, "ms", "duration").base_value
                    elif claim.metric == "mass":
                        val_kg = entities[pe_cid]["mass_kg"]
                        if val_kg is None:
                            all_have_values = False
                        else:
                            total_base += Quantity(val_kg, "kg", "mass").base_value
                    elif claim.metric == "power":
                        val_w = entities[pe_cid]["power_draw_w"]
                        if val_w is None:
                            all_have_values = False
                        else:
                            total_base += Quantity(val_w, "W", "power").base_value

                # Guard against empty path_entities producing invalid `actualValue = ;` (HIGH-4)
                if not path_exprs:
                    conflicts.append(
                        GraphConflict(
                            conflict_type="budget",
                            req_ids=(bundle.req_id,),
                            message=(
                                f"Constraint '{c_usage}' has no valid internal path_entities; "
                                f"skipped emission to preserve SysML v2 syntax integrity."
                            ),
                        )
                    )
                    continue

                target_fid = _to_camel(claim.target_flow_id) if claim.target_flow_id else None
                constraints[c_usage] = GraphConstraint(
                    def_name=c_def,
                    usage_name=c_usage,
                    metric=claim.metric,
                    operator=claim.operator,
                    path_expr_parts=tuple(path_exprs),
                    limit_value=claim.limit_value,
                    limit_unit=claim.limit_unit,
                    source_req_id=bundle.req_id,
                    target_flow_id=target_fid,
                )

                # Unit-aware quantitative rollup calculation
                if all_have_values and path_exprs and claim.limit_unit in UNIT_TABLE:
                    dim, factor, sym = UNIT_TABLE[claim.limit_unit]
                    actual_in_unit = total_base / factor
                    eps = 1e-9
                    if claim.operator == "<=":
                        ok = actual_in_unit <= claim.limit_value + eps
                        margin = claim.limit_value - actual_in_unit
                    elif claim.operator == "<":
                        ok = actual_in_unit < claim.limit_value - eps
                        margin = claim.limit_value - actual_in_unit
                    elif claim.operator == ">=":
                        ok = actual_in_unit >= claim.limit_value - eps
                        margin = actual_in_unit - claim.limit_value
                    elif claim.operator == ">":
                        ok = actual_in_unit > claim.limit_value + eps
                        margin = actual_in_unit - claim.limit_value
                    else:
                        ok = abs(actual_in_unit - claim.limit_value) <= eps
                        margin = claim.limit_value - actual_in_unit

                    math_rollups[c_usage] = GraphMathRollup(
                        constraint_name=c_usage,
                        source_req_id=bundle.req_id,
                        actual_value=round(actual_in_unit, 6),
                        limit_value=claim.limit_value,
                        unit=sym,
                        margin=round(margin, 6),
                        passed=ok,
                    )
                    if not ok:
                        conflicts.append(
                            GraphConflict(
                                conflict_type="budget",
                                req_ids=(bundle.req_id,),
                                message=(
                                    f"Budget constraint '{c_usage}' violated: actual {actual_in_unit:g} {sym} "
                                    f"fails {claim.operator} {claim.limit_value:g} {sym} (margin {margin:g} {sym})."
                                ),
                            )
                        )

            elif isinstance(claim, VerificationClaim):
                if not has_explicit_verification:
                    has_explicit_verification = True
                    v_def, v_usage = _reserve_unique_ver_names(claim.verification_name, req_def_name)
                    verifications[req_usage_name] = GraphVerification(
                        def_name=v_def,
                        usage_name=v_usage,
                        req_usage_name=req_usage_name,
                        method=claim.method,
                        dal=claim.dal,
                    )

        # Requirement + Provenance
        prov = GraphProvenance(
            req_id=bundle.req_id,
            req_version=baseline.req_version,
            source_text_hash=bundle.source_text_hash,
            rule_id=primary_rule_id,
            approver_id=baseline.reviewer_id,
            approval_timestamp=baseline.timestamp,
            rationale=baseline.rationale or "Approved via Gate 1",
        )
        provenance_map[bundle.req_id] = prov
        requirements[bundle.req_id] = GraphRequirement(
            req_id=bundle.req_id,
            def_name=req_def_name,
            usage_name=req_usage_name,
            doc_text=bundle.raw_text,
            dal=bundle.dal,
            verification_method=bundle.verification_method,
            owner=bundle.owner,
            parent_req_id=bundle.parent_req_id,
            provenance=prov,
        )

        # Satisfy link (always evaluated through ADT)
        sat_dir = adt.evaluate_satisfy(req_id=bundle.req_id, dal=bundle.dal)
        directives.append(sat_dir)
        sat_cid = candidate_satisfier if (candidate_satisfier and candidate_satisfier in entities) else soi_canonical
        sat_path = _context_path(sat_cid)
        satisfies[(req_usage_name, sat_path)] = GraphSatisfy(
            req_usage_name=req_usage_name,
            satisfying_path=sat_path,
        )

        # Ensure V-Model Verification closure for every requirement
        if not has_explicit_verification:
            auto_ver_claim = VerificationClaim(
                verification_name=f"Verify{req_def_name}",
                method=bundle.verification_method,
                dal=bundle.dal,
            )
            v_dir = adt.evaluate_claim(auto_ver_claim, req_id=bundle.req_id, req_dal=bundle.dal)
            directives.append(v_dir)
            v_def, v_usage = _reserve_unique_ver_names(auto_ver_claim.verification_name, req_def_name)
            verifications[req_usage_name] = GraphVerification(
                def_name=v_def,
                usage_name=v_usage,
                req_usage_name=req_usage_name,
                method=bundle.verification_method,
                dal=bundle.dal,
            )

    # Pass 3: Wire parent -> child requirement `#derivation connection` links
    for req in requirements.values():
        if req.parent_req_id and req.parent_req_id in requirements:
            parent_usage = requirements[req.parent_req_id].usage_name
            derivations[(parent_usage, req.usage_name)] = GraphDerivation(
                parent_usage=parent_usage,
                child_usage=req.usage_name,
            )

    # Freeze into lexicographically sorted SemanticModelGraph
    context_actors = tuple(
        GraphEntity(**entities[cid])
        for cid in sorted(entities)
        if entities[cid]["role"] == "external"
    )
    physical_parts = tuple(
        GraphEntity(**entities[cid])
        for cid in sorted(entities)
        if entities[cid]["role"] == "internal"
    )

    graph = SemanticModelGraph(
        package_name=baseline.package_name,
        soi_name=soi_canonical,
        soi_def_name=soi_def_name,
        soi_usage_name=soi_usage_name,
        context_usage_name=context_usage_name,
        logical_container_name=logical_container_name,
        req_version=baseline.req_version,
        reviewer_id=baseline.reviewer_id,
        approval_timestamp=baseline.timestamp,
        rationale=baseline.rationale or "Approved via Gate 1",
        context_actors=context_actors,
        physical_parts=physical_parts,
        items=tuple(items[k] for k in sorted(items)),
        port_defs=tuple(port_defs[k] for k in sorted(port_defs)),
        part_ports=tuple(part_ports[k] for k in sorted(part_ports)),
        bindings=tuple(bindings[k] for k in sorted(bindings)),
        connections=tuple(connections[k] for k in sorted(connections)),
        flows=tuple(flows[k] for k in sorted(flows)),
        logical_states=tuple(logical_states[k] for k in sorted(logical_states)),
        logical_actions=tuple(logical_actions[k] for k in sorted(logical_actions)),
        allocations=tuple(allocations[k] for k in sorted(allocations)),
        requirements=tuple(requirements[k] for k in sorted(requirements)),
        derivations=tuple(derivations[k] for k in sorted(derivations)),
        satisfies=tuple(satisfies[k] for k in sorted(satisfies)),
        constraints=tuple(constraints[k] for k in sorted(constraints)),
        verifications=tuple(verifications[k] for k in sorted(verifications)),
        provenance_records=tuple(provenance_map[k] for k in sorted(provenance_map)),
        math_rollups=tuple(math_rollups[k] for k in sorted(math_rollups)),
        conflicts=tuple(sorted(conflicts, key=lambda c: (c.conflict_type, c.req_ids, c.message))),
        directives_applied=tuple(
            sorted(
                {(d.rule_id, d.claim_type, d.sysml_construct): d for d in directives}.values(),
                key=lambda d: (d.rule_id, d.claim_type),
            )
        ),
    )
    return AssemblyResult(graph=graph, unmapped_patterns=unmapped, directives=directives)
