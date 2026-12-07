"""ModelHarness v2 — Layer 1 Bounded Structured Intent Extractor.

Converts Layer 0 PASS `QualityScreeningResult` records into strict frozen `IntentBundle`s
grounded by the 3-Store RAG retriever (`pipeline/retriever.py`).
NEVER emits `.sysml` syntax; refuses to process QUARANTINE rows.
"""

from __future__ import annotations

from typing import Sequence

from pydantic import BaseModel, ConfigDict, Field

from core.parser_adapter import compute_requirement_hash
from core.schemas import (
    BehaviorStateClaim,
    ConstraintClaim,
    DALLevel,
    EntityClaim,
    IntentBundle,
    InterfaceFlowClaim,
    QualityScreeningResult,
    SourceSpan,
    VerificationClaim,
    VerificationMethod,
)
from pipeline.llm_adapter import DualProviderLLMAdapter
from pipeline.retriever import ThreeStoreRetriever

SYSTEM_PROMPT = """You are Layer 1 of ModelHarness v2 — a strict aerospace systems engineering structured-JSON extractor.
RULES (NON-NEGOTIABLE):
1. Return ONLY valid JSON matching the provided JSON schema. NEVER emit SysML v2 code (`package`, `part def`, `port def`, `satisfy`, etc.).
2. Extract ALL entities, directed interface flows, states/actions, quantitative constraints, and verification specs stated in the target requirement text (never return empty lists when components or flows are named in the requirement). Use Store 1/2/3 grounding strictly for canonical entity IDs and schema structure — do not copy unrelated claims that are not mentioned in the target requirement.
3. Preserve ALL linked claims from compound requirements in one JSON object. Never collapse a compound requirement to a single verb.
4. Canonicalize hardware names using the Store 1 Glossary (e.g., "Flight Management Computer" -> "FMC", "Crew Alerting System" -> "CAS", "Air Data Sensor" -> "AirDataSensor"). Always use SHORT `library_type` names (`LRU`, `CCR`, `GPM`, `ACS`, `ARS`, `RDC`, `ExternalActor`, `SystemOfInterest`), NEVER prefixed with `AvionicsLibrary::`.
5. Mark external actors (e.g., AirDataSensor) with role="external", library_type="ExternalActor", and is_boundary_crossing=true on flows crossing between an external actor and an internal component. NEVER use the System-of-Interest (e.g., `AlertSystem`, `IMAPlatform`) as `source_entity` or `target_entity` of an `interface_flow` or inside `ConstraintClaim.path_entities` — use concrete LRUs/switches/external actors.
6. For DAL-A or DAL-B switched ARINC 664 flows, preserve channel_a_switch="ACS_A" and channel_b_switch="ACS_B" when dual redundancy is stated or required. For DAL-D/C non-critical single-channel flows, leave channel_b_switch=null.
7. Set `processing_latency_ms`, `mass_kg`, and `power_draw_w` to `null` UNLESS a component-specific numeric budget is explicitly stated in the requirement text. Whenever an end-to-end limit is stated without per-component splits, leave component values `null` and record an explicit note in `ambiguity_flags`.
"""


class _LLMExtractionPayload(BaseModel):
    """Flat, LLM-friendly strict JSON response schema with required claim arrays."""

    model_config = ConfigDict(extra="ignore")

    entities: list[EntityClaim]
    interface_flows: list[InterfaceFlowClaim]
    behaviors: list[BehaviorStateClaim]
    constraints: list[ConstraintClaim]
    verifications: list[VerificationClaim]
    satisfied_by: str | None = None
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    ambiguity_flags: list[str]


def _compute_source_spans(raw_text: str, claims: Sequence[object]) -> tuple[SourceSpan, ...]:
    """Compute best-effort character grounding spans linking claims back to raw requirement text."""
    spans: list[SourceSpan] = []
    lower_text = raw_text.lower()
    for idx, claim in enumerate(claims):
        candidates: list[str] = []
        if isinstance(claim, EntityClaim):
            candidates.append(claim.name)
        elif isinstance(claim, InterfaceFlowClaim):
            candidates.extend([claim.payload, claim.verb, claim.source_entity, claim.target_entity])
        elif isinstance(claim, BehaviorStateClaim):
            if claim.trigger_condition:
                candidates.append(claim.trigger_condition)
            candidates.append(claim.name)
        elif isinstance(claim, ConstraintClaim):
            num = f"{int(claim.limit_value)}" if float(claim.limit_value).is_integer() else f"{claim.limit_value:g}"
            candidates.extend([f"{num} {claim.limit_unit}", num])
        elif isinstance(claim, VerificationClaim):
            candidates.append(claim.method)

        for cand in candidates:
            if not cand:
                continue
            pos = lower_text.find(cand.lower())
            if pos >= 0:
                excerpt = raw_text[pos : pos + len(cand)]
                spans.append(SourceSpan(claim_index=idx, text_excerpt=excerpt, start_char=pos, end_char=pos + len(cand)))
                break
    return tuple(spans)


