"""ModelHarness v2 — 3-Stage Open-MBEE sysml-sdk Parser Adapter & Deep Reference Walker.

Strictly obeys Architectural Guardrails #3 and #4:
- Zero regex / string parsing of `.sysml` files: always uses `sysml` (`sysml-sdk 0.3.1`).
- Stage 1: Parse with bundled OMG Standard Library + local `libraries/` inside a 16 MB stack worker thread.
- Stage 2: Deep Reference Walker over all KerML/SysML references to catch silent `UnresolvedReference` defects.
- Exposes typed domain accessors and a unit-aware quantitative expression evaluator for Layer 4 and Semantic Diff.
"""

from __future__ import annotations

import hashlib
import math
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

import sysml
from sysml import (
    AllocationUsage,
    AssertConstraintUsage,
    AttributeUsage,
    BindingConnectorAsUsage,
    ConjugatedPortDefinition,
    ConjugatedPortTyping,
    ConnectionUsage,
    ConstraintDefinition,
    ConstraintUsage,
    Definition,
    Dependency,
    Documentation,
    Expression,
    FeatureChainExpression,
    FeatureReferenceExpression,
    FeatureValue,
    FlowUsage,
    ItemUsage,
    LiteralBoolean,
    LiteralInteger,
    LiteralRational,
    LiteralString,
    Membership,
    MetadataUsage,
    Model,
    OperatorExpression,
    Package,
    PartDefinition,
    PartUsage,
    PortDefinition,
    PortUsage,
    ReferenceSubsetting,
    ReferenceUsage,
    RequirementDefinition,
    RequirementUsage,
    RequirementVerificationMembership,
    SatisfyRequirementUsage,
    SdkError,
    UnresolvedReference,
    Usage,
    VerificationCaseDefinition,
    VerificationCaseUsage,
    standard_library,
)
from sysml.base import NotImplementedInToolkit

DEFAULT_LIBRARIES_DIR = Path(__file__).resolve().parent.parent / "libraries"
LIBRARY_PACKAGE_NAMES = frozenset({"AvionicsLibrary", "TraceabilityLibrary"})
DEFAULT_WORKER_STACK_BYTES = 16 * 1024 * 1024  # 16 MB defensive Windows stack size

# Reference properties to probe during Stage 2 Deep Reference Walking
DEEP_REF_PROPERTIES: tuple[str, ...] = (
    "type",
    "general",
    "subsettedFeature",
    "redefinedFeature",
    "referencedFeature",
    "memberElement",
    "target",
    "source",
    "importedNamespace",
    "importedMembership",
    "metadataDefinition",
    "satisfiedRequirement",
    "satisfyingFeature",
    "verifiedRequirement",
    "referent",
    "targetFeature",
    "payloadType",
    "portDefinition",
    "originalPortDefinition",
    "conjugatedPortDefinition",
    "chainingFeature",
    "connectionDefinition",
    "definition",
    "association",
    "relatedElement",
    "annotatedElement",
    "value",
    "argument",
    "ownedEndFeature",
    "ownedTyping",
    "ownedSubsetting",
    "ownedRedefinition",
    "ownedSpecialization",
)

# Unit conversion factors to canonical SI base units: (dimension, multiplier_to_base, canonical_symbol)
UNIT_TABLE: dict[str, tuple[str, float, str]] = {
    # Duration -> seconds (s)
    "s": ("duration", 1.0, "s"),
    "second": ("duration", 1.0, "s"),
    "ms": ("duration", 1e-3, "ms"),
    "millisecond": ("duration", 1e-3, "ms"),
    "us": ("duration", 1e-6, "us"),
    "microsecond": ("duration", 1e-6, "us"),
    "ns": ("duration", 1e-9, "ns"),
    "nanosecond": ("duration", 1e-9, "ns"),
    "min": ("duration", 60.0, "min"),
    "minute": ("duration", 60.0, "min"),
    "h": ("duration", 3600.0, "h"),
    "hour": ("duration", 3600.0, "h"),
    # Mass -> kilograms (kg)
    "kg": ("mass", 1.0, "kg"),
    "kilogram": ("mass", 1.0, "kg"),
    "g": ("mass", 1e-3, "g"),
    "gram": ("mass", 1e-3, "g"),
    "mg": ("mass", 1e-6, "mg"),
    "milligram": ("mass", 1e-6, "mg"),
    # Power -> watts (W)
    "W": ("power", 1.0, "W"),
    "watt": ("power", 1.0, "W"),
    "mW": ("power", 1e-3, "mW"),
    "milliwatt": ("power", 1e-3, "mW"),
    "kW": ("power", 1e3, "kW"),
    "kilowatt": ("power", 1e3, "kW"),
    # Dimensionless
    "": ("scalar", 1.0, ""),
}


