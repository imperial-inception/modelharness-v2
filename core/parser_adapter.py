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
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Iterator, Sequence, TypeVar

import sysml
from sysml import (
    ActionDefinition,
    ActionUsage,
    AllocationUsage,
    AssertConstraintUsage,
    AttributeUsage,
    BindingConnectorAsUsage,
    Comment,
    ConjugatedPortDefinition,
    ConjugatedPortTyping,
    ConnectionUsage,
    ConstraintDefinition,
    ConstraintUsage,
    Definition,
    Dependency,
    Documentation,
    ExhibitStateUsage,
    Expression,
    FeatureChainExpression,
    FeatureReferenceExpression,
    FeatureValue,
    FlowUsage,
    ItemDefinition,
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
    PerformActionUsage,
    PortDefinition,
    PortUsage,
    ReferenceSubsetting,
    ReferenceUsage,
    RequirementDefinition,
    RequirementUsage,
    RequirementVerificationMembership,
    SatisfyRequirementUsage,
    SdkError,
    StateDefinition,
    StateUsage,
    UnresolvedReference,
    Usage,
    VerificationCaseDefinition,
    VerificationCaseUsage,
    standard_library,
)
from sysml.base import NotImplementedInToolkit

if TYPE_CHECKING:
    from core.schemas import UnmanagedAstSlice

_T = TypeVar("_T")

DEFAULT_LIBRARIES_DIR = Path(__file__).resolve().parent.parent / "libraries"
LIBRARY_PACKAGE_NAMES = frozenset({"AvionicsLibrary", "TraceabilityLibrary", "ConceptProfileLibrary"})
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

@dataclass(frozen=True)
class UnitSpec:
    """Dimensional unit descriptor supporting both linear scaling and affine offsets (`degC <-> K`).

    Supports legacy 3-tuple unpacking `(dimension, scale, canonical_symbol)` for backward compatibility.
    """

    dimension: str
    scale: float
    canonical_symbol: str
    offset: float = 0.0

    def __iter__(self) -> Iterator[Any]:
        yield self.dimension
        yield self.scale
        yield self.canonical_symbol

    def __getitem__(self, idx: int) -> Any:
        return (self.dimension, self.scale, self.canonical_symbol, self.offset)[idx]

    def to_base(self, value: float) -> float:
        return (value + self.offset) * self.scale

    def from_base(self, base_value: float) -> float:
        return (base_value / self.scale) - self.offset