def extract_intent_bundle(
    screened: QualityScreeningResult,
    *,
    retriever: ThreeStoreRetriever | None = None,
    adapter: DualProviderLLMAdapter | None = None,
    update_active_store: bool = True,
) -> IntentBundle:
    """Run Layer 1 RAG-grounded structured extraction on a Layer 0 PASS requirement."""
    if screened.status != "PASS":
        raise ValueError(
            f"Layer 1 refuses quarantined requirement '{screened.req_id}': {screened.quarantine_reasons}"
        )

    ret = retriever or ThreeStoreRetriever()
    llm = adapter or DualProviderLLMAdapter()

    retrieval = ret.retrieve(
        f"{screened.req_id} {screened.raw_text} {screened.dal} {screened.verification_method}"
    )

    user_prompt = (
        f"## Grounding Context (3-Store RAG, mode={retrieval.mode})\n"
        f"{retrieval.prompt_context}\n\n"
        f"## Requirement To Extract\n"
        f"- req_id: {screened.req_id}\n"
        f"- parent_req_id: {screened.parent_req_id or 'None'}\n"
        f"- dal: {screened.dal}\n"
        f"- verification_method: {screened.verification_method}\n"
        f"- owner: {screened.owner}\n"
        f"- ears_pattern: {screened.ears_pattern}\n"
        f"- is_compound: {screened.is_compound}\n"
        f"- text: {screened.raw_text}\n\n"
        f"Extract all linked claims as JSON matching the schema."
    )

    parsed = llm.extract_structured(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=_LLMExtractionPayload,
    )

    dal_val: DALLevel = screened.dal  # type: ignore[assignment]
    ver_val: VerificationMethod = screened.verification_method  # type: ignore[assignment]

    # Normalize any qualified `AvionicsLibrary::*` library_type emitted by the LLM
    norm_entities: list[EntityClaim] = []
    for ent in parsed.entities:
        if ent.library_type and "::" in ent.library_type:
            ent = ent.model_copy(update={"library_type": ent.library_type.split("::")[-1].strip()})
        norm_entities.append(ent)

    extra_flags = list(parsed.ambiguity_flags)
    valid_constraints: list[ConstraintClaim] = []
    for con in parsed.constraints:
        if not con.path_entities:
            extra_flags.append(
                f"Constraint '{con.name}' extracted with empty path_entities; specify path components at Gate 1."
            )
            continue
        valid_constraints.append(con)

    claims_list = [
        *norm_entities,
        *parsed.interface_flows,
        *parsed.behaviors,
        *valid_constraints,
        *parsed.verifications,
    ]

    # Ensure explicit VerificationClaim matching screened IADT & DAL if LLM omitted it
    if not parsed.verifications:
        clean_id = "".join(ch for ch in screened.req_id.title() if ch.isalnum())
        claims_list.append(
            VerificationClaim(
                verification_name=f"Verify{clean_id}",
                method=ver_val,
                dal=dal_val,
            )
        )

    spans = _compute_source_spans(screened.raw_text, claims_list)

    bundle = IntentBundle(
        req_id=screened.req_id,
        parent_req_id=screened.parent_req_id,
        raw_text=screened.raw_text,
        dal=dal_val,
        verification_method=ver_val,
        owner=screened.owner,
        source_text_hash=compute_requirement_hash(screened.raw_text),
        claims=tuple(claims_list),
        rag_citations=retrieval.rag_citations,
        confidence=float(parsed.confidence),
        source_spans=spans,
        ambiguity_flags=tuple(extra_flags),
        satisfied_by=parsed.satisfied_by,
    )

    if update_active_store:
        ret.add_active_bundle(bundle)

    return bundle


def extract_batch(
    passed_reqs: Sequence[QualityScreeningResult],
    *,
    retriever: ThreeStoreRetriever | None = None,
    adapter: DualProviderLLMAdapter | None = None,
) -> list[IntentBundle]:
    """Extract a batch sequentially so Store 2 dynamically accumulates cross-requirement context."""
    ret = retriever or ThreeStoreRetriever()
    llm = adapter or DualProviderLLMAdapter()
    return [
        extract_intent_bundle(req, retriever=ret, adapter=llm, update_active_store=True)
        for req in passed_reqs
    ]
