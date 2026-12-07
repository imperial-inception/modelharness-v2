"""ModelHarness v2 — Frozen Strict Pydantic v2 Data Contracts.

All cross-layer schemas enforce `ConfigDict(extra="forbid", frozen=True, strict=True)`
for immutability, zero unexpected fields, and deterministic canonical SHA-256 sealing.
"""

from __future__ import annotations

import hashlib
import json
from typing import Annotated, Any, Literal, Sequence

from pydantic import BaseModel, ConfigDict, Field

from core.parser_adapter import compute_requirement_hash

STRICT_FROZEN_CONFIG = ConfigDict(extra="forbid", frozen=True, strict=True)

DALLevel = Literal["DAL-A", "DAL-B", "DAL-C", "DAL-D", "DAL-E", "QM"]
VerificationMethod = Literal["Inspection", "Analysis", "Demonstration", "Test"]
BoundaryRole = Literal["soi", "internal", "external"]
TargetPackage = Literal["Requirements", "Logical", "Physical", "Verification"]
ConstraintOperator = Literal["<=", "<", ">=", ">", "=="]
ConstraintMetric = Literal["latency", "mass", "power"]
ScreeningStatus = Literal["PASS", "QUARANTINE"]


class BaselineSignatureError(ValueError):
    """Raised when a SignedBaseline is unsigned, incomplete, or SHA-256 tampered."""


class StrictModel(BaseModel):
    """Base class enforcing frozen, strict, extra-forbid Pydantic v2 semantics."""

    model_config = STRICT_FROZEN_CONFIG


# ---------------------------------------------------------------------------
# Layer 0 — Requirements Ingestion & Quality Screening
# ---------------------------------------------------------------------------


class RequirementRow(StrictModel):
    """Raw structured requirement row ingested from CSV/Excel or single-req input."""

    req_id: str
    parent_req_id: str | None = None
    text: str
    dal: str = ""
    verification_method: str = ""
    owner: str = ""


class QualityScreeningResult(StrictModel):
    """Deterministic Layer 0 quality screening verdict."""

    req_id: str
    parent_req_id: str | None = None
    raw_text: str
    dal: str
    verification_method: str
    owner: str
    ears_pattern: str
    is_compound: bool
    missing_fields: tuple[str, ...] = ()
    vague_terms: tuple[str, ...] = ()
    quarantine_reasons: tuple[str, ...] = ()
    status: ScreeningStatus


# ---------------------------------------------------------------------------
# Layer 1 — Linked Multi-Claim IntentBundle
# ---------------------------------------------------------------------------


class SourceSpan(StrictModel):
    """Character-level grounding span connecting an extracted claim back to raw text."""

    claim_index: int
    text_excerpt: str
    start_char: int = 0
    end_char: int = 0


class EntityClaim(StrictModel):
    """Extracted architectural entity (SoI, internal LRU/module/switch, or external actor)."""

    claim_type: Literal["entity"] = "entity"
    name: str
    role: BoundaryRole | None = None
    library_type: str | None = None
    parent_entity: str | None = None
    processing_latency_ms: float | None = None
    mass_kg: float | None = None
    power_draw_w: float | None = None
    switch_id: str | None = None
    channel: Literal["ChannelA", "ChannelB", "None"] = "None"


class InterfaceFlowClaim(StrictModel):
    """Extracted directed interface flow preserving DAL, switch routing, and boundary semantics."""

    claim_type: Literal["interface_flow"] = "interface_flow"
    flow_id: str
    source_entity: str
    target_entity: str
    payload: str
    verb: str = "transmit"
    dal: DALLevel = "DAL-A"
    port_type_name: str | None = None
    channel_a_switch: str | None = None
    channel_b_switch: str | None = None
    is_boundary_crossing: bool = False
    trigger_state: str | None = None


class BehaviorStateClaim(StrictModel):
    """Extracted logical state machine or functional action allocated to a physical LRU."""

    claim_type: Literal["behavior_state"] = "behavior_state"
    behavior_kind: Literal["state", "action"]
    name: str
    allocated_to: str
    trigger_condition: str | None = None
    states: tuple[str, ...] = ()


class ConstraintClaim(StrictModel):
    """Extracted quantitative budget constraint bound across path entities."""

    claim_type: Literal["constraint"] = "constraint"
    name: str
    metric: ConstraintMetric = "latency"
    operator: ConstraintOperator = "<="
    limit_value: float
    limit_unit: str = "ms"
    path_entities: tuple[str, ...] = ()
    target_flow_id: str | None = None


class VerificationClaim(StrictModel):
    """Extracted V-Model verification specification binding IADT method and DAL."""

    claim_type: Literal["verification"] = "verification"
    verification_name: str
    method: VerificationMethod
    dal: DALLevel


ClaimUnion = Annotated[
    EntityClaim
    | InterfaceFlowClaim
    | BehaviorStateClaim
    | ConstraintClaim
    | VerificationClaim,
    Field(discriminator="claim_type"),
]