# Unit conversion specs to canonical SI base units
UNIT_TABLE: dict[str, UnitSpec] = {
    # Duration -> seconds (s)
    "s": UnitSpec("duration", 1.0, "s"),
    "second": UnitSpec("duration", 1.0, "s"),
    "ms": UnitSpec("duration", 1e-3, "ms"),
    "millisecond": UnitSpec("duration", 1e-3, "ms"),
    "us": UnitSpec("duration", 1e-6, "us"),
    "microsecond": UnitSpec("duration", 1e-6, "us"),
    "ns": UnitSpec("duration", 1e-9, "ns"),
    "nanosecond": UnitSpec("duration", 1e-9, "ns"),
    "min": UnitSpec("duration", 60.0, "min"),
    "minute": UnitSpec("duration", 60.0, "min"),
    "h": UnitSpec("duration", 3600.0, "h"),
    "hour": UnitSpec("duration", 3600.0, "h"),
    "hours": UnitSpec("duration", 3600.0, "h"),
    "d": UnitSpec("duration", 86400.0, "d"),
    "day": UnitSpec("duration", 86400.0, "d"),
    "days": UnitSpec("duration", 86400.0, "d"),
    # Mass -> kilograms (kg)
    "kg": UnitSpec("mass", 1.0, "kg"),
    "kilogram": UnitSpec("mass", 1.0, "kg"),
    "g": UnitSpec("mass", 1e-3, "g"),
    "gram": UnitSpec("mass", 1e-3, "g"),
    "mg": UnitSpec("mass", 1e-6, "mg"),
    "milligram": UnitSpec("mass", 1e-6, "mg"),
    "lb": UnitSpec("mass", 0.45359237, "lb"),
    "pound": UnitSpec("mass", 0.45359237, "lb"),
    "poundMass": UnitSpec("mass", 0.45359237, "lb"),
    # Power -> watts (W)
    "W": UnitSpec("power", 1.0, "W"),
    "watt": UnitSpec("power", 1.0, "W"),
    "mW": UnitSpec("power", 1e-3, "mW"),
    "milliwatt": UnitSpec("power", 1e-3, "mW"),
    "kW": UnitSpec("power", 1e3, "kW"),
    "kilowatt": UnitSpec("power", 1e3, "kW"),
    # Temperature -> Kelvin (K) with affine Celsius offset +273.15 (`SE-3`)
    "K": UnitSpec("temperature", 1.0, "K", 0.0),
    "kelvin": UnitSpec("temperature", 1.0, "K", 0.0),
    "degC": UnitSpec("temperature", 1.0, "degC", 273.15),
    "degreeCelsius": UnitSpec("temperature", 1.0, "degC", 273.15),
    "°C": UnitSpec("temperature", 1.0, "degC", 273.15),
    "°C_abs": UnitSpec("temperature", 1.0, "degC", 273.15),
    "celsius": UnitSpec("temperature", 1.0, "degC", 273.15),
    # Data Rate -> bits per second (bps)
    "bps": UnitSpec("data_rate", 1.0, "bps"),
    "bitPerSecond": UnitSpec("data_rate", 1.0, "bps"),
    "bit/s": UnitSpec("data_rate", 1.0, "bps"),
    "kbps": UnitSpec("data_rate", 1e3, "kbps"),
    "kilobitPerSecond": UnitSpec("data_rate", 1e3, "kbps"),
    "Mbps": UnitSpec("data_rate", 1e6, "Mbps"),
    "megabitPerSecond": UnitSpec("data_rate", 1e6, "Mbps"),
    "Gbps": UnitSpec("data_rate", 1e9, "Gbps"),
    "gigabitPerSecond": UnitSpec("data_rate", 1e9, "Gbps"),
    "B/s": UnitSpec("data_rate", 8.0, "B/s"),
    "MBps": UnitSpec("data_rate", 8e6, "MBps"),
    "megabytePerSecond": UnitSpec("data_rate", 8e6, "MBps"),
    "MB/s": UnitSpec("data_rate", 8e6, "MBps"),
    # Frequency -> hertz (Hz)
    "Hz": UnitSpec("frequency", 1.0, "Hz"),
    "hertz": UnitSpec("frequency", 1.0, "Hz"),
    "kHz": UnitSpec("frequency", 1e3, "kHz"),
    "kilohertz": UnitSpec("frequency", 1e3, "kHz"),
    "MHz": UnitSpec("frequency", 1e6, "MHz"),
    "megahertz": UnitSpec("frequency", 1e6, "MHz"),
    "GHz": UnitSpec("frequency", 1e9, "GHz"),
    "gigahertz": UnitSpec("frequency", 1e9, "GHz"),
    # Ratio / Percentage -> dimensionless fraction (1.0 == 100%)
    "ratio": UnitSpec("ratio", 1.0, "ratio"),
    "%": UnitSpec("ratio", 0.01, "pct"),
    "pct": UnitSpec("ratio", 0.01, "pct"),
    "percent": UnitSpec("ratio", 0.01, "pct"),
    # Dimensionless scalar
    "": UnitSpec("scalar", 1.0, ""),
}


_TOLERANCE_BOUND_RE = re.compile(
    r"([-+]?\d+(?:\.\d+)?)\s*(?:\+/-|±)\s*(\d+(?:\.\d+)?)\s*([A-Za-z%/°_]+)"
)
_RANGE_BOUND_RE = re.compile(
    r"(?:between\s+)?([-+]?\d+(?:\.\d+)?)\s*(?:to|\.\.|and)\s*([-+]?\d+(?:\.\d+)?)\s*([A-Za-z%/°_]+)",
    re.IGNORECASE,
)


def parse_bilateral_bound(text: str) -> tuple[tuple[str, float, str], ...]:
    """Decompose bilateral tolerance (`100 +/- 5 ms`) or range (`-55..85 degC`) into paired bounds (`SE-3`)."""
    tol = _TOLERANCE_BOUND_RE.search(text)
    if tol:
        center = float(tol.group(1))
        delta = float(tol.group(2))
        unit = tol.group(3)
        return ((">=", round(center - delta, 9), unit), ("<=", round(center + delta, 9), unit))

    rng = _RANGE_BOUND_RE.search(text)
    if rng:
        low = float(rng.group(1))
        high = float(rng.group(2))
        unit = rng.group(3)
        lo_v, hi_v = (low, high) if low <= high else (high, low)
        return ((">=", lo_v, unit), ("<=", hi_v, unit))

    return ()


