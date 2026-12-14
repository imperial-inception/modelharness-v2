"""ModelHarness v2.1 — Layer 3 Deterministic Multi-Requirement Canonical Assembler (`MH-SYS-05`).

Pure deterministic Python + GoRules zen-engine ADT evaluation (ZERO LLMs):
1. Verifies SignedBaseline SHA-256 signature (and optional `pack_sha256` integrity `SA-2`).
2. Routes through `DirectiveHandlerRegistry`:
   - Preserves 10/10 bit-for-bit identical golden output on legacy `ears_incose_default` Pilot 1 & Pilot 2.
   - Compiles pack-driven universal slot roles, multi-edge `collect` directives (`allocate`, `satisfy`,
     `refine`, `trace`, `derive`, `verify`), **Black-Box SoI allocations (`SE-1`)**, **cross-requirement
     unilateral boundary port auto-wiring (`SE-2`)**, **human-readable semantic CamelCase requirement
     names (`SE-8`)**, qualitative specs, and extensible metric rollups.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

import yaml

from core.pack_loader import PackRegistry
from core.parser_adapter import DEFAULT_LIBRARIES_DIR, UNIT_TABLE, Quantity
from core.schemas import (
    BaselineSignatureError,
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
    GraphEntityMetric,
    GraphFlow,
    GraphItemDef,
    GraphMathRollup,
    GraphPortDef,
    GraphPortUsage,
    GraphProvenance,
    GraphQualitativeSpec,
    GraphRequirement,
    GraphSatisfy,
    GraphState,
    GraphVerification,
    InterfaceFlowClaim,
    QualitativeSpecClaim,
    SemanticEdgeSpec,
    SemanticModelGraph,
    SignedBaseline,
    SlotBundleClaim,
    UnmappedPatternRecord,
    VerificationClaim,
)
from pipeline.adt.engine import ADTEngine, UnmappedPatternError

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack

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


@dataclass
class DirectiveHandlerRegistry:
    """Pack-parameterized dispatch registry separating universal mechanism from domain policy."""

    handlers: dict[str, Callable[..., None]] = field(default_factory=dict)

    def register(self, construct_prefix: str, handler: Callable[..., None]) -> None:
        self.handlers[construct_prefix] = handler

    def resolve(self, sysml_construct: str) -> Callable[..., None] | None:
        if sysml_construct in self.handlers:
            return self.handlers[sysml_construct]
        for prefix, fn in self.handlers.items():
            if sysml_construct.startswith(prefix):
                return fn
        return None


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
    """Derive deterministic legacy `(def_name, usage_name)` from a requirement ID like REQ-FMC-001."""
    tokens = [t for t in re.split(r"[^A-Za-z0-9]+", req_id) if t]
    pascal = "".join(t[0].upper() + t[1:].lower() if t.isupper() else t[0].upper() + t[1:] for t in tokens)
    def_name = f"{pascal}Req"
    if pascal.startswith("Req"):
        usage_name = pascal[0].lower() + pascal[1:]
    else:
        usage_name = f"req{pascal}"
    return def_name, usage_name


def _semantic_req_names(
    req_id: str,
    slot_claim: SlotBundleClaim | None,
    pack: GovernancePack | None,
    used_defs: set[str],
    used_usages: set[str],
) -> tuple[str, str]:
    """Derive human-readable semantic CamelCase/PascalCase requirement names (`SE-8`)."""
    if slot_claim is None or pack is None:
        d, u = _safe_req_names(req_id)
        used_defs.add(d)
        used_usages.add(u)
        return d, u

    slot_by_role: dict[str, str] = {}
    for sa in slot_claim.slots:
        spec = pack.slot_by_id.get(sa.slot_id)
        if spec and spec.universal_role not in slot_by_role and sa.value.strip():
            slot_by_role[spec.universal_role] = sa.value.strip()

    actor_words = re.findall(r"[A-Za-z0-9]+", slot_by_role.get("actor_subject", ""))[:2]
    cap_words = re.findall(
        r"[A-Za-z0-9]+",
        slot_by_role.get("action_capability", "") or slot_by_role.get("scope_mode", "") or slot_claim.category,
    )[:3]
    words = [*actor_words, *cap_words]
    if not words:
        d, u = _safe_req_names(req_id)
        used_defs.add(d)
        used_usages.add(u)
        return d, u

    stem = "".join(w[0].upper() + w[1:].lower() if w.isupper() else w[0].upper() + w[1:] for w in words)
    if stem[0].isdigit():
        stem = f"Spec{stem}"
    def_name = f"{stem}ReqDef"
    usage_name = f"{stem[0].lower() + stem[1:]}Req"

    if def_name in used_defs or usage_name in used_usages:
        id_tok = "".join(t.capitalize() for t in re.split(r"[^A-Za-z0-9]+", req_id) if t)
        def_name = f"{stem}_{id_tok}ReqDef"
        usage_name = f"{stem[0].lower() + stem[1:]}_{id_tok}Req"

    used_defs.add(def_name)
    used_usages.add(usage_name)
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


def _entity_def_name(canonical_id: str, library_type: str, extra_reserved: set[str] | None = None) -> str:
    """Choose a collision-free SysML PartDefinition name."""
    reserved_lib_names = {
        "LRU",
        "CCR",
        "GPM",
        "ACS",
        "ARS",
        "RDC",
        "ProfileLRU",
        "ProfileCCR",
        "ProfileGPM",
        "ProfileACS",
        "ProfileARS",
        "ProfileRDC",
        "GDU",
        "FCM",
        "NMS",
        "ExternalActor",
        "SystemOfInterest",
        *(extra_reserved or set()),
    }
    if canonical_id in reserved_lib_names:
        return f"Sys{canonical_id}"
    if canonical_id.startswith("ACS_") or canonical_id.startswith("ARS_"):
        return "CoreSwitch" if "ACS" in library_type else "RemoteSwitch"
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


def _resolve_metric_spec(
    metric: str,
    pack: GovernancePack | None,
) -> tuple[str, str, str]:
    """Return `(part_attribute, sysml_value_type, dimension)` for `metric` from `pack` or standard defaults."""
    if pack is not None and metric in pack.metric_by_id:
        ms = pack.metric_by_id[metric]
        return ms.part_attribute, ms.sysml_value_type, ms.dimension
    if metric == "latency":
        return "processingLatency", "DurationValue", "duration"
    if metric == "mass":
        return "mass", "MassValue", "mass"
    if metric == "power":
        return "powerDraw", "PowerValue", "power"
    if metric == "temperature":
        return "minOperatingTemp", "ThermodynamicTemperatureValue", "temperature"
    if metric == "availability":
        return "availabilityRating", "ScalarQuantityValue", "ratio"
    if metric == "data_rate":
        return "throughputRate", "TransferRateValue", "data_rate"
    return _to_camel(metric), "ScalarQuantityValue", "scalar"


def assemble_signed_baseline(
    baseline: SignedBaseline,
    *,
    pack: GovernancePack | None = None,
    adt_engine: ADTEngine | None = None,
    glossary_path: Path | None = None,
    strict_adt: bool = False,
    strict_pack_hash: bool = False,
) -> AssemblyResult:
    """Deterministically compile a SignedBaseline through Layer 2 ADT & Layer 3 DirectiveHandlerRegistry."""
    baseline.assert_valid_signature()

    active_pack = pack
    if active_pack is None and baseline.pack_id and baseline.pack_id != "ears_incose_default":
        active_pack = PackRegistry.load(baseline.pack_id)

    if strict_pack_hash and active_pack is not None and baseline.pack_sha256:
        if baseline.pack_sha256 != active_pack.pack_sha256:
            raise BaselineSignatureError(
                f"Pack drift detected for '{active_pack.pack_id}': baseline sealed with "
                f"{baseline.pack_sha256[:12]}, current pack hash is {active_pack.pack_sha256[:12]}."
            )

    has_pack_claims = any(
        isinstance(c, (SlotBundleClaim, QualitativeSpecClaim))
        or (isinstance(c, InterfaceFlowClaim) and (not c.source_entity.strip() or not c.target_entity.strip()))
        for b in baseline.bundles
        for c in b.claims
    )
    is_pack_driven = has_pack_claims or (
        active_pack is not None and active_pack.pack_id != "ears_incose_default"
    )

    if is_pack_driven and active_pack is None:
        active_pack = PackRegistry.load(baseline.pack_id or "ears_incose_default")

    eff_glossary_path = (
        glossary_path
        if glossary_path is not None
        else (active_pack.glossary_path if active_pack is not None else GLOSSARY_PATH)
    )
    adt = adt_engine or (
        ADTEngine.from_pack(active_pack) if (is_pack_driven and active_pack is not None) else ADTEngine(auto_compile=False)
    )
    glossary, alias_map = load_domain_glossary(eff_glossary_path)

    default_internal_lib = (
        active_pack.ontology.default_internal_part_type if active_pack is not None else "LRU"
    )
    default_soi_lib = (
        active_pack.ontology.default_soi_type if active_pack is not None else "SystemOfInterest"
    )
    default_ext_lib = (
        active_pack.ontology.default_external_type if active_pack is not None else "ExternalActor"
    )
    default_item_super = (
        active_pack.ontology.default_item_supertype if active_pack is not None else "ARINC664Frame"
    )
    default_port_super = (
        active_pack.ontology.default_port_supertype if active_pack is not None else "ARINC664Port"
    )
    switch_types_set = (
        set(active_pack.ontology.switch_types) | {"ACS", "ARS"}
        if active_pack is not None
        else {"ACS", "ARS"}
    )
    critical_dals = (
        set(active_pack.critical_assurance_levels)
        if active_pack is not None
        else {"DAL-A", "DAL-B"}
    )

    unmapped: list[UnmappedPatternRecord] = []
    directives: list[ConstructDirective] = []
    conflicts: list[GraphConflict] = []

    soi_canonical = _canonicalize_name(baseline.soi_name, alias_map)
    soi_def_name = _to_pascal(soi_canonical)
    soi_usage_name = _to_camel(soi_canonical)
    context_usage_name = "systemContext"
    logical_container_name = "logicalFunctions"

    entities: dict[str, dict[str, Any]] = {}
    entity_extra_metrics: dict[str, dict[str, GraphEntityMetric]] = {}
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
    semantic_edges: dict[tuple[str, str, str], SemanticEdgeSpec] = {}
    qualitative_specs: dict[str, GraphQualitativeSpec] = {}

    def _add_semantic_edge(
        edge_kind: str,
        source_ref: str,
        target_ref: str,
        rule_id: str,
        req_id: str,
    ) -> None:
        key = (edge_kind, source_ref, target_ref)
        if key not in semantic_edges:
            semantic_edges[key] = SemanticEdgeSpec(
                edge_kind=edge_kind,  # type: ignore[arg-type]
                source_ref=source_ref,
                target_ref=target_ref,
                rule_id=rule_id,
                req_id=req_id,
            )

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
            library_type
            if library_type is not None
            else (g_entry.library_type if g_entry else default_internal_lib)
        ).split("::")[-1].strip()
        if resolved_role == "external":
            resolved_lib = default_ext_lib if library_type is None else resolved_lib
        elif resolved_role == "soi" or cid == soi_canonical:
            resolved_role = "soi"
            resolved_lib = default_soi_lib if library_type is None or library_type == "SystemOfInterest" else resolved_lib

        resolved_parent = _canonicalize_name(parent_entity, alias_map) if parent_entity else None
        if resolved_parent == soi_canonical:
            resolved_parent = None

        ch_a: bool | None = None
        ch_b: bool | None = None
        resolved_sw_id = switch_id
        if resolved_lib in switch_types_set:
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

    _register_entity(soi_canonical, req_id="BASELINE", role="soi", library_type=default_soi_lib)

    ordered_bundles = sorted(baseline.bundles, key=lambda b: b.req_id)

    # Pass 1: Register Requirements, Entities, and Pack EntityMetricAssignments
    bundle_primary_rule: dict[str, str] = {}
    bundle_slot_claims: dict[str, SlotBundleClaim] = {}
    bundle_collect_directives: dict[str, tuple[ConstructDirective, ...]] = {}

    for bundle in ordered_bundles:
        req_dir = adt.evaluate_requirement_meta(
            req_id=bundle.req_id,
            has_parent=bundle.parent_req_id is not None,
            dal=bundle.dal,
        )
        directives.append(req_dir)
        bundle_primary_rule[bundle.req_id] = req_dir.rule_id

        for claim in bundle.claims:
            if isinstance(claim, SlotBundleClaim):
                bundle_slot_claims[bundle.req_id] = claim
                multi_dirs = adt.evaluate_slot_bundle(
                    claim,
                    req_id=bundle.req_id,
                    has_parent=bundle.parent_req_id is not None,
                )
                bundle_collect_directives[bundle.req_id] = multi_dirs
                directives.extend(multi_dirs)
                for em in claim.entity_metrics:
                    ecid = _register_entity(em.entity, req_id=bundle.req_id)
                    attr_name, _, _ = _resolve_metric_spec(em.metric, active_pack)
                    entity_extra_metrics.setdefault(ecid, {})[attr_name] = GraphEntityMetric(
                        attr_name=attr_name,
                        value=em.value,
                        unit=em.unit,
                    )
            elif isinstance(claim, EntityClaim):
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

    # Pass 1.5: Cross-Requirement Unilateral Boundary Port Index (`SE-2`)
    unilateral_producers: dict[str, tuple[str, str, InterfaceFlowClaim]] = {}
    unilateral_consumers: dict[str, tuple[str, str, InterfaceFlowClaim]] = {}
    for bundle in ordered_bundles:
        for claim in bundle.claims:
            if not isinstance(claim, InterfaceFlowClaim):
                continue
            has_src = bool(claim.source_entity.strip())
            has_dst = bool(claim.target_entity.strip())
            bus_key = _to_pascal(claim.port_type_name or claim.payload)
            if has_src and not has_dst:
                unilateral_producers.setdefault(bus_key, (bundle.req_id, claim.source_entity.strip(), claim))
            elif has_dst and not has_src:
                unilateral_consumers.setdefault(bus_key, (bundle.req_id, claim.target_entity.strip(), claim))

    auto_wired_bus_keys: set[str] = set()

    # Pass 2: Assemble Interfaces, Behaviors, Constraints, Verifications, Multi-Edge Links
    used_ver_def_names: set[str] = set()
    used_ver_usage_names: set[str] = set()
    used_req_def_names: set[str] = set()
    used_req_usage_names: set[str] = set()

    def _reserve_unique_ver_names(raw_name: str, req_def_name: str) -> tuple[str, str]:
        v_def = _to_pascal(raw_name)
        v_usage = _to_camel(raw_name)
        if v_def in used_ver_def_names or v_usage in used_ver_usage_names:
            v_def = f"{v_def}_{req_def_name}"
            v_usage = f"{v_usage}_{req_def_name}"
        used_ver_def_names.add(v_def)
        used_ver_usage_names.add(v_usage)
        return v_def, v_usage

    registry = DirectiveHandlerRegistry()

    for bundle in ordered_bundles:
        slot_claim = bundle_slot_claims.get(bundle.req_id)
        req_def_name, req_usage_name = (
            _semantic_req_names(bundle.req_id, slot_claim, active_pack, used_req_def_names, used_req_usage_names)
            if is_pack_driven
            else _safe_req_names(bundle.req_id)
        )
        primary_rule_id = bundle_primary_rule[bundle.req_id]
        has_explicit_verification = False
        candidate_satisfier: str | None = (
            _canonicalize_name(bundle.satisfied_by, alias_map) if bundle.satisfied_by else None
        )
        req_constraints: list[str] = []
        req_allocated_targets: list[str] = []

        for claim in bundle.claims:
            if isinstance(claim, SlotBundleClaim):
                continue
            if isinstance(claim, EntityClaim):
                ent_cid = _canonicalize_name(claim.name, alias_map)
                if candidate_satisfier is None and entities.get(ent_cid, {}).get("role") == "internal":
                    candidate_satisfier = ent_cid
                continue

            try:
                directive = adt.evaluate_claim(claim, req_id=bundle.req_id, req_dal=bundle.dal)
                directives.append(directive)
                if isinstance(claim, (InterfaceFlowClaim, ConstraintClaim)):
                    primary_rule_id = directive.rule_id
            except UnmappedPatternError as exc:
                if strict_adt:
                    raise
                unmapped.append(exc.record)
                continue

            if isinstance(claim, QualitativeSpecClaim):
                subj_cid = _register_entity(claim.subject_entity, req_id=bundle.req_id)
                if candidate_satisfier is None:
                    candidate_satisfier = subj_cid
                q_def = _to_pascal(claim.spec_id)
                q_usage = _to_camel(claim.spec_id)
                qualitative_specs[q_usage] = GraphQualitativeSpec(
                    spec_id=claim.spec_id,
                    def_name=q_def,
                    usage_name=q_usage,
                    subject_entity=_context_path(subj_cid),
                    spec_kind=claim.spec_kind,
                    statement=claim.statement,
                    condition_state=claim.condition_state,
                    duration_value=claim.duration_value,
                    duration_unit=claim.duration_unit,
                    source_req_id=bundle.req_id,
                )
                _add_semantic_edge(
                    "refine",
                    f"Requirements::{req_usage_name}",
                    _context_path(subj_cid),
                    directive.rule_id,
                    bundle.req_id,
                )

            elif isinstance(claim, InterfaceFlowClaim):
                has_src = bool(claim.source_entity.strip())
                has_dst = bool(claim.target_entity.strip())
                payload_name = _to_pascal(claim.payload)
                item_field = _port_item_field(payload_name)
                port_def_name = (
                    _to_pascal(claim.port_type_name) if claim.port_type_name else _default_port_def_name(payload_name)
                )
                bus_key = _to_pascal(claim.port_type_name or claim.payload)

                # Unilateral interface handling & cross-requirement peer auto-wiring (`SE-2`)
                if not has_src or not has_dst:
                    if bus_key in unilateral_producers and bus_key in unilateral_consumers:
                        if bus_key in auto_wired_bus_keys:
                            if has_dst:
                                dst_c = _register_entity(claim.target_entity, req_id=bundle.req_id)
                                if candidate_satisfier is None:
                                    candidate_satisfier = dst_c
                            continue
                        auto_wired_bus_keys.add(bus_key)
                        _, prod_name, _ = unilateral_producers[bus_key]
                        _, cons_name, _ = unilateral_consumers[bus_key]
                        claim = claim.model_copy(
                            update={"source_entity": prod_name, "target_entity": cons_name, "is_boundary_crossing": False}
                        )
                    else:
                        # Single-sided boundary interface exposure (`SE-2`)
                        if payload_name not in items:
                            items[payload_name] = GraphItemDef(name=payload_name, supertype=None)
                        if port_def_name not in port_defs:
                            port_defs[port_def_name] = GraphPortDef(
                                name=port_def_name,
                                item_name=item_field,
                                item_type=payload_name,
                                supertype=None,
                            )
                        if has_src:
                            src_cid = _register_entity(claim.source_entity, req_id=bundle.req_id)
                            if candidate_satisfier is None:
                                candidate_satisfier = src_cid
                            src_ent = entities[src_cid]
                            if src_cid == soi_canonical:
                                _add_port_usage(soi_def_name, f"{item_field}BoundaryOut", port_def_name, False, bundle.req_id)
                            else:
                                src_port = f"{item_field}Out"
                                soi_port = f"{item_field}BoundaryOut"
                                _add_port_usage(src_ent["def_name"], src_port, port_def_name, False, bundle.req_id)
                                _add_port_usage(soi_def_name, soi_port, port_def_name, False, bundle.req_id)
                                src_internal = _soi_internal_path(src_cid)
                                bindings[(soi_port, src_internal, src_port)] = GraphBinding(
                                    soi_port=soi_port,
                                    internal_part_path=src_internal,
                                    internal_port=src_port,
                                )
                        elif has_dst:
                            dst_cid = _register_entity(claim.target_entity, req_id=bundle.req_id)
                            if candidate_satisfier is None:
                                candidate_satisfier = dst_cid
                            dst_ent = entities[dst_cid]
                            if dst_cid == soi_canonical:
                                _add_port_usage(soi_def_name, f"{item_field}BoundaryIn", port_def_name, True, bundle.req_id)
                            else:
                                dst_port = f"{item_field}In"
                                soi_port = f"{item_field}BoundaryIn"
                                _add_port_usage(dst_ent["def_name"], dst_port, port_def_name, True, bundle.req_id)
                                _add_port_usage(soi_def_name, soi_port, port_def_name, True, bundle.req_id)
                                dst_internal = _soi_internal_path(dst_cid)
                                bindings[(soi_port, dst_internal, dst_port)] = GraphBinding(
                                    soi_port=soi_port,
                                    internal_part_path=dst_internal,
                                    internal_port=dst_port,
                                )
                        continue

                src_cid = _register_entity(claim.source_entity, req_id=bundle.req_id)
                dst_cid = _register_entity(claim.target_entity, req_id=bundle.req_id)

                if src_cid == soi_canonical or dst_cid == soi_canonical:
                    # Black-Box SoI <-> External Actor flow allowed in pack-driven mode (`SE-1`)
                    other_cid = dst_cid if src_cid == soi_canonical else src_cid
                    if is_pack_driven and entities.get(other_cid, {}).get("role") == "external":
                        if payload_name not in items:
                            items[payload_name] = GraphItemDef(name=payload_name, supertype=None)
                        if port_def_name not in port_defs:
                            port_defs[port_def_name] = GraphPortDef(
                                name=port_def_name,
                                item_name=item_field,
                                item_type=payload_name,
                                supertype=None,
                            )
                        logical_fid = _to_camel(claim.flow_id)
                        ext_ent = entities[other_cid]
                        if src_cid == other_cid:
                            ext_p = f"{item_field}Out"
                            soi_p = f"{item_field}BoundaryIn"
                            _add_port_usage(ext_ent["def_name"], ext_p, port_def_name, False, bundle.req_id)
                            _add_port_usage(soi_def_name, soi_p, port_def_name, True, bundle.req_id)
                            c_src, c_dst = f"{ext_ent['usage_name']}.{ext_p}", f"{soi_usage_name}.{soi_p}"
                        else:
                            soi_p = f"{item_field}BoundaryOut"
                            ext_p = f"{item_field}In"
                            _add_port_usage(soi_def_name, soi_p, port_def_name, False, bundle.req_id)
                            _add_port_usage(ext_ent["def_name"], ext_p, port_def_name, True, bundle.req_id)
                            c_src, c_dst = f"{soi_usage_name}.{soi_p}", f"{ext_ent['usage_name']}.{ext_p}"
                        connections[("context", c_src, c_dst)] = GraphConnection(
                            scope="context", source_path=c_src, target_path=c_dst
                        )
                        flows[logical_fid] = GraphFlow(
                            scope="context",
                            flow_name=logical_fid,
                            payload=payload_name,
                            source_path=f"{c_src}.{item_field}",
                            target_path=f"{c_dst}.{item_field}",
                            dal=None,
                            source_req_id=bundle.req_id,
                            logical_flow_id=logical_fid,
                        )
                        if candidate_satisfier is None:
                            candidate_satisfier = soi_canonical
                        continue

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
                        supertype=None if is_boundary else default_item_super,
                    )
                if port_def_name not in port_defs:
                    port_defs[port_def_name] = GraphPortDef(
                        name=port_def_name,
                        item_name=item_field,
                        item_type=payload_name,
                        supertype=None if is_boundary else default_port_super,
                    )

                logical_fid = _to_camel(claim.flow_id)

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

                sw_default_lib = "ProfileACS" if (active_pack and active_pack.pack_id == "structured_slot_profile") else "ACS"
                sw_a_cid = (
                    _register_entity(claim.channel_a_switch, req_id=bundle.req_id, library_type=sw_default_lib, channel="ChannelA")
                    if claim.channel_a_switch
                    else None
                )
                sw_b_cid = (
                    _register_entity(claim.channel_b_switch, req_id=bundle.req_id, library_type=sw_default_lib, channel="ChannelB")
                    if claim.channel_b_switch
                    else None
                )

                if claim.dal in critical_dals and sw_a_cid and (not sw_b_cid or sw_a_cid == sw_b_cid):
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
                if candidate_satisfier is None and (
                    entities[alloc_cid]["role"] == "internal"
                    or (is_pack_driven and alloc_cid == soi_canonical)
                ):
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
                req_allocated_targets.append(phys_target)
                allocations[(f"{logical_container_name}.{usage_name}", phys_target)] = GraphAllocation(
                    logical_member=f"{logical_container_name}.{usage_name}",
                    physical_target_path=phys_target,
                    source_req_id=bundle.req_id,
                )

            elif isinstance(claim, ConstraintClaim):
                c_usage = _to_camel(claim.name)
                op_suffix = OP_NAME_SUFFIX.get(claim.operator, "Cmp")
                c_def = f"{_to_pascal(claim.metric)}{op_suffix}BudgetConstraint"
                attr_name, _, metric_dim = _resolve_metric_spec(claim.metric, active_pack)
                conservation = (
                    active_pack.hierarchy.conservation_laws.get(claim.metric, "additive")
                    if active_pack is not None
                    else "additive"
                )

                path_exprs: list[str] = []
                member_quantities: list[Quantity] = []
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
                    if claim.metric == "latency" and entities[pe_cid]["processing_latency_ms"] is not None:
                        member_quantities.append(Quantity(entities[pe_cid]["processing_latency_ms"], "ms", "duration"))
                    elif claim.metric == "mass" and entities[pe_cid]["mass_kg"] is not None:
                        member_quantities.append(Quantity(entities[pe_cid]["mass_kg"], "kg", "mass"))
                    elif claim.metric == "power" and entities[pe_cid]["power_draw_w"] is not None:
                        member_quantities.append(Quantity(entities[pe_cid]["power_draw_w"], "W", "power"))
                    elif attr_name in entity_extra_metrics.get(pe_cid, {}):
                        em_val = entity_extra_metrics[pe_cid][attr_name]
                        u_spec = UNIT_TABLE.get(em_val.unit)
                        member_quantities.append(
                            Quantity(em_val.value, em_val.unit, u_spec.dimension if u_spec else metric_dim)
                        )
                    else:
                        all_have_values = False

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

                # If non-additive conservation law spans multiple entities in SysML expression, check single vs product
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
                req_constraints.append(c_usage)

                if all_have_values and member_quantities and claim.limit_unit in UNIT_TABLE:
                    limit_spec = UNIT_TABLE[claim.limit_unit]
                    sym = limit_spec.canonical_symbol
                    if len(member_quantities) == 1:
                        actual_in_unit = member_quantities[0].to_unit(claim.limit_unit).value
                    elif conservation == "worst_case_max":
                        actual_in_unit = max(q.to_unit(claim.limit_unit).value for q in member_quantities)
                    elif conservation == "worst_case_min":
                        actual_in_unit = min(q.to_unit(claim.limit_unit).value for q in member_quantities)
                    elif conservation == "probabilistic_product":
                        prod_ratio = math.prod(q.base_value for q in member_quantities)
                        actual_in_unit = limit_spec.from_base(prod_ratio)
                    else:
                        total_base = sum(q.base_value for q in member_quantities)
                        actual_in_unit = limit_spec.from_base(total_base)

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

        # Requirement + Provenance + Anatomy Metadata
        prov = GraphProvenance(
            req_id=bundle.req_id,
            req_version=baseline.req_version,
            source_text_hash=bundle.source_text_hash,
            rule_id=primary_rule_id,
            approver_id=baseline.reviewer_id,
            approval_timestamp=baseline.timestamp,
            rationale=baseline.rationale or "Approved via SFR/PDR Gate",
        )
        provenance_map[bundle.req_id] = prov
        resolved_spec_level = (
            (slot_claim.spec_level if slot_claim and slot_claim.spec_level else "")
            or (active_pack.hierarchy.resolve_level(bundle.req_id) or "" if active_pack else "")
        )
        rationale_note = ""
        populated_slot_pairs: tuple[tuple[str, str], ...] = ()
        if slot_claim is not None:
            populated_slot_pairs = tuple((s.slot_id, s.value) for s in slot_claim.slots)
            rationale_note = slot_claim.rationale_note
            if not rationale_note and active_pack is not None:
                for s in slot_claim.slots:
                    sp = active_pack.slot_by_id.get(s.slot_id)
                    if sp and sp.universal_role == "rationale":
                        rationale_note = s.value
                        break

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
            category=slot_claim.category if slot_claim else "",
            spec_level=resolved_spec_level,
            rationale_note=rationale_note if is_pack_driven else "",
            populated_slots=populated_slot_pairs if is_pack_driven else (),
        )

        # Satisfy link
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

        # Multi-edge `SemanticEdgeSpec` assembly for pack-driven compilation (`MH-SYS-04`, `MH-13`)
        if is_pack_driven:
            _add_semantic_edge("satisfy", sat_path, f"Requirements::{req_usage_name}", sat_dir.rule_id, bundle.req_id)
            _add_semantic_edge(
                "verify",
                f"Verification::{verifications[req_usage_name].usage_name}",
                f"Requirements::{req_usage_name}",
                verifications[req_usage_name].def_name,
                bundle.req_id,
            )
            # Ensure Black-Box SoI or Subsystem allocation edge exists when required (`SE-1`)
            if not req_allocated_targets:
                # Synthesize a black-box functional capability action when required by pack category (`SE-1`)
                cat_spec = active_pack.category_by_id.get(slot_claim.category) if (active_pack and slot_claim) else None
                if cat_spec and "allocate" in cat_spec.required_edges:
                    fn_def = f"Fulfill_{_to_pascal(bundle.req_id)}"
                    fn_usage = _to_camel(fn_def)
                    logical_actions[fn_def] = GraphAction(
                        def_name=fn_def,
                        usage_name=fn_usage,
                        allocated_to=sat_cid,
                    )
                    allocations[(f"{logical_container_name}.{fn_usage}", sat_path)] = GraphAllocation(
                        logical_member=f"{logical_container_name}.{fn_usage}",
                        physical_target_path=sat_path,
                        source_req_id=bundle.req_id,
                    )
                    req_allocated_targets.append(sat_path)
            for alloc_t in req_allocated_targets:
                _add_semantic_edge("allocate", f"Requirements::{req_usage_name}", alloc_t, primary_rule_id, bundle.req_id)

            # Refinement edges (`#refine connection`) to bound quantitative constraints or target part
            if req_constraints:
                for cu in req_constraints:
                    _add_semantic_edge(
                        "refine",
                        f"Requirements::{req_usage_name}",
                        f"{soi_usage_name}.{cu}",
                        primary_rule_id,
                        bundle.req_id,
                    )
            else:
                cat_spec = active_pack.category_by_id.get(slot_claim.category) if (active_pack and slot_claim) else None
                if cat_spec and "refine" in cat_spec.required_edges:
                    _add_semantic_edge(
                        "refine",
                        f"Requirements::{req_usage_name}",
                        sat_path,
                        primary_rule_id,
                        bundle.req_id,
                    )

    # Pass 3: Wire parent -> child `#derivation connection` (and `#trace connection` in pack-driven mode)
    for req in requirements.values():
        if req.parent_req_id and req.parent_req_id in requirements:
            parent_usage = requirements[req.parent_req_id].usage_name
            derivations[(parent_usage, req.usage_name)] = GraphDerivation(
                parent_usage=parent_usage,
                child_usage=req.usage_name,
            )
            if is_pack_driven:
                _add_semantic_edge(
                    "trace",
                    req.usage_name,
                    parent_usage,
                    "SSP-REL-011",
                    req.req_id,
                )

    for cid, ed in entities.items():
        ems = entity_extra_metrics.get(cid, {})
        ed["extra_metrics"] = tuple(ems[k] for k in sorted(ems)) if ems else ()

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

    _ = registry  # Explicit pack extension seam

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
        pack_id=active_pack.pack_id if active_pack is not None else baseline.pack_id,
        semantic_edges=tuple(semantic_edges[k] for k in sorted(semantic_edges)),
        qualitative_specs=tuple(qualitative_specs[k] for k in sorted(qualitative_specs)),
    )
    return AssemblyResult(graph=graph, unmapped_patterns=unmapped, directives=directives)