class IntentBundle(StrictModel):
    """Structured Layer 1 extraction preserving all linked compound claims of a single requirement."""

    req_id: str
    parent_req_id: str | None = None
    raw_text: str
    dal: DALLevel
    verification_method: VerificationMethod
    owner: str
    source_text_hash: str
    claims: tuple[ClaimUnion, ...]
    rag_citations: tuple[str, ...] = ()
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source_spans: tuple[SourceSpan, ...] = ()
    ambiguity_flags: tuple[str, ...] = ()
    satisfied_by: str | None = None

    def expected_text_hash(self) -> str:
        return compute_requirement_hash(self.raw_text)


# ---------------------------------------------------------------------------
# Gate 1 — Human-Signed SHA-256 Baseline
# ---------------------------------------------------------------------------


class SignedBaseline(StrictModel):
    """Cryptographically sealed Gate 1 output consumed by Layer 2 & Layer 3."""

    package_name: str
    soi_name: str
    bundles: tuple[IntentBundle, ...]
    quarantined_ids: tuple[str, ...] = ()
    reviewer_id: str
    timestamp: str
    rationale: str
    bundle_sha256: str
    human_overridden: bool = False
    req_version: str = "1.0"

    @staticmethod
    def compute_bundles_sha256(bundles: Sequence[IntentBundle]) -> str:
        """Compute canonical SHA-256 hex digest over bundles sorted by req_id."""
        ordered = sorted(bundles, key=lambda b: b.req_id)
        canonical_payload = json.dumps(
            [json.loads(b.model_dump_json()) for b in ordered],
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical_payload.encode("utf-8")).hexdigest()

    @classmethod
    def seal(
        cls,
        *,
        package_name: str,
        soi_name: str,
        bundles: Sequence[IntentBundle],
        reviewer_id: str,
        timestamp: str,
        rationale: str,
        quarantined_ids: Sequence[str] = (),
        human_overridden: bool = False,
        req_version: str = "1.0",
    ) -> SignedBaseline:
        """Create and sign a new SignedBaseline after verifying mandatory gate fields."""
        bundle_tuple = tuple(sorted(bundles, key=lambda b: b.req_id))
        if not bundle_tuple:
            raise BaselineSignatureError("Cannot sign an empty baseline (0 IntentBundles).")
        if not reviewer_id.strip():
            raise BaselineSignatureError("Gate 1 requires a non-empty reviewer_id.")
        if not timestamp.strip():
            raise BaselineSignatureError("Gate 1 requires a non-empty ISO-8601 timestamp.")
        if human_overridden and not rationale.strip():
            raise BaselineSignatureError(
                "Gate 1 mandates a non-empty rationale whenever a human overrides extracted claims."
            )
        digest = cls.compute_bundles_sha256(bundle_tuple)
        return cls(
            package_name=package_name,
            soi_name=soi_name,
            bundles=bundle_tuple,
            quarantined_ids=tuple(sorted(set(quarantined_ids))),
            reviewer_id=reviewer_id.strip(),
            timestamp=timestamp.strip(),
            rationale=rationale.strip(),
            bundle_sha256=digest,
            human_overridden=human_overridden,
            req_version=req_version,
        )

    def verify_signature(self) -> bool:
        """Return True iff signature, reviewer metadata, and bundle digest are intact."""
        try:
            self.assert_valid_signature()
            return True
        except BaselineSignatureError:
            return False

    def assert_valid_signature(self) -> None:
        """Raise BaselineSignatureError if the baseline is unsigned, empty, or tampered."""
        if not self.bundles:
            raise BaselineSignatureError("SignedBaseline contains zero bundles.")
        if not self.reviewer_id.strip():
            raise BaselineSignatureError("SignedBaseline missing reviewer_id.")
        if not self.timestamp.strip():
            raise BaselineSignatureError("SignedBaseline missing timestamp.")
        if self.human_overridden and not self.rationale.strip():
            raise BaselineSignatureError("SignedBaseline with human override is missing rationale.")
        if not self.bundle_sha256 or len(self.bundle_sha256) != 64:
            raise BaselineSignatureError("SignedBaseline has missing or malformed SHA-256 digest.")
        expected = self.compute_bundles_sha256(self.bundles)
        if self.bundle_sha256 != expected:
            raise BaselineSignatureError(
                f"SignedBaseline tamper detected: expected SHA-256 {expected}, found {self.bundle_sha256}."
            )


# ---------------------------------------------------------------------------
# Layer 2 — Architecture Decision Table (ADT) Directives
# ---------------------------------------------------------------------------


class ConstructDirective(StrictModel):
    """Deterministic mapping directive returned by GoRules zen-engine ADT evaluation."""

    rule_id: str
    claim_type: str
    sysml_construct: str
    target_package: TargetPackage
    conjugation_policy: str
    redundancy_policy: str = "none"
    validation_tags: tuple[str, ...] = ()


class UnmappedPatternRecord(StrictModel):
    """Explicit Quarantine record produced whenever zen-engine returns {}."""

    req_id: str
    claim_type: str
    table_name: str
    input_payload: dict[str, Any]
    reason: str = "UNMAPPED_PATTERN"