def compute_requirement_hash(text: str) -> str:
    """Compute canonical SHA-256 hash of requirement text (whitespace-normalized)."""
    normalized = " ".join(text.strip().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Quantity:
    """Unit-aware numeric quantity with SI base & affine conversion (`degC <-> K`)."""

    value: float
    unit: str = ""
    dimension: str = "scalar"

    @property
    def base_value(self) -> float:
        spec = UNIT_TABLE.get(self.unit)
        if spec is None:
            return self.value
        return spec.to_base(self.value)

    def to_unit(self, target_unit: str) -> Quantity:
        if target_unit == self.unit:
            return self
        src_spec = UNIT_TABLE.get(self.unit)
        dst_spec = UNIT_TABLE.get(target_unit)
        if src_spec is None or dst_spec is None:
            raise ValueError(f"Unsupported unit conversion: {self.unit!r} -> {target_unit!r}")
        if src_spec.dimension != dst_spec.dimension:
            raise ValueError(
                f"Incompatible physical dimensions: {self.unit!r} ({src_spec.dimension}) vs "
                f"{target_unit!r} ({dst_spec.dimension})"
            )
        converted = dst_spec.from_base(src_spec.to_base(self.value))
        return Quantity(value=converted, unit=dst_spec.canonical_symbol, dimension=dst_spec.dimension)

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
class ItemDefinitionInfo:
    name: str
    qualified_name: str
    owner_qname: str
    direct_supertypes: tuple[str, ...] = ()
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class PortDefinitionInfo:
    name: str
    qualified_name: str
    owner_qname: str
    direct_supertypes: tuple[str, ...] = ()
    items: tuple[PortItemInfo, ...] = ()
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class StateInfo:
    name: str
    qualified_name: str
    owner_qname: str
    is_definition: bool
    type_names: tuple[str, ...] = ()
    substates: tuple[str, ...] = ()
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class ActionInfo:
    name: str
    qualified_name: str
    owner_qname: str
    is_definition: bool
    type_names: tuple[str, ...] = ()
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class RefineInfo:
    name: str | None
    qualified_name: str
    owner_qname: str
    source_chain: tuple[str, ...]
    target_chain: tuple[str, ...]
    source_qname: str | None
    target_qname: str | None
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class TraceInfo:
    name: str | None
    qualified_name: str
    owner_qname: str
    source_chain: tuple[str, ...]
    target_chain: tuple[str, ...]
    source_qname: str | None
    target_qname: str | None
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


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
    direct_supertypes: tuple[str, ...] = ()
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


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
    def_name: str | None = None
    rationale_text: str | None = None
    req_meta: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, dict[str, Any]] = field(default_factory=dict)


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
    cameo_bundle_element_estimate: int = 0
    context_container_name: str = "systemContext"
    logical_container_name: str = "logicalFunctions"
    item_defs: list[ItemDefinitionInfo] = field(default_factory=list)
    port_defs: list[PortDefinitionInfo] = field(default_factory=list)
    states: list[StateInfo] = field(default_factory=list)
    actions: list[ActionInfo] = field(default_factory=list)
    refines: list[RefineInfo] = field(default_factory=list)
    traces: list[TraceInfo] = field(default_factory=list)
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

    def close(self) -> None:
        """Deterministically close the native Rust `sysmlv2_abi.dll` session handle (`SA-1`)."""
        if self.model is not None:
            _close_model_handle(self.model)
            self.model = None

    def __enter__(self) -> LoadedModel:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


def _close_model_handle(model: Model | None) -> None:
    if model is None:
        return
    try:
        backend = getattr(model, "_backend", None)
        if backend is not None and hasattr(backend, "close"):
            backend.close()
        cache = getattr(model, "_cache", None)
        if isinstance(cache, dict):
            cache.clear()
    except Exception:
        pass