def compute_requirement_hash(text: str) -> str:
    """Compute canonical SHA-256 hash of requirement text (whitespace-normalized)."""
    normalized = " ".join(text.strip().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Quantity:
    """Unit-aware numeric quantity with SI base conversion."""

    value: float
    unit: str = ""
    dimension: str = "scalar"

    @property
    def base_value(self) -> float:
        spec = UNIT_TABLE.get(self.unit)
        if spec is None:
            return self.value
        return self.value * spec[1]

    def to_unit(self, target_unit: str) -> Quantity:
        if target_unit == self.unit:
            return self
        src_spec = UNIT_TABLE.get(self.unit)
        dst_spec = UNIT_TABLE.get(target_unit)
        if src_spec is None or dst_spec is None:
            raise ValueError(f"Unsupported unit conversion: {self.unit!r} -> {target_unit!r}")
        if src_spec[0] != dst_spec[0]:
            raise ValueError(
                f"Incompatible physical dimensions: {self.unit!r} ({src_spec[0]}) vs "
                f"{target_unit!r} ({dst_spec[0]})"
            )
        converted = (self.value * src_spec[1]) / dst_spec[1]
        return Quantity(value=converted, unit=dst_spec[2], dimension=dst_spec[0])

    def format_str(self) -> str:
        val_str = f"{self.value:g}"
        return f"{val_str} {self.unit}".strip()


@dataclass(frozen=True)
class SyntaxIssue:
    stage: str
    message: str


@dataclass(frozen=True)
class UnresolvedRefIssue:
    element_type: str
    element_name: str
    qualified_name: str
    property_name: str
    message: str


@dataclass(frozen=True)
class PortItemInfo:
    name: str
    declared_direction: str | None
    effective_direction: str | None
    item_type_names: tuple[str, ...]
    item_supertype_names: tuple[str, ...]


@dataclass(frozen=True)
class PortInfo:
    name: str
    qualified_name: str
    owner_qname: str
    port_def_name: str | None
    base_port_def_name: str | None
    is_conjugated: bool
    items: tuple[PortItemInfo, ...]


@dataclass(frozen=True)
class PartInfo:
    name: str
    qualified_name: str
    owner_qname: str
    is_definition: bool
    type_names: tuple[str, ...]
    supertype_names: tuple[str, ...]
    is_external: bool
    is_soi: bool
    is_switch: bool
    switch_id: str | None
    attributes: dict[str, Quantity | str | bool | float | int]


@dataclass(frozen=True)
class ConnectionInfo:
    name: str | None
    qualified_name: str
    owner_qname: str
    kind: str  # "connection" | "derivation" | "allocation" | "binding"
    source_chain: tuple[str, ...]
    target_chain: tuple[str, ...]
    source_qname: str | None
    target_qname: str | None
    metadata: dict[str, dict[str, Any]]


@dataclass(frozen=True)
class FlowInfo:
    name: str | None
    qualified_name: str
    owner_qname: str
    payload_types: tuple[str, ...]
    source_chain: tuple[str, ...]
    target_chain: tuple[str, ...]
    source_part_qname: str | None
    source_port_qname: str | None
    source_item_name: str | None
    target_part_qname: str | None
    target_port_qname: str | None
    target_item_name: str | None
    metadata: dict[str, dict[str, Any]]


@dataclass(frozen=True)
class RequirementInfo:
    name: str
    short_name: str | None
    req_id: str
    qualified_name: str
    owner_qname: str
    doc_text: str
    provenance: dict[str, Any] | None
    declared_parent_id: str | None


@dataclass(frozen=True)
class DerivationInfo:
    original_qname: str
    derived_qname: str


@dataclass(frozen=True)
class SatisfyInfo:
    requirement_qname: str
    satisfying_qname: str
    owner_qname: str


@dataclass(frozen=True)
class VerifyInfo:
    requirement_qname: str
    verifier_qname: str
    method: str | None
    dal: str | None


@dataclass(frozen=True)
class AllocationInfo:
    source_qname: str
    target_qname: str
    owner_qname: str
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class ConstraintDefInfo:
    name: str
    qualified_name: str
    owner_qname: str
    operator: str | None
    lhs_param: str | None
    rhs_param: str | None
    is_bound: bool


@dataclass(frozen=True)
class BoundConstraintInfo:
    name: str
    qualified_name: str
    owner_qname: str
    constraint_def_qname: str | None
    operator: str | None
    lhs_expr: str
    rhs_expr: str
    lhs_quantity: Quantity | None
    rhs_quantity: Quantity | None
    passed: bool | None
    margin: Quantity | None
    eval_error: str | None
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass
class LoadedModel:
    """Result of Stage 1 parsing, Stage 2 deep reference walking, and semantic extraction."""

    source_path: Path
    model: Model | None = None
    syntax_errors: list[SyntaxIssue] = field(default_factory=list)
    unresolved_refs: list[UnresolvedRefIssue] = field(default_factory=list)
    target_packages: list[str] = field(default_factory=list)
    total_ast_elements: int = 0
    semantic_element_count: int = 0
    named_element_count: int = 0
    parts: list[PartInfo] = field(default_factory=list)
    ports: list[PortInfo] = field(default_factory=list)
    connections: list[ConnectionInfo] = field(default_factory=list)
    flows: list[FlowInfo] = field(default_factory=list)
    requirements: list[RequirementInfo] = field(default_factory=list)
    derivations: list[DerivationInfo] = field(default_factory=list)
    satisfies: list[SatisfyInfo] = field(default_factory=list)
    verifies: list[VerifyInfo] = field(default_factory=list)
    allocations: list[AllocationInfo] = field(default_factory=list)
    constraint_defs: list[ConstraintDefInfo] = field(default_factory=list)
    bound_constraints: list[BoundConstraintInfo] = field(default_factory=list)
    floating_constraint_usages: list[str] = field(default_factory=list)
    # Lookup indexes built from extracted target elements
    port_by_qname: dict[str, PortInfo] = field(default_factory=dict)
    part_by_qname: dict[str, PartInfo] = field(default_factory=dict)
    req_by_qname: dict[str, RequirementInfo] = field(default_factory=dict)
    req_by_id: dict[str, RequirementInfo] = field(default_factory=dict)


def _safe_getattr(obj: Any, attr: str, default: Any = None) -> Any:
    try:
        return getattr(obj, attr)
    except (NotImplementedInToolkit, UnresolvedReference, AttributeError):
        return default


def _top_package_name(el: Any) -> str | None:
    cur = el
    seen: set[int] = set()
    top_pkg: str | None = None
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        if isinstance(cur, Package):
            name = _safe_getattr(cur, "declaredName")
            if name:
                top_pkg = name
        nxt = _safe_getattr(cur, "owner")
        if nxt is None:
            nxt = _safe_getattr(cur, "owningRelationship")
        if nxt is None:
            nxt = _safe_getattr(cur, "owningType")
        if nxt is None:
            nxt = _safe_getattr(cur, "owningRelatedElement")
        cur = nxt
    return top_pkg


def _best_qname(el: Any) -> str:
    if el is None:
        return "<none>"
    qn = _safe_getattr(el, "qualifiedName")
    if qn:
        return str(qn)
    dn = _safe_getattr(el, "declaredName")
    if dn:
        owner = _safe_getattr(el, "owner")
        owner_qn = _safe_getattr(owner, "qualifiedName") if owner is not None else None
        if owner_qn:
            return f"{owner_qn}::{dn}"
        return str(dn)
    eid = _safe_getattr(el, "elementId")
    return f"<{type(el).__name__}:{eid}>"


def _extract_literal_value(expr: Any) -> Any:
    if isinstance(expr, LiteralString):
        return _safe_getattr(expr, "value")
    if isinstance(expr, LiteralBoolean):
        return _safe_getattr(expr, "value")
    if isinstance(expr, LiteralInteger):
        return _safe_getattr(expr, "value")
    if isinstance(expr, LiteralRational):
        return _safe_getattr(expr, "value")
    return None


def _extract_metadata_dict(el: Any) -> dict[str, dict[str, Any]]:
    """Extract all `@Metadata { field = val; }` annotations owned by an element."""
    result: dict[str, dict[str, Any]] = {}
    members = _safe_getattr(el, "ownedMember", []) or []
    for member in members:
        if not isinstance(member, MetadataUsage):
            continue
        mdef = _safe_getattr(member, "metadataDefinition")
        mname = _safe_getattr(mdef, "declaredName") if mdef is not None else None
        if not mname:
            continue
        fields: dict[str, Any] = {}
        for feat in _safe_getattr(member, "ownedFeature", []) or []:
            fname = _safe_getattr(feat, "declaredName")
            if not fname:
                # Try redefined feature name
                for redef in _safe_getattr(feat, "ownedRedefinition", []) or []:
                    rf = _safe_getattr(redef, "redefinedFeature")
                    if rf is not None:
                        fname = _safe_getattr(rf, "declaredName")
                        break
            if not fname:
                continue
            for rel in _safe_getattr(feat, "ownedRelationship", []) or []:
                if isinstance(rel, FeatureValue):
                    val_expr = _safe_getattr(rel, "value")
                    if val_expr is not None:
                        lit = _extract_literal_value(val_expr)
                        if lit is not None:
                            fields[fname] = lit
        result[mname] = fields
    return result


def _collect_supertypes(type_el: Any, max_depth: int = 12) -> tuple[str, ...]:
    """Collect declared names of all supertypes transitively."""
    names: list[str] = []
    visited: set[int] = set()
    queue: list[tuple[Any, int]] = [(type_el, 0)]
    while queue:
        cur, depth = queue.pop(0)
        if cur is None or id(cur) in visited or depth > max_depth:
            continue
        visited.add(id(cur))
        for spec in _safe_getattr(cur, "ownedSpecialization", []) or []:
            gen = _safe_getattr(spec, "general")
            if gen is not None:
                gname = _safe_getattr(gen, "declaredName")
                if gname and gname not in names:
                    names.append(gname)
                queue.append((gen, depth + 1))
        for typing in _safe_getattr(cur, "ownedTyping", []) or []:
            t = _safe_getattr(typing, "type")
            if t is not None:
                tname = _safe_getattr(t, "declaredName")
                if tname and tname not in names:
                    names.append(tname)
                queue.append((t, depth + 1))
    return tuple(names)


def _invert_direction(direction: str | None) -> str | None:
    if direction == "out":
        return "in"
    if direction == "in":
        return "out"
    return direction


def _extract_port_items(port_def: Any, is_conjugated: bool) -> tuple[PortItemInfo, ...]:
    """Extract directed item features from a PortDefinition (including inherited ones)."""
    items: list[PortItemInfo] = []
    seen_names: set[str] = set()

    def _visit_def(pdef: Any, depth: int = 0) -> None:
        if pdef is None or depth > 8:
            return
        for feat in _safe_getattr(pdef, "ownedFeature", []) or []:
            if not isinstance(feat, ItemUsage):
                continue
            fname = _safe_getattr(feat, "declaredName") or ""
            if fname in seen_names:
                continue
            seen_names.add(fname)
            raw_dir = _safe_getattr(feat, "direction")
            eff_dir = _invert_direction(raw_dir) if is_conjugated else raw_dir
            type_names: list[str] = []
            super_names: list[str] = []
            for typing in _safe_getattr(feat, "ownedTyping", []) or []:
                t = _safe_getattr(typing, "type")
                if t is not None:
                    tn = _safe_getattr(t, "declaredName")
                    if tn:
                        type_names.append(tn)
                    for sn in _collect_supertypes(t):
                        if sn not in super_names:
                            super_names.append(sn)
            items.append(
                PortItemInfo(
                    name=fname,
                    declared_direction=raw_dir,
                    effective_direction=eff_dir,
                    item_type_names=tuple(type_names),
                    item_supertype_names=tuple(super_names),
                )
            )
        for spec in _safe_getattr(pdef, "ownedSpecialization", []) or []:
            gen = _safe_getattr(spec, "general")
            if isinstance(gen, PortDefinition):
                _visit_def(gen, depth + 1)

    _visit_def(port_def)
    return tuple(items)


def _resolve_chain_elements(feat: Any) -> list[Any]:
    """Resolve a Feature or chained ReferenceSubsetting into its list of elements."""
    if feat is None:
        return []
    chain = _safe_getattr(feat, "chainingFeature", None)
    if chain:
        return list(chain)
    return [feat]


def _extract_end_chain(end_feature: Any) -> tuple[list[Any], tuple[str, ...]]:
    """Extract referenced feature chain from a Connector/Connection/Allocation/Binding end."""
    for rel in _safe_getattr(end_feature, "ownedRelationship", []) or []:
        if isinstance(rel, ReferenceSubsetting):
            rf = _safe_getattr(rel, "referencedFeature")
            elems = _resolve_chain_elements(rf)
            return elems, tuple(_best_qname(e) for e in elems)
    for sub in _safe_getattr(end_feature, "ownedSubsetting", []) or []:
        sf = _safe_getattr(sub, "subsettedFeature")
        if sf is not None:
            elems = _resolve_chain_elements(sf)
            return elems, tuple(_best_qname(e) for e in elems)
    return [], ()


def _unit_name_from_expr(unit_expr: Any) -> str | None:
    """Resolve a unit reference expression inside `val [unit]` to a canonical UNIT_TABLE key."""
    if isinstance(unit_expr, FeatureReferenceExpression):
        ref = _safe_getattr(unit_expr, "referent")
        if ref is not None:
            for attr in ("declaredShortName", "declaredName", "shortName", "name"):
                val = _safe_getattr(ref, attr)
                if val and str(val) in UNIT_TABLE:
                    return str(val)
            # Check owned membership fallback
            dn = _safe_getattr(ref, "declaredName")
            if dn:
                return str(dn)
    return None


def _lookup_attribute_usage_value(attr_usage: Any, context_part: Any = None) -> Any:
    """Find the FeatureValue expression for an AttributeUsage, honoring redefinitions on a PartUsage."""
    # First check direct FeatureValue on attr_usage itself
    for rel in _safe_getattr(attr_usage, "ownedRelationship", []) or []:
        if isinstance(rel, FeatureValue):
            val = _safe_getattr(rel, "value")
            if val is not None:
                return val

    # If context_part is provided, check redefined AttributeUsages owned by context_part
    target_name = _safe_getattr(attr_usage, "declaredName")
    if not target_name:
        for redef in _safe_getattr(attr_usage, "ownedRedefinition", []) or []:
            rf = _safe_getattr(redef, "redefinedFeature")
            if rf is not None:
                target_name = _safe_getattr(rf, "declaredName")
                if target_name:
                    break

    if context_part is not None and target_name:
        for feat in _safe_getattr(context_part, "ownedFeature", []) or []:
            if not isinstance(feat, AttributeUsage):
                continue
            fname = _safe_getattr(feat, "declaredName")
            if not fname:
                for redef in _safe_getattr(feat, "ownedRedefinition", []) or []:
                    rf = _safe_getattr(redef, "redefinedFeature")
                    if rf is not None:
                        fname = _safe_getattr(rf, "declaredName")
                        break
            if fname == target_name:
                for rel in _safe_getattr(feat, "ownedRelationship", []) or []:
                    if isinstance(rel, FeatureValue):
                        val = _safe_getattr(rel, "value")
                        if val is not None:
                            return val
    return None


def _eval_quantity_expr(
    expr: Any,
    param_bindings: dict[str, Quantity] | None = None,
    depth: int = 0,
) -> tuple[Quantity | None, str, str | None]:
    """Evaluate a SysML v2 numeric / unit-bearing expression AST node.

    Returns (Quantity | None, human_readable_expr, error_message | None).
    """
    if depth > 25:
        return None, "<max-depth>", "Maximum expression recursion depth exceeded"
    if expr is None:
        return None, "<none>", "Empty expression"

    if isinstance(expr, LiteralInteger):
        v = float(_safe_getattr(expr, "value", 0))
        return Quantity(v, "", "scalar"), f"{v:g}", None
    if isinstance(expr, LiteralRational):
        v = float(_safe_getattr(expr, "value", 0.0))
        return Quantity(v, "", "scalar"), f"{v:g}", None

    if isinstance(expr, FeatureReferenceExpression):
        ref = _safe_getattr(expr, "referent")
        rname = _safe_getattr(ref, "declaredName") if ref is not None else None
        if rname and param_bindings and rname in param_bindings:
            return param_bindings[rname], rname, None
        if isinstance(ref, AttributeUsage):
            val_expr = _lookup_attribute_usage_value(ref)
            if val_expr is not None:
                q, _, err = _eval_quantity_expr(val_expr, param_bindings, depth + 1)
                return q, _best_qname(ref), err
        return None, _best_qname(ref), f"Cannot resolve numeric value for reference {_best_qname(ref)}"

    if isinstance(expr, FeatureChainExpression):
        target_feat = _safe_getattr(expr, "targetFeature")
        args = _safe_getattr(expr, "argument", []) or []
        base_part = None
        base_label = ""
        if args:
            arg0 = args[0]
            if isinstance(arg0, FeatureReferenceExpression):
                base_part = _safe_getattr(arg0, "referent")
                base_label = _safe_getattr(base_part, "declaredName") or _best_qname(base_part)
            elif isinstance(arg0, FeatureChainExpression):
                base_part = _safe_getattr(arg0, "targetFeature")
                _, base_label, _ = _eval_chain_label(arg0)

        chaining = _safe_getattr(target_feat, "chainingFeature", None) if target_feat is not None else None
        if chaining:
            leaf_feat = chaining[-1]
            context_part = chaining[-2] if len(chaining) >= 2 else base_part
            chain_parts = [base_label] if base_label else []
            for ch_el in chaining:
                cname = _safe_getattr(ch_el, "declaredName")
                if not cname:
                    for redef in _safe_getattr(ch_el, "ownedRedefinition", []) or []:
                        rf = _safe_getattr(redef, "redefinedFeature")
                        if rf is not None:
                            cname = _safe_getattr(rf, "declaredName")
                            break
                chain_parts.append(str(cname or _best_qname(ch_el)))
            chain_label = ".".join(p for p in chain_parts if p)
            val_expr = _lookup_attribute_usage_value(leaf_feat, context_part=context_part)
            if val_expr is not None:
                q, _, err = _eval_quantity_expr(val_expr, param_bindings, depth + 1)
                return q, chain_label, err
            return None, chain_label, f"No numeric value bound on {chain_label}"

        feat_name = _safe_getattr(target_feat, "declaredName") if target_feat is not None else None
        if not feat_name and target_feat is not None:
            for redef in _safe_getattr(target_feat, "ownedRedefinition", []) or []:
                rf = _safe_getattr(redef, "redefinedFeature")
                if rf is not None:
                    feat_name = _safe_getattr(rf, "declaredName")
                    break
        chain_label = f"{base_label}.{feat_name}" if base_label and feat_name else _best_qname(target_feat)
        if target_feat is not None:
            val_expr = _lookup_attribute_usage_value(target_feat, context_part=base_part)
            if val_expr is not None:
                q, _, err = _eval_quantity_expr(val_expr, param_bindings, depth + 1)
                return q, chain_label, err
        return None, chain_label, f"No numeric value bound on {chain_label}"

    if isinstance(expr, OperatorExpression):
        op = _safe_getattr(expr, "operator")
        args = _safe_getattr(expr, "argument", []) or []

        # Unit bracket operator: `40 [ms]`
        if op == "[" and len(args) == 2:
            num_q, num_str, err = _eval_quantity_expr(args[0], param_bindings, depth + 1)
            if err or num_q is None:
                return None, f"{num_str} [?]", err
            unit_key = _unit_name_from_expr(args[1])
            if not unit_key or unit_key not in UNIT_TABLE:
                return None, f"{num_str} [{unit_key}]", f"Unsupported unit {unit_key!r}"
            dim, _, sym = UNIT_TABLE[unit_key]
            q = Quantity(value=num_q.value, unit=sym, dimension=dim)
            return q, f"{num_str} [{sym}]", None

        # Unary minus
        if op == "-" and len(args) == 1:
            q, s, err = _eval_quantity_expr(args[0], param_bindings, depth + 1)
            if err or q is None:
                return None, f"-{s}", err
            return Quantity(-q.value, q.unit, q.dimension), f"-{s}", None

        # Binary arithmetic
        if op in ("+", "-", "*", "/") and len(args) == 2:
            lq, ls, lerr = _eval_quantity_expr(args[0], param_bindings, depth + 1)
            rq, rs, rerr = _eval_quantity_expr(args[1], param_bindings, depth + 1)
            expr_str = f"{ls} {op} {rs}"
            if lerr or lq is None:
                return None, expr_str, lerr
            if rerr or rq is None:
                return None, expr_str, rerr
            if op in ("+", "-"):
                if lq.dimension != rq.dimension:
                    return (
                        None,
                        expr_str,
                        f"Incompatible dimensions in '{op}': {lq.unit} ({lq.dimension}) vs {rq.unit} ({rq.dimension})",
                    )
                target_unit = lq.unit or rq.unit
                lq_conv = lq.to_unit(target_unit)
                rq_conv = rq.to_unit(target_unit)
                val = lq_conv.value + rq_conv.value if op == "+" else lq_conv.value - rq_conv.value
                return Quantity(val, target_unit, lq_conv.dimension), expr_str, None
            if op == "*":
                if lq.dimension == "scalar":
                    return Quantity(lq.value * rq.value, rq.unit, rq.dimension), expr_str, None
                if rq.dimension == "scalar":
                    return Quantity(lq.value * rq.value, lq.unit, lq.dimension), expr_str, None
                return None, expr_str, f"Unsupported dimensional product: {lq.unit} * {rq.unit}"
            if op == "/":
                if math.isclose(rq.value, 0.0):
                    return None, expr_str, "Division by zero"
                if rq.dimension == "scalar":
                    return Quantity(lq.value / rq.value, lq.unit, lq.dimension), expr_str, None
                if lq.dimension == rq.dimension:
                    return Quantity(lq.base_value / rq.base_value, "", "scalar"), expr_str, None
                return None, expr_str, f"Unsupported dimensional division: {lq.unit} / {rq.unit}"

    return None, type(expr).__name__, f"Unsupported expression node: {type(expr).__name__}"


def _eval_chain_label(expr: FeatureChainExpression) -> tuple[Any, str, None]:
    target = _safe_getattr(expr, "targetFeature")
    tname = _safe_getattr(target, "declaredName") or ""
    args = _safe_getattr(expr, "argument", []) or []
    if args:
        arg0 = args[0]
        if isinstance(arg0, FeatureReferenceExpression):
            ref = _safe_getattr(arg0, "referent")
            bname = _safe_getattr(ref, "declaredName") or ""
            return target, f"{bname}.{tname}".strip("."), None
        if isinstance(arg0, FeatureChainExpression):
            _, prefix, _ = _eval_chain_label(arg0)
            return target, f"{prefix}.{tname}".strip("."), None
    return target, tname, None


def _extract_constraint_def_comparison(cdef: ConstraintDefinition) -> tuple[str | None, str | None, str | None]:
    """Extract (operator, lhs_param_name, rhs_param_name) from a ConstraintDefinition body."""
    for mem in _safe_getattr(cdef, "ownedMember", []) or []:
        if isinstance(mem, OperatorExpression):
            op = _safe_getattr(mem, "operator")
            if op in ("<=", "<", ">=", ">", "=="):
                args = _safe_getattr(mem, "argument", []) or []
                if len(args) == 2:
                    lhs = _safe_getattr(_safe_getattr(args[0], "referent"), "declaredName")
                    rhs = _safe_getattr(_safe_getattr(args[1], "referent"), "declaredName")
                    return str(op), lhs, rhs
    return None, None, None


def _load_in_worker_thread(
    paths: list[str],
    sources: dict[str, str] | None,
    library_dir: Path,
    stack_size_bytes: int,
) -> tuple[Model | None, BaseException | None]:
    """Run Model.from_toolkit inside a dedicated 16 MB stack thread (Windows defensive hygiene)."""
    result_box: list[Model | None] = [None]
    error_box: list[BaseException | None] = [None]

    def _worker() -> None:
        try:
            if sources is not None:
                result_box[0] = Model.from_toolkit(
                    *paths,
                    sources=sources,
                    library_dir=library_dir,
                )
            else:
                result_box[0] = Model.from_toolkit(
                    *paths,
                    library_dir=library_dir,
                )
        except BaseException as exc:  # noqa: BLE001
            error_box[0] = exc

    prev_stack = threading.stack_size(stack_size_bytes)
    try:
        thread = threading.Thread(target=_worker, name="mh-sysml-loader")
        thread.start()
        thread.join()
    finally:
        threading.stack_size(prev_stack)

    return result_box[0], error_box[0]


def _walk_deep_references(elements: Sequence[Any]) -> list[UnresolvedRefIssue]:
    """Stage 2 Deep Reference Walker: dereferences every KerML/SysML reference property."""
    issues: list[UnresolvedRefIssue] = []
    seen_keys: set[tuple[str, str, str]] = set()

    for el in elements:
        el_type = type(el).__name__
        el_name = str(_safe_getattr(el, "declaredName") or "")
        el_qname = _best_qname(el)

        for prop in DEEP_REF_PROPERTIES:
            if not hasattr(type(el), prop):
                continue
            try:
                val = getattr(el, prop)
                if isinstance(val, list):
                    for _ in val:
                        pass
            except UnresolvedReference as exc:
                msg = str(exc)
                key = (el_qname, prop, msg)
                if key not in seen_keys:
                    seen_keys.add(key)
                    issues.append(
                        UnresolvedRefIssue(
                            element_type=el_type,
                            element_name=el_name,
                            qualified_name=el_qname,
                            property_name=prop,
                            message=msg,
                        )
                    )
            except (NotImplementedInToolkit, AttributeError):
                continue

    return issues


def load_sysml_model(
    model_path: str | Path,
    *,
    extra_library_files: Sequence[str | Path] | None = None,
    include_workspace_libraries: bool = True,
    stack_size_bytes: int = DEFAULT_WORKER_STACK_BYTES,
) -> LoadedModel:
    """Load a `.sysml` file via 3-stage `sysml-sdk` pipeline (Stage 1 Parse + Stage 2 Deep Ref Walk + Extraction)."""
    target_path = Path(model_path).resolve()
    loaded = LoadedModel(source_path=target_path)

    if not target_path.exists():
        loaded.syntax_errors.append(
            SyntaxIssue(stage="stage1_parse", message=f"File not found: {target_path}")
        )
        return loaded

    # Stage 1: Parse target solo first via sysml-sdk (zero regex) to detect embedded library packages
    # (e.g., `--bundle` single-file exports already contain AvionicsLibrary / TraceabilityLibrary).
    solo_model, solo_err = _load_in_worker_thread(
        paths=[str(target_path)],
        sources=None,
        library_dir=Path(standard_library()),
        stack_size_bytes=stack_size_bytes,
    )

    if solo_err is not None or solo_model is None:
        msg = f"{type(solo_err).__name__}: {solo_err}" if solo_err is not None else "Unknown load failure"
        loaded.syntax_errors.append(SyntaxIssue(stage="stage1_parse", message=msg))
        return loaded

    embedded_top_pkgs: set[str] = set()
    for root in solo_model.roots:
        for member in _safe_getattr(root, "ownedMember", []) or []:
            if isinstance(member, Package):
                pname = _safe_getattr(member, "declaredName")
                if pname:
                    embedded_top_pkgs.add(str(pname))

    paths_to_load: list[str] = []
    loaded_library_paths: set[Path] = set()

    if include_workspace_libraries and DEFAULT_LIBRARIES_DIR.is_dir():
        for lib_file in sorted(DEFAULT_LIBRARIES_DIR.glob("*.sysml")):
            resolved_lib = lib_file.resolve()
            if resolved_lib == target_path:
                continue
            # Skip workspace library if the target file already embeds that top-level package
            if lib_file.stem in embedded_top_pkgs:
                continue
            paths_to_load.append(str(resolved_lib))
            loaded_library_paths.add(resolved_lib)

    if extra_library_files:
        for extra in extra_library_files:
            resolved_extra = Path(extra).resolve()
            if resolved_extra != target_path and resolved_extra not in loaded_library_paths:
                paths_to_load.append(str(resolved_extra))
                loaded_library_paths.add(resolved_extra)

    if paths_to_load:
        paths_to_load.append(str(target_path))
        model, err = _load_in_worker_thread(
            paths=paths_to_load,
            sources=None,
            library_dir=Path(standard_library()),
            stack_size_bytes=stack_size_bytes,
        )
        if err is not None or model is None:
            msg = f"{type(err).__name__}: {err}" if err is not None else "Unknown load failure"
            loaded.syntax_errors.append(SyntaxIssue(stage="stage1_parse", message=msg))
            return loaded
    else:
        model = solo_model

    loaded.model = model

    # Identify library packages vs target packages
    target_is_library_file = target_path.parent == DEFAULT_LIBRARIES_DIR.resolve()
    excluded_pkgs = set() if target_is_library_file else set(LIBRARY_PACKAGE_NAMES)

    all_elements = model.all()
    target_elements: list[Any] = []
    target_pkg_set: set[str] = set()

    for el in all_elements:
        top_pkg = _top_package_name(el)
        if top_pkg is None:
            continue
        if top_pkg in excluded_pkgs:
            continue
        target_pkg_set.add(top_pkg)
        target_elements.append(el)

    loaded.target_packages = sorted(target_pkg_set)
    loaded.total_ast_elements = len(target_elements)
    loaded.semantic_element_count = sum(
        1
        for el in target_elements
        if isinstance(el, (Package, Definition, Usage, Dependency))
        and not isinstance(el, (Expression, ReferenceUsage, MetadataUsage))
    )
    loaded.named_element_count = sum(
        1
        for el in target_elements
        if isinstance(el, (Package, Definition, Usage, Dependency))
        and not isinstance(el, Expression)
        and bool(_safe_getattr(el, "declaredName"))
    )

    # Stage 2: Deep Reference Walker over all target elements (and roots for broken imports)
    root_imports: list[Any] = []
    for root in model.roots:
        members = _safe_getattr(root, "ownedMember", []) or []
        names = {_safe_getattr(m, "declaredName") for m in members}
        if not (names & excluded_pkgs):
            root_imports.append(root)
            root_imports.extend(_safe_getattr(root, "ownedRelationship", []) or [])

    loaded.unresolved_refs = _walk_deep_references([*root_imports, *target_elements])

    # Extract typed semantic projections for Layer 4 and Semantic Diff
    _populate_semantic_projections(loaded, target_elements)
    return loaded


def _populate_semantic_projections(loaded: LoadedModel, target_elements: list[Any]) -> None:
    """Populate clean domain dataclasses from target AST elements."""

    # 1. Ports
    for el in target_elements:
        if not isinstance(el, PortUsage):
            continue
        qname = _best_qname(el)
        owner = _safe_getattr(el, "owner")
        owner_qname = _best_qname(owner)
        typings = _safe_getattr(el, "ownedTyping", []) or []
        is_conj = any(isinstance(t, ConjugatedPortTyping) for t in typings)
        pdefs = _safe_getattr(el, "portDefinition", []) or []
        pdef = pdefs[0] if pdefs else None
        if isinstance(pdef, ConjugatedPortDefinition):
            is_conj = True
            pdef_name = _safe_getattr(pdef, "declaredName")
            orig = _safe_getattr(pdef, "originalPortDefinition")
            base_name = _safe_getattr(orig, "declaredName") if orig is not None else None
            base_def_obj = orig
        else:
            pdef_name = _safe_getattr(pdef, "declaredName") if pdef is not None else None
            base_name = pdef_name
            base_def_obj = pdef

        items = _extract_port_items(base_def_obj, is_conjugated=is_conj) if base_def_obj is not None else ()
        pinfo = PortInfo(
            name=str(_safe_getattr(el, "declaredName") or ""),
            qualified_name=qname,
            owner_qname=owner_qname,
            port_def_name=pdef_name,
            base_port_def_name=base_name,
            is_conjugated=is_conj,
            items=items,
        )
        loaded.ports.append(pinfo)
        loaded.port_by_qname[qname] = pinfo

    # 2. Parts (Definitions and Usages)
    for el in target_elements:
        if not isinstance(el, (PartDefinition, PartUsage)):
            continue
        qname = _best_qname(el)
        name = str(_safe_getattr(el, "declaredName") or "")
        owner_qname = _best_qname(_safe_getattr(el, "owner"))
        is_def = isinstance(el, PartDefinition)
        type_names: list[str] = []
        for typing in _safe_getattr(el, "ownedTyping", []) or []:
            t = _safe_getattr(typing, "type")
            if t is not None:
                tn = _safe_getattr(t, "declaredName")
                if tn:
                    type_names.append(tn)
        supertypes = _collect_supertypes(el)
        all_type_labels = set(type_names) | set(supertypes) | {name}
        metas = _extract_metadata_dict(el)
        boundary_role = str(metas.get("BoundaryRole", {}).get("role", "")).lower()

        is_external = (
            "ExternalActor" in all_type_labels
            or boundary_role == "external"
            or any(lbl.startswith("External") for lbl in type_names)
        )
        is_soi = "SystemOfInterest" in all_type_labels or boundary_role == "soi"
        is_switch = bool({"ACS", "ARS"} & all_type_labels)

        # Extract scalar & quantity attributes
        attrs: dict[str, Quantity | str | bool | float | int] = {}
        switch_id: str | None = None
        for feat in _safe_getattr(el, "ownedFeature", []) or []:
            if not isinstance(feat, AttributeUsage):
                continue
            aname = _safe_getattr(feat, "declaredName")
            if not aname:
                for redef in _safe_getattr(feat, "ownedRedefinition", []) or []:
                    rf = _safe_getattr(redef, "redefinedFeature")
                    if rf is not None:
                        aname = _safe_getattr(rf, "declaredName")
                        break
            if not aname:
                continue
            val_expr = _lookup_attribute_usage_value(feat)
            if val_expr is None:
                continue
            lit = _extract_literal_value(val_expr)
            if lit is not None:
                attrs[aname] = lit
                if aname == "switchId":
                    switch_id = str(lit)
            else:
                q, _, err = _eval_quantity_expr(val_expr)
                if err is None and q is not None:
                    attrs[aname] = q

        if switch_id is not None:
            is_switch = True

        part_info = PartInfo(
            name=name,
            qualified_name=qname,
            owner_qname=owner_qname,
            is_definition=is_def,
            type_names=tuple(type_names),
            supertype_names=supertypes,
            is_external=is_external,
            is_soi=is_soi,
            is_switch=is_switch,
            switch_id=switch_id,
            attributes=attrs,
        )
        loaded.parts.append(part_info)
        loaded.part_by_qname[qname] = part_info

    # 3. Requirements
    for el in target_elements:
        if not isinstance(el, RequirementUsage):
            continue
        # Skip SatisfyRequirementUsage (subclass of RequirementUsage) and objective wrappers
        if isinstance(el, SatisfyRequirementUsage):
            continue
        owner = _safe_getattr(el, "owner")
        if isinstance(owner, (VerificationCaseDefinition, VerificationCaseUsage)):
            continue
        # Skip synthetic verification objective RequirementUsage & verify reference usages
        owning_rel = _safe_getattr(el, "owningRelationship")
        if owning_rel is not None and type(owning_rel).__name__ in (
            "ObjectiveMembership",
            "RequirementVerificationMembership",
        ):
            continue

        qname = _best_qname(el)
        name = str(_safe_getattr(el, "declaredName") or "")
        short_name = _safe_getattr(el, "declaredShortName")
        metas = _extract_metadata_dict(el)
        prov = metas.get("Provenance")
        req_id = str(prov.get("req_id")) if prov and prov.get("req_id") else str(short_name or name)

        # Extract doc text from RequirementUsage or its RequirementDefinition
        doc_parts: list[str] = []
        for mem in _safe_getattr(el, "ownedMember", []) or []:
            if isinstance(mem, Documentation):
                body = _safe_getattr(mem, "body")
                if body:
                    doc_parts.append(str(body).strip())
        if not doc_parts:
            for typing in _safe_getattr(el, "ownedTyping", []) or []:
                t = _safe_getattr(typing, "type")
                if isinstance(t, RequirementDefinition):
                    for mem in _safe_getattr(t, "ownedMember", []) or []:
                        if isinstance(mem, Documentation):
                            body = _safe_getattr(mem, "body")
                            if body:
                                doc_parts.append(str(body).strip())

        declared_parent_id: str | None = None
        for feat in _safe_getattr(el, "ownedFeature", []) or []:
            if isinstance(feat, AttributeUsage) and _safe_getattr(feat, "declaredName") == "parent_req_id":
                val_expr = _lookup_attribute_usage_value(feat)
                lit = _extract_literal_value(val_expr)
                if lit:
                    declared_parent_id = str(lit)

        rinfo = RequirementInfo(
            name=name,
            short_name=str(short_name) if short_name else None,
            req_id=req_id,
            qualified_name=qname,
            owner_qname=_best_qname(owner),
            doc_text=" ".join(doc_parts),
            provenance=prov,
            declared_parent_id=declared_parent_id,
        )
        loaded.requirements.append(rinfo)
        loaded.req_by_qname[qname] = rinfo
        loaded.req_by_id[req_id] = rinfo

    # 4. Connections, Derivations, Allocations, and Bindings
    for el in target_elements:
        if isinstance(el, BindingConnectorAsUsage):
            ends = _safe_getattr(el, "ownedEndFeature", []) or []
            if len(ends) >= 2:
                s_elems, s_chain = _extract_end_chain(ends[0])
                t_elems, t_chain = _extract_end_chain(ends[1])
                loaded.connections.append(
                    ConnectionInfo(
                        name=_safe_getattr(el, "declaredName"),
                        qualified_name=_best_qname(el),
                        owner_qname=_best_qname(_safe_getattr(el, "owner")),
                        kind="binding",
                        source_chain=s_chain,
                        target_chain=t_chain,
                        source_qname=_best_qname(s_elems[-1]) if s_elems else None,
                        target_qname=_best_qname(t_elems[-1]) if t_elems else None,
                        metadata=_extract_metadata_dict(el),
                    )
                )
            continue

        if isinstance(el, AllocationUsage):
            ends = _safe_getattr(el, "ownedEndFeature", []) or []
            if len(ends) >= 2:
                s_elems, s_chain = _extract_end_chain(ends[0])
                t_elems, t_chain = _extract_end_chain(ends[1])
                src_qn = ".".join(s_chain) if len(s_chain) > 1 else (s_chain[0] if s_chain else "")
                dst_qn = ".".join(t_chain) if len(t_chain) > 1 else (t_chain[0] if t_chain else "")
                loaded.allocations.append(
                    AllocationInfo(
                        source_qname=src_qn,
                        target_qname=dst_qn,
                        owner_qname=_best_qname(_safe_getattr(el, "owner")),
                        metadata=_extract_metadata_dict(el),
                    )
                )
                loaded.connections.append(
                    ConnectionInfo(
                        name=_safe_getattr(el, "declaredName"),
                        qualified_name=_best_qname(el),
                        owner_qname=_best_qname(_safe_getattr(el, "owner")),
                        kind="allocation",
                        source_chain=s_chain,
                        target_chain=t_chain,
                        source_qname=_best_qname(s_elems[-1]) if s_elems else None,
                        target_qname=_best_qname(t_elems[-1]) if t_elems else None,
                        metadata=_extract_metadata_dict(el),
                    )
                )
            continue

        if isinstance(el, ConnectionUsage) and not isinstance(el, FlowUsage):
            cdefs = _safe_getattr(el, "connectionDefinition", []) or []
            cdef_names = {_safe_getattr(d, "declaredName") for d in cdefs}
            ends = _safe_getattr(el, "ownedEndFeature", []) or []
            if "Derivation" in cdef_names:
                orig_qn: str | None = None
                deriv_qns: list[str] = []
                for ef in ends:
                    ef_metas = _extract_metadata_dict(ef)
                    ef_elems, _ = _extract_end_chain(ef)
                    if not ef_elems:
                        continue
                    target_qn = _best_qname(ef_elems[-1])
                    if "OriginalRequirementMetadata" in ef_metas:
                        orig_qn = target_qn
                    elif "DerivedRequirementMetadata" in ef_metas:
                        deriv_qns.append(target_qn)
                if orig_qn:
                    for dq in deriv_qns:
                        loaded.derivations.append(DerivationInfo(original_qname=orig_qn, derived_qname=dq))
                continue

            if len(ends) >= 2:
                s_elems, s_chain = _extract_end_chain(ends[0])
                t_elems, t_chain = _extract_end_chain(ends[1])
                loaded.connections.append(
                    ConnectionInfo(
                        name=_safe_getattr(el, "declaredName"),
                        qualified_name=_best_qname(el),
                        owner_qname=_best_qname(_safe_getattr(el, "owner")),
                        kind="connection",
                        source_chain=s_chain,
                        target_chain=t_chain,
                        source_qname=_best_qname(s_elems[-1]) if s_elems else None,
                        target_qname=_best_qname(t_elems[-1]) if t_elems else None,
                        metadata=_extract_metadata_dict(el),
                    )
                )

    # 5. Flows
    for el in target_elements:
        if not isinstance(el, FlowUsage):
            continue
        payloads = tuple(
            str(_safe_getattr(pt, "declaredName"))
            for pt in (_safe_getattr(el, "payloadType", []) or [])
            if _safe_getattr(pt, "declaredName")
        )
        ends = _safe_getattr(el, "ownedEndFeature", []) or []
        src_elems: list[Any] = []
        dst_elems: list[Any] = []
        src_item_name: str | None = None
        dst_item_name: str | None = None

        if len(ends) >= 2:
            src_elems, src_chain = _extract_end_chain(ends[0])
            dst_elems, dst_chain = _extract_end_chain(ends[1])
            src_item_name = _extract_flow_end_item_name(ends[0])
            dst_item_name = _extract_flow_end_item_name(ends[1])
        else:
            src_chain, dst_chain = (), ()

        src_part_qn, src_port_qn = _split_part_and_port(src_elems)
        dst_part_qn, dst_port_qn = _split_part_and_port(dst_elems)

        loaded.flows.append(
            FlowInfo(
                name=_safe_getattr(el, "declaredName"),
                qualified_name=_best_qname(el),
                owner_qname=_best_qname(_safe_getattr(el, "owner")),
                payload_types=payloads,
                source_chain=src_chain,
                target_chain=dst_chain,
                source_part_qname=src_part_qn,
                source_port_qname=src_port_qn,
                source_item_name=src_item_name,
                target_part_qname=dst_part_qn,
                target_port_qname=dst_port_qn,
                target_item_name=dst_item_name,
                metadata=_extract_metadata_dict(el),
            )
        )

    # 6. Satisfy Relationships
    for el in target_elements:
        if not isinstance(el, SatisfyRequirementUsage):
            continue
        req = _safe_getattr(el, "satisfiedRequirement")
        sat_feat = _safe_getattr(el, "satisfyingFeature")
        if req is not None:
            loaded.satisfies.append(
                SatisfyInfo(
                    requirement_qname=_best_qname(req),
                    satisfying_qname=_best_qname(sat_feat) if sat_feat is not None else _best_qname(_safe_getattr(el, "owner")),
                    owner_qname=_best_qname(_safe_getattr(el, "owner")),
                )
            )

    # 7. Verify Relationships
    for el in target_elements:
        if not isinstance(el, RequirementVerificationMembership):
            continue
        vreq = _safe_getattr(el, "verifiedRequirement")
        if vreq is None:
            continue
        owning_obj = _safe_getattr(el, "owningType")
        verifier = _safe_getattr(owning_obj, "owner") if owning_obj is not None else None
        if verifier is None:
            verifier = owning_obj
        v_metas = _extract_metadata_dict(verifier) if verifier is not None else {}
        vspec = v_metas.get("VerificationSpec", {})
        loaded.verifies.append(
            VerifyInfo(
                requirement_qname=_best_qname(vreq),
                verifier_qname=_best_qname(verifier),
                method=str(vspec["method"]) if "method" in vspec else None,
                dal=str(vspec["dal"]) if "dal" in vspec else None,
            )
        )

    # 8. Constraints (Definitions & Bound AssertConstraintUsages)
    cdef_map: dict[str, tuple[ConstraintDefinition, str | None, str | None, str | None]] = {}
    bound_cdef_qnames: set[str] = set()

    for el in target_elements:
        if isinstance(el, ConstraintDefinition) and not isinstance(el, RequirementDefinition):
            op, lhs_p, rhs_p = _extract_constraint_def_comparison(el)
            cdef_map[_best_qname(el)] = (el, op, lhs_p, rhs_p)

    for el in target_elements:
        if isinstance(el, AssertConstraintUsage) and not isinstance(el, SatisfyRequirementUsage):
            owner = _safe_getattr(el, "owner")
            typings = _safe_getattr(el, "ownedTyping", []) or []
            cdef_obj = None
            for t in typings:
                cand = _safe_getattr(t, "type")
                if isinstance(cand, ConstraintDefinition):
                    cdef_obj = cand
                    break
            cdef_qn = _best_qname(cdef_obj) if cdef_obj is not None else None
            if cdef_qn:
                bound_cdef_qnames.add(cdef_qn)

            op, lhs_param, rhs_param = (None, None, None)
            if cdef_qn and cdef_qn in cdef_map:
                _, op, lhs_param, rhs_param = cdef_map[cdef_qn]
            elif cdef_obj is not None:
                op, lhs_param, rhs_param = _extract_constraint_def_comparison(cdef_obj)

            # Evaluate bound parameters on the AssertConstraintUsage
            param_vals: dict[str, tuple[Quantity | None, str, str | None]] = {}
            for feat in _safe_getattr(el, "ownedFeature", []) or []:
                pname = _safe_getattr(feat, "declaredName")
                if not pname:
                    for redef in _safe_getattr(feat, "ownedRedefinition", []) or []:
                        rf = _safe_getattr(redef, "redefinedFeature")
                        if rf is not None:
                            pname = _safe_getattr(rf, "declaredName")
                            break
                if not pname:
                    continue
                for rel in _safe_getattr(feat, "ownedRelationship", []) or []:
                    if isinstance(rel, FeatureValue):
                        val_expr = _safe_getattr(rel, "value")
                        if val_expr is not None:
                            param_vals[pname] = _eval_quantity_expr(val_expr)

            # Also handle inline comparison expression directly inside AssertConstraintUsage
            lhs_q: Quantity | None = None
            rhs_q: Quantity | None = None
            lhs_expr_str = ""
            rhs_expr_str = ""
            eval_err: str | None = None

            if op and lhs_param and rhs_param:
                if lhs_param in param_vals:
                    lhs_q, lhs_expr_str, lerr = param_vals[lhs_param]
                    if lerr:
                        eval_err = lerr
                else:
                    eval_err = f"Missing bound parameter '{lhs_param}'"
                if rhs_param in param_vals:
                    rhs_q, rhs_expr_str, rerr = param_vals[rhs_param]
                    if rerr and not eval_err:
                        eval_err = rerr
                else:
                    eval_err = eval_err or f"Missing bound parameter '{rhs_param}'"
            else:
                # Try direct inline OperatorExpression inside AssertConstraintUsage
                for mem in _safe_getattr(el, "ownedMember", []) or []:
                    if isinstance(mem, OperatorExpression):
                        inline_op = _safe_getattr(mem, "operator")
                        if inline_op in ("<=", "<", ">=", ">", "=="):
                            args = _safe_getattr(mem, "argument", []) or []
                            if len(args) == 2:
                                op = str(inline_op)
                                lhs_q, lhs_expr_str, lerr = _eval_quantity_expr(args[0])
                                rhs_q, rhs_expr_str, rerr = _eval_quantity_expr(args[1])
                                eval_err = lerr or rerr
                                break

            passed: bool | None = None
            margin: Quantity | None = None
            if op and lhs_q is not None and rhs_q is not None and eval_err is None:
                try:
                    display_unit = rhs_q.unit or lhs_q.unit
                    lhs_u = lhs_q.to_unit(display_unit)
                    rhs_u = rhs_q.to_unit(display_unit)
                    lhs_q = lhs_u
                    rhs_q = rhs_u
                    eps = 1e-9
                    if op == "<=":
                        passed = lhs_u.value <= rhs_u.value + eps
                        margin = Quantity(rhs_u.value - lhs_u.value, display_unit, rhs_u.dimension)
                    elif op == "<":
                        passed = lhs_u.value < rhs_u.value - eps
                        margin = Quantity(rhs_u.value - lhs_u.value, display_unit, rhs_u.dimension)
                    elif op == ">=":
                        passed = lhs_u.value >= rhs_u.value - eps
                        margin = Quantity(lhs_u.value - rhs_u.value, display_unit, rhs_u.dimension)
                    elif op == ">":
                        passed = lhs_u.value > rhs_u.value + eps
                        margin = Quantity(lhs_u.value - rhs_u.value, display_unit, rhs_u.dimension)
                    elif op == "==":
                        passed = math.isclose(lhs_u.value, rhs_u.value, rel_tol=1e-9, abs_tol=1e-9)
                        margin = Quantity(rhs_u.value - lhs_u.value, display_unit, rhs_u.dimension)
                except ValueError as exc:
                    eval_err = str(exc)

            loaded.bound_constraints.append(
                BoundConstraintInfo(
                    name=str(_safe_getattr(el, "declaredName") or "<anonymous>"),
                    qualified_name=_best_qname(el),
                    owner_qname=_best_qname(owner),
                    constraint_def_qname=cdef_qn,
                    operator=op,
                    lhs_expr=lhs_expr_str,
                    rhs_expr=rhs_expr_str,
                    lhs_quantity=lhs_q,
                    rhs_quantity=rhs_q,
                    passed=passed,
                    margin=margin,
                    eval_error=eval_err,
                    metadata=_extract_metadata_dict(el),
                )
            )
        elif isinstance(el, ConstraintUsage) and not isinstance(
            el, (RequirementUsage, SatisfyRequirementUsage, AssertConstraintUsage)
        ):
            # Track typed reference if bound to a part/action/requirement, otherwise floating
            owner = _safe_getattr(el, "owner")
            if isinstance(owner, Package):
                loaded.floating_constraint_usages.append(_best_qname(el))
            else:
                for t in _safe_getattr(el, "ownedTyping", []) or []:
                    cand = _safe_getattr(t, "type")
                    if isinstance(cand, ConstraintDefinition):
                        bound_cdef_qnames.add(_best_qname(cand))

    for qn, (cdef_el, op, lhs_p, rhs_p) in cdef_map.items():
        loaded.constraint_defs.append(
            ConstraintDefInfo(
                name=str(_safe_getattr(cdef_el, "declaredName") or ""),
                qualified_name=qn,
                owner_qname=_best_qname(_safe_getattr(cdef_el, "owner")),
                operator=op,
                lhs_param=lhs_p,
                rhs_param=rhs_p,
                is_bound=qn in bound_cdef_qnames,
            )
        )


def _extract_flow_end_item_name(flow_end: Any) -> str | None:
    """Extract the item feature name referenced on a FlowEnd (e.g. `alert` in `fmc.alertOut.alert`)."""
    for feat in _safe_getattr(flow_end, "ownedFeature", []) or []:
        for rel in _safe_getattr(feat, "ownedRelationship", []) or []:
            rf = _safe_getattr(rel, "redefinedFeature") or _safe_getattr(rel, "subsettedFeature")
            if rf is not None:
                dn = _safe_getattr(rf, "declaredName")
                if dn:
                    return str(dn)
    return None


def _split_part_and_port(chain_elems: list[Any]) -> tuple[str | None, str | None]:
    """From a feature chain like `[ccr, gpm, alertOutA]` return `(part_qname, port_qname)`."""
    if not chain_elems:
        return None, None
    port_el = None
    part_el = None
    for el in chain_elems:
        if isinstance(el, PortUsage):
            port_el = el
        elif isinstance(el, PartUsage):
            part_el = el
    return (
        _best_qname(part_el) if part_el is not None else None,
        _best_qname(port_el) if port_el is not None else None,
    )