# ---------------------------------------------------------------------------
# Layer 3 — Canonical SemanticModelGraph (IR for Layer 5 Emitter)
# ---------------------------------------------------------------------------


class GraphProvenance(StrictModel):
    req_id: str
    req_version: str
    source_text_hash: str
    rule_id: str
    approver_id: str
    approval_timestamp: str
    rationale: str


class GraphRequirement(StrictModel):
    req_id: str
    def_name: str
    usage_name: str
    doc_text: str
    dal: DALLevel
    verification_method: VerificationMethod
    owner: str
    parent_req_id: str | None = None
    provenance: GraphProvenance


class GraphDerivation(StrictModel):
    parent_usage: str
    child_usage: str


class GraphItemDef(StrictModel):
    name: str
    supertype: str | None = None  # e.g., "ARINC664Frame"


class GraphPortDef(StrictModel):
    name: str
    item_name: str
    item_type: str
    supertype: str | None = None  # e.g., "ARINC664Port"


class GraphPortUsage(StrictModel):
    owner_def: str
    port_name: str
    port_def: str
    is_conjugated: bool


class GraphEntity(StrictModel):
    canonical_id: str
    def_name: str
    usage_name: str
    role: BoundaryRole
    library_type: str
    parent_entity: str | None = None
    processing_latency_ms: float | None = None
    mass_kg: float | None = None
    power_draw_w: float | None = None
    switch_id: str | None = None
    channel_a: bool | None = None
    channel_b: bool | None = None


class GraphBinding(StrictModel):
    soi_port: str
    internal_part_path: str
    internal_port: str


class GraphConnection(StrictModel):
    scope: Literal["soi", "context"]
    source_path: str
    target_path: str


class GraphFlow(StrictModel):
    scope: Literal["soi", "context"]
    flow_name: str
    payload: str
    source_path: str
    target_path: str
    dal: DALLevel | None = None
    channel_a: bool | None = None
    channel_b: bool | None = None
    switch_a: str | None = None
    switch_b: str | None = None
    source_req_id: str = ""
    logical_flow_id: str = ""


class GraphState(StrictModel):
    def_name: str
    usage_name: str
    states: tuple[str, ...]
    allocated_to: str


class GraphAction(StrictModel):
    def_name: str
    usage_name: str
    allocated_to: str


class GraphAllocation(StrictModel):
    logical_member: str
    physical_target_path: str
    source_req_id: str = ""


class GraphSatisfy(StrictModel):
    req_usage_name: str
    satisfying_path: str


class GraphConstraint(StrictModel):
    def_name: str
    usage_name: str
    metric: ConstraintMetric
    operator: ConstraintOperator
    path_expr_parts: tuple[str, ...]  # e.g. ("fmc.processingLatency", "acsA.processingLatency", "cas.processingLatency")
    limit_value: float
    limit_unit: str
    source_req_id: str
    target_flow_id: str | None = None


class GraphMathRollup(StrictModel):
    constraint_name: str
    source_req_id: str
    actual_value: float
    limit_value: float
    unit: str
    margin: float
    passed: bool


class GraphVerification(StrictModel):
    def_name: str
    usage_name: str
    req_usage_name: str
    method: VerificationMethod
    dal: DALLevel


class GraphConflict(StrictModel):
    conflict_type: Literal["naming", "port_direction", "budget", "boundary", "redundancy"]
    req_ids: tuple[str, ...]
    message: str


class SemanticModelGraph(StrictModel):
    """Canonicalized, deduplicated, lexicographically sortable IR for Layer 5 SysML emission."""

    package_name: str
    soi_name: str
    soi_def_name: str
    soi_usage_name: str
    context_usage_name: str
    logical_container_name: str
    req_version: str
    reviewer_id: str
    approval_timestamp: str
    rationale: str
    context_actors: tuple[GraphEntity, ...] = ()
    physical_parts: tuple[GraphEntity, ...] = ()
    items: tuple[GraphItemDef, ...] = ()
    port_defs: tuple[GraphPortDef, ...] = ()
    part_ports: tuple[GraphPortUsage, ...] = ()
    bindings: tuple[GraphBinding, ...] = ()
    connections: tuple[GraphConnection, ...] = ()
    flows: tuple[GraphFlow, ...] = ()
    logical_states: tuple[GraphState, ...] = ()
    logical_actions: tuple[GraphAction, ...] = ()
    allocations: tuple[GraphAllocation, ...] = ()
    requirements: tuple[GraphRequirement, ...] = ()
    derivations: tuple[GraphDerivation, ...] = ()
    satisfies: tuple[GraphSatisfy, ...] = ()
    constraints: tuple[GraphConstraint, ...] = ()
    verifications: tuple[GraphVerification, ...] = ()
    provenance_records: tuple[GraphProvenance, ...] = ()
    math_rollups: tuple[GraphMathRollup, ...] = ()
    conflicts: tuple[GraphConflict, ...] = ()
    directives_applied: tuple[ConstructDirective, ...] = ()

    @property
    def provenance_by_req_id(self) -> dict[str, GraphProvenance]:
        return {p.req_id: p for p in self.provenance_records}