def run_in_16mb_thread(
    fn: Callable[[], _T],
    *,
    stack_size_bytes: int = DEFAULT_WORKER_STACK_BYTES,
) -> _T:
    """Execute a native Rust `sysml-sdk` callable inside an isolated 16 MB-stack worker thread (`SA-1`)."""
    result_box: list[Any] = [None]
    error_box: list[BaseException | None] = [None]

    def _worker() -> None:
        try:
            result_box[0] = fn()
        except BaseException as exc:  # noqa: BLE001
            error_box[0] = exc

    prev_stack = threading.stack_size(stack_size_bytes)
    try:
        thread = threading.Thread(target=_worker, name="mh-sysml-16mb-worker")
        thread.start()
        thread.join()
    finally:
        threading.stack_size(prev_stack)

    if error_box[0] is not None:
        raise error_box[0]
    return result_box[0]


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
                if lq.dimension == "ratio" and rq.dimension == "ratio":
                    target_unit = lq.unit or rq.unit or "ratio"
                    u_spec = UNIT_TABLE.get(target_unit, UNIT_TABLE["ratio"])
                    prod_val = u_spec.from_base(lq.base_value * rq.base_value)
                    return Quantity(prod_val, u_spec.canonical_symbol, "ratio"), expr_str, None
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


def _collect_direct_supertypes(type_el: Any) -> tuple[str, ...]:
    """Collect declared names of direct (non-transitive) supertypes (`:>`) only."""
    names: list[str] = []
    for spec in _safe_getattr(type_el, "ownedSpecialization", []) or []:
        gen = _safe_getattr(spec, "general")
        if gen is not None:
            gname = _safe_getattr(gen, "declaredName")
            if gname and gname not in names:
                names.append(str(gname))
    return tuple(names)


def _discover_pack_library_files() -> dict[str, Path]:
    """Auto-discover `.sysml` library packages under `packs/*/libraries/*.sysml` by stem name."""
    packs_dir = DEFAULT_LIBRARIES_DIR.parent / "packs"
    found: dict[str, Path] = {}
    if packs_dir.is_dir():
        for lib_file in sorted(packs_dir.glob("*/libraries/*.sysml")):
            found.setdefault(lib_file.stem, lib_file.resolve())
    return found


def load_sysml_model(
    model_path: str | Path,
    *,
    extra_library_files: Sequence[str | Path] | None = None,
    extra_library_packages: Sequence[str] | None = None,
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
    imported_namespaces: set[str] = set()
    for root in solo_model.roots:
        for member in _safe_getattr(root, "ownedMember", []) or []:
            if isinstance(member, Package):
                pname = _safe_getattr(member, "declaredName")
                if pname:
                    embedded_top_pkgs.add(str(pname))
                for rel in _safe_getattr(member, "ownedRelationship", []) or []:
                    imp_ns = _safe_getattr(rel, "importedNamespace")
                    if imp_ns is not None:
                        ns_name = _safe_getattr(imp_ns, "declaredName")
                        if ns_name:
                            imported_namespaces.add(str(ns_name))

    paths_to_load: list[str] = []
    loaded_library_paths: set[Path] = set()
    pack_lib_map = _discover_pack_library_files()

    if include_workspace_libraries and DEFAULT_LIBRARIES_DIR.is_dir():
        for lib_file in sorted(DEFAULT_LIBRARIES_DIR.glob("*.sysml")):
            resolved_lib = lib_file.resolve()
            if resolved_lib == target_path:
                continue
            if lib_file.stem in embedded_top_pkgs:
                continue
            paths_to_load.append(str(resolved_lib))
            loaded_library_paths.add(resolved_lib)

        # Also auto-load pack libraries when not already embedded in target_path
        for stem, plib in sorted(pack_lib_map.items()):
            if plib == target_path or stem in embedded_top_pkgs or plib in loaded_library_paths:
                continue
            paths_to_load.append(str(plib))
            loaded_library_paths.add(plib)

    if extra_library_files:
        for extra in extra_library_files:
            resolved_extra = Path(extra).resolve()
            if resolved_extra != target_path and resolved_extra not in loaded_library_paths:
                if resolved_extra.stem in embedded_top_pkgs:
                    continue
                paths_to_load.append(str(resolved_extra))
                loaded_library_paths.add(resolved_extra)

    if paths_to_load:
        # Deterministically free throwaway solo_model C-heap session (`SA-1`)
        _close_model_handle(solo_model)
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

    # Identify library packages vs target packages dynamically (`MH-SYS-08`)
    known_lib_dirs = {DEFAULT_LIBRARIES_DIR.resolve()} | {p.parent for p in pack_lib_map.values()}
    if extra_library_files:
        known_lib_dirs.update(Path(p).resolve().parent for p in extra_library_files)

    target_is_library_file = target_path.parent in known_lib_dirs
    dynamic_lib_names = set(LIBRARY_PACKAGE_NAMES) | set(pack_lib_map.keys()) | set(extra_library_packages or ())
    if extra_library_files:
        dynamic_lib_names.update(Path(p).stem for p in extra_library_files)
    excluded_pkgs = set() if target_is_library_file else dynamic_lib_names

    all_elements = model.all()
    target_elements: list[Any] = []
    bundle_elements: list[Any] = []
    target_pkg_set: set[str] = set()
    user_file_pkgs = embedded_top_pkgs | target_pkg_set

    for el in all_elements:
        top_pkg = _top_package_name(el)
        if top_pkg is None:
            continue
        if top_pkg in user_file_pkgs or top_pkg not in excluded_pkgs:
            bundle_elements.append(el)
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
    loaded.cameo_bundle_element_estimate = sum(
        1
        for el in bundle_elements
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
    """Populate clean domain dataclasses from target AST elements (including all 9 v2.1 AST projections)."""

    # 0A. Item Definitions & Port Definitions
    for el in target_elements:
        if isinstance(el, ItemDefinition) and not isinstance(el, PartDefinition):
            loaded.item_defs.append(
                ItemDefinitionInfo(
                    name=str(_safe_getattr(el, "declaredName") or ""),
                    qualified_name=_best_qname(el),
                    owner_qname=_best_qname(_safe_getattr(el, "owner")),
                    direct_supertypes=_collect_direct_supertypes(el),
                    metadata=_extract_metadata_dict(el),
                )
            )
        elif isinstance(el, PortDefinition) and not isinstance(el, ConjugatedPortDefinition):
            loaded.port_defs.append(
                PortDefinitionInfo(
                    name=str(_safe_getattr(el, "declaredName") or ""),
                    qualified_name=_best_qname(el),
                    owner_qname=_best_qname(_safe_getattr(el, "owner")),
                    direct_supertypes=_collect_direct_supertypes(el),
                    items=_extract_port_items(el, is_conjugated=False),
                    metadata=_extract_metadata_dict(el),
                )
            )

    # 0B. States & Actions (Definitions + Usages)
    for el in target_elements:
        if isinstance(el, (StateDefinition, StateUsage, ExhibitStateUsage)):
            is_sdef = isinstance(el, StateDefinition)
            stypes: list[str] = []
            for typing in _safe_getattr(el, "ownedTyping", []) or []:
                t = _safe_getattr(typing, "type")
                if t is not None and _safe_getattr(t, "declaredName"):
                    stypes.append(str(_safe_getattr(t, "declaredName")))
            substates = tuple(
                str(_safe_getattr(sub, "declaredName"))
                for sub in (_safe_getattr(el, "ownedMember", []) or [])
                if isinstance(sub, StateUsage) and _safe_getattr(sub, "declaredName")
            )
            loaded.states.append(
                StateInfo(
                    name=str(_safe_getattr(el, "declaredName") or ""),
                    qualified_name=_best_qname(el),
                    owner_qname=_best_qname(_safe_getattr(el, "owner")),
                    is_definition=is_sdef,
                    type_names=tuple(stypes),
                    substates=substates,
                    metadata=_extract_metadata_dict(el),
                )
            )
        elif isinstance(el, (ActionDefinition, ActionUsage, PerformActionUsage)) and not isinstance(
            el, (VerificationCaseDefinition, VerificationCaseUsage, FlowUsage, StateDefinition, StateUsage)
        ):
            is_adef = isinstance(el, ActionDefinition)
            atypes: list[str] = []
            for typing in _safe_getattr(el, "ownedTyping", []) or []:
                t = _safe_getattr(typing, "type")
                if t is not None and _safe_getattr(t, "declaredName"):
                    atypes.append(str(_safe_getattr(t, "declaredName")))
            loaded.actions.append(
                ActionInfo(
                    name=str(_safe_getattr(el, "declaredName") or ""),
                    qualified_name=_best_qname(el),
                    owner_qname=_best_qname(_safe_getattr(el, "owner")),
                    is_definition=is_adef,
                    type_names=tuple(atypes),
                    metadata=_extract_metadata_dict(el),
                )
            )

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

    # 2. Parts (Definitions and Usages — excluding ConnectionUsage/AllocationUsage subclasses)
    for el in target_elements:
        if not isinstance(el, (PartDefinition, PartUsage)) or isinstance(el, ConnectionUsage):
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
        direct_supers = _collect_direct_supertypes(el)
        all_type_labels = set(type_names) | set(supertypes) | {name}
        metas = _extract_metadata_dict(el)
        boundary_role = str(metas.get("BoundaryRole", {}).get("role", "")).lower()

        is_external = (
            "ExternalActor" in all_type_labels
            or boundary_role == "external"
            or any(lbl.startswith("External") for lbl in type_names)
        )
        is_soi = "SystemOfInterest" in all_type_labels or boundary_role == "soi"
        is_switch = bool({"ACS", "ARS", "ProfileACS", "ProfileARS"} & all_type_labels)

        # Auto-detect existing logical & context container usage names
        if not is_def and name:
            if owner_qname.endswith("::Logical") and not type_names:
                loaded.logical_container_name = name
            elif owner_qname.endswith("::Physical") and not type_names:
                loaded.context_container_name = name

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
            direct_supertypes=direct_supers,
            metadata=metas,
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

        # Extract doc text & RequirementDefinition name
        doc_parts: list[str] = []
        req_def_name: str | None = None
        for typing in _safe_getattr(el, "ownedTyping", []) or []:
            t = _safe_getattr(typing, "type")
            if isinstance(t, RequirementDefinition):
                t_dn = _safe_getattr(t, "declaredName")
                if t_dn:
                    req_def_name = str(t_dn)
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

        rationale_meta = metas.get("Rationale", {})
        rationale_text = str(rationale_meta["text"]).strip() if "text" in rationale_meta else None
        req_meta = dict(metas.get("RequirementMeta", {}))

        rinfo = RequirementInfo(
            name=name,
            short_name=str(short_name) if short_name else None,
            req_id=req_id,
            qualified_name=qname,
            owner_qname=_best_qname(owner),
            doc_text=" ".join(doc_parts),
            provenance=prov,
            declared_parent_id=declared_parent_id,
            def_name=req_def_name,
            rationale_text=rationale_text,
            req_meta=req_meta,
            metadata=metas,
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
            conn_metas = _extract_metadata_dict(el)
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

            if ("RefinementLink" in cdef_names or "RefinementMetadata" in conn_metas) and len(ends) >= 2:
                s_elems, s_chain = _extract_end_chain(ends[0])
                t_elems, t_chain = _extract_end_chain(ends[1])
                loaded.refines.append(
                    RefineInfo(
                        name=_safe_getattr(el, "declaredName"),
                        qualified_name=_best_qname(el),
                        owner_qname=_best_qname(_safe_getattr(el, "owner")),
                        source_chain=s_chain,
                        target_chain=t_chain,
                        source_qname=_best_qname(s_elems[-1]) if s_elems else None,
                        target_qname=_best_qname(t_elems[-1]) if t_elems else None,
                        metadata=conn_metas,
                    )
                )
                continue

            if ("TraceLink" in cdef_names or "TraceMetadata" in conn_metas) and len(ends) >= 2:
                s_elems, s_chain = _extract_end_chain(ends[0])
                t_elems, t_chain = _extract_end_chain(ends[1])
                loaded.traces.append(
                    TraceInfo(
                        name=_safe_getattr(el, "declaredName"),
                        qualified_name=_best_qname(el),
                        owner_qname=_best_qname(_safe_getattr(el, "owner")),
                        source_chain=s_chain,
                        target_chain=t_chain,
                        source_qname=_best_qname(s_elems[-1]) if s_elems else None,
                        target_qname=_best_qname(t_elems[-1]) if t_elems else None,
                        metadata=conn_metas,
                    )
                )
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


def extract_element_byte_spans(
    model_path: str | Path,
    *,
    extra_library_files: Sequence[str | Path] | None = None,
    stack_size_bytes: int = DEFAULT_WORKER_STACK_BYTES,
) -> dict[str, tuple[int, int]]:
    """Return exact UTF-8 `(start_byte, end_byte)` spans in `model_path.read_bytes()` via dry-run `Model.edit()` (`MH-SYS-06`)."""
    target_path = Path(model_path).resolve()
    if not target_path.is_file():
        return {}

    def _probe_spans() -> dict[str, tuple[int, int]]:
        lib_paths: list[str] = []
        if DEFAULT_LIBRARIES_DIR.is_dir():
            for lf in sorted(DEFAULT_LIBRARIES_DIR.glob("*.sysml")):
                if lf.resolve() != target_path:
                    lib_paths.append(str(lf.resolve()))
        for plf in _discover_pack_library_files().values():
            if plf != target_path and str(plf) not in lib_paths:
                lib_paths.append(str(plf))
        if extra_library_files:
            for elf in extra_library_files:
                rp = Path(elf).resolve()
                if rp != target_path and str(rp) not in lib_paths:
                    lib_paths.append(str(rp))

        # Open solo first to check embedded top packages so we avoid duplicate library roots
        solo = Model.from_toolkit(str(target_path), library_dir=Path(standard_library()))
        embedded: set[str] = set()
        for root in solo.roots:
            for mem in _safe_getattr(root, "ownedMember", []) or []:
                if isinstance(mem, Package) and _safe_getattr(mem, "declaredName"):
                    embedded.add(str(_safe_getattr(mem, "declaredName")))
        filtered_libs = [p for p in lib_paths if Path(p).stem not in embedded]
        if filtered_libs:
            _close_model_handle(solo)
            m = Model.from_toolkit(*filtered_libs, str(target_path), library_dir=Path(standard_library()))
        else:
            m = solo

        spans: dict[str, tuple[int, int]] = {}
        target_str = str(target_path)
        try:
            candidates: list[Any] = []
            for root in m.roots:
                for top in _safe_getattr(root, "ownedMember", []) or []:
                    if not isinstance(top, Package):
                        continue
                    top_name = str(_safe_getattr(top, "declaredName") or "")
                    if top_name in LIBRARY_PACKAGE_NAMES:
                        continue
                    candidates.append(top)
                    for sub in _safe_getattr(top, "ownedMember", []) or []:
                        candidates.append(sub)
                        if isinstance(sub, Package):
                            for leaf in _safe_getattr(sub, "ownedMember", []) or []:
                                candidates.append(leaf)

            for cand in candidates:
                qn = _best_qname(cand)
                try:
                    with m.edit(libraries="user") as editor:
                        editor.remove(cand)
                        rep = editor.check()
                        file_edits = [
                            te
                            for te in getattr(rep, "text_edits", [])
                            if Path(te.file).resolve() == target_path or te.file == target_str
                        ]
                        if len(file_edits) == 1:
                            spans[qn] = (int(file_edits[0].start), int(file_edits[0].end))
                        editor.abort()
                except Exception:
                    continue
        finally:
            _close_model_handle(m)
        return spans

    return run_in_16mb_thread(_probe_spans, stack_size_bytes=stack_size_bytes)


def extract_unmanaged_slices(
    model_path: str | Path,
    *,
    managed_top_package: str | None = None,
    managed_qnames: set[str] | None = None,
    extra_library_files: Sequence[str | Path] | None = None,
    stack_size_bytes: int = DEFAULT_WORKER_STACK_BYTES,
) -> list[UnmanagedAstSlice]:
    """Extract CRLF-safe UTF-8 byte slices of unmanaged user-authored Cameo packages/elements (`MH-SYS-06`, `SA-5`)."""
    from core.schemas import UnmanagedAstSlice

    target_path = Path(model_path).resolve()
    if not target_path.is_file():
        return []

    raw_bytes = target_path.read_bytes()
    standard_subpackages = {"Requirements", "Logical", "Physical", "Verification"}
    known_managed = set(managed_qnames or set())

    def _extract() -> list[UnmanagedAstSlice]:
        lib_paths: list[str] = []
        if DEFAULT_LIBRARIES_DIR.is_dir():
            for lf in sorted(DEFAULT_LIBRARIES_DIR.glob("*.sysml")):
                if lf.resolve() != target_path:
                    lib_paths.append(str(lf.resolve()))
        for plf in _discover_pack_library_files().values():
            if plf != target_path and str(plf) not in lib_paths:
                lib_paths.append(str(plf))
        if extra_library_files:
            for elf in extra_library_files:
                rp = Path(elf).resolve()
                if rp != target_path and str(rp) not in lib_paths:
                    lib_paths.append(str(rp))

        solo = Model.from_toolkit(str(target_path), library_dir=Path(standard_library()))
        embedded: set[str] = set()
        for root in solo.roots:
            for mem in _safe_getattr(root, "ownedMember", []) or []:
                if isinstance(mem, Package) and _safe_getattr(mem, "declaredName"):
                    embedded.add(str(_safe_getattr(mem, "declaredName")))
        filtered_libs = [p for p in lib_paths if Path(p).stem not in embedded]
        if filtered_libs:
            _close_model_handle(solo)
            m = Model.from_toolkit(*filtered_libs, str(target_path), library_dir=Path(standard_library()))
        else:
            m = solo

        slices: list[UnmanagedAstSlice] = []
        seen_qnames: set[str] = set()
        order_idx = 0
        try:
            for root in m.roots:
                for top in _safe_getattr(root, "ownedMember", []) or []:
                    if not isinstance(top, Package):
                        continue
                    top_name = str(_safe_getattr(top, "declaredName") or "")
                    if top_name in LIBRARY_PACKAGE_NAMES:
                        continue

                    # Case 1: Extra top-level user package outside main managed root package
                    if managed_top_package and top_name != managed_top_package:
                        qn = _best_qname(top)
                        raw_text = _slice_member_bytes(m, top, target_path, raw_bytes)
                        if raw_text and qn not in seen_qnames:
                            seen_qnames.add(qn)
                            slices.append(
                                UnmanagedAstSlice(
                                    owner_package="__root__",
                                    anchor_order=order_idx,
                                    element_qname=qn,
                                    raw_sysml=raw_text,
                                )
                            )
                            order_idx += 1
                        continue

                    # Case 2: Unmanaged subpackages (e.g. `package UserExtensions { ... }`) or comments inside main package
                    for sub in _safe_getattr(top, "ownedMember", []) or []:
                        if isinstance(sub, Documentation):
                            continue
                        if isinstance(sub, Package):
                            sub_name = str(_safe_getattr(sub, "declaredName") or "")
                            if sub_name not in standard_subpackages:
                                qn = _best_qname(sub)
                                raw_text = _slice_member_bytes(m, sub, target_path, raw_bytes)
                                if raw_text and qn not in seen_qnames:
                                    seen_qnames.add(qn)
                                    slices.append(
                                        UnmanagedAstSlice(
                                            owner_package="__top_package__",
                                            anchor_order=order_idx,
                                            element_qname=qn,
                                            raw_sysml=raw_text,
                                        )
                                    )
                                    order_idx += 1
                            else:
                                # Check inside standard subpackages for explicitly unmanaged Cameo members (e.g. Comment, Enum, View)
                                for leaf in _safe_getattr(sub, "ownedMember", []) or []:
                                    leaf_qn = _best_qname(leaf)
                                    is_custom_kind = isinstance(leaf, Comment) or type(leaf).__name__ in (
                                        "EnumerationDefinition",
                                        "ViewDefinition",
                                        "ViewUsage",
                                    )
                                    is_unmanaged_member = bool(known_managed) and (leaf_qn not in known_managed) and isinstance(
                                        leaf, (Definition, Usage, Comment)
                                    ) and not isinstance(leaf, MetadataUsage)
                                    if is_custom_kind or is_unmanaged_member:
                                        raw_text = _slice_member_bytes(m, leaf, target_path, raw_bytes)
                                        if raw_text and leaf_qn not in seen_qnames:
                                            seen_qnames.add(leaf_qn)
                                            slices.append(
                                                UnmanagedAstSlice(
                                                    owner_package=sub_name,
                                                    anchor_order=order_idx,
                                                    element_qname=leaf_qn,
                                                    raw_sysml=raw_text,
                                                )
                                            )
                                            order_idx += 1
                        elif isinstance(sub, Comment):
                            qn = _best_qname(sub)
                            raw_text = _slice_member_bytes(m, sub, target_path, raw_bytes)
                            if raw_text and qn not in seen_qnames:
                                seen_qnames.add(qn)
                                slices.append(
                                    UnmanagedAstSlice(
                                        owner_package="__top_package__",
                                        anchor_order=order_idx,
                                        element_qname=qn,
                                        raw_sysml=raw_text,
                                    )
                                )
                                order_idx += 1
        finally:
            _close_model_handle(m)

        return slices

    return run_in_16mb_thread(_extract, stack_size_bytes=stack_size_bytes)


def _slice_member_bytes(model: Model, member: Any, target_path: Path, raw_bytes: bytes) -> str:
    """Slice exact UTF-8 bytes for `member` via dry-run `model.edit(libraries='user')` and normalize to LF."""
    try:
        with model.edit(libraries="user") as editor:
            editor.remove(member)
            rep = editor.check()
            file_edits = [
                te
                for te in getattr(rep, "text_edits", [])
                if Path(te.file).resolve() == target_path
            ]
            editor.abort()
        if len(file_edits) != 1:
            return ""
        start = int(file_edits[0].start)
        end = int(file_edits[0].end)
        chunk = raw_bytes[start:end].decode("utf-8-sig")
        normalized = chunk.replace("\r\n", "\n").replace("\r", "\n").strip("\n")
        return normalized
    except Exception:
        return ""
