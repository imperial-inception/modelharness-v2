"""ModelHarness v2.1 — Gate 1 Tabular MBSE Allocation Review, Override Audit & SHA-256 Sealing (`MH-SYS-07`).

Enforces Configuration Management (CM / CCB) governance controls between non-deterministic
Layer 1 AI extraction and 100% deterministic Layers 2-5 compilation:
- Provides bidirectional `bundle_to_se_tables` and `apply_se_tables_edit` so Systems Engineers
  review and edit tabular MBSE allocations (Anatomy Slots, System/Function/Mode Allocations,
  Interfaces & Conjugation, Quantitative Budgets) without touching raw curly-brace JSON.
- Any human edit/override of extracted claims REQUIRES a non-empty engineering rationale.
- Sealing computes canonical SHA-256 over approved bundles and records `pack_id` & `pack_sha256`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Sequence

from core.schemas import (
    BaselineSignatureError,
    BehaviorStateClaim,
    BoundaryRole,
    ClaimUnion,
    ConstraintClaim,
    ConstraintOperator,
    EntityClaim,
    EntityMetricAssignment,
    IntentBundle,
    InterfaceFlowClaim,
    QualitativeSpecClaim,
    SignedBaseline,
    SlotAssignment,
    SlotBundleClaim,
    VerificationClaim,
)


@dataclass
class AllocationTablesView:
    """Four spreadsheet-style MBSE Allocation Tables presented to Systems Engineers at Gate 1."""

    anatomy_rows: list[dict[str, Any]] = field(default_factory=list)
    architecture_rows: list[dict[str, Any]] = field(default_factory=list)
    interface_rows: list[dict[str, Any]] = field(default_factory=list)
    budget_rows: list[dict[str, Any]] = field(default_factory=list)


def _float_or_none(val: Any) -> float | None:
    if val is None or val == "" or str(val).strip() in ("", "None", "—", "-"):
        return None
    return float(val)


@dataclass
class Gate1Session:
    """Mutable review workspace that seals into an immutable SHA-256 SignedBaseline."""

    package_name: str
    soi_name: str
    bundles: dict[str, IntentBundle] = field(default_factory=dict)
    quarantined_ids: set[str] = field(default_factory=set)
    override_rationales: dict[str, str] = field(default_factory=dict)
    human_overridden: bool = False
    pack_id: str = "ears_incose_default"
    pack_sha256: str = ""

    @classmethod
    def from_extraction(
        cls,
        *,
        package_name: str,
        soi_name: str,
        extracted_bundles: Sequence[IntentBundle],
        layer0_quarantined_ids: Sequence[str] = (),
        pack_id: str = "ears_incose_default",
        pack_sha256: str = "",
    ) -> Gate1Session:
        return cls(
            package_name=package_name,
            soi_name=soi_name,
            bundles={b.req_id: b for b in extracted_bundles},
            quarantined_ids=set(layer0_quarantined_ids),
            pack_id=pack_id,
            pack_sha256=pack_sha256,
        )

    def bundle_to_se_tables(self, req_id: str) -> AllocationTablesView:
        """Project an `IntentBundle` into 4 Systems-Engineer-friendly editable MBSE tables (`MH-SYS-07`)."""
        if req_id not in self.bundles:
            raise KeyError(f"Requirement '{req_id}' is not in Gate 1 review session.")
        bundle = self.bundles[req_id]

        anatomy_rows: list[dict[str, Any]] = []
        architecture_rows: list[dict[str, Any]] = []
        interface_rows: list[dict[str, Any]] = []
        budget_rows: list[dict[str, Any]] = []

        for claim in bundle.claims:
            if isinstance(claim, SlotBundleClaim):
                for sa in claim.slots:
                    anatomy_rows.append(
                        {
                            "Category": claim.category,
                            "Spec Tier": claim.spec_level,
                            "Anatomy Slot": sa.slot_id,
                            "Extracted Value": sa.value,
                        }
                    )
            elif isinstance(claim, EntityClaim):
                architecture_rows.append(
                    {
                        "Element Kind": "Physical Subsystem / Actor",
                        "Name": claim.name,
                        "Boundary Role": claim.role or "internal",
                        "Base Type": claim.library_type or "LRU",
                        "Hosted In / Allocated To": claim.parent_entity or "",
                        "Modes / Trigger": "",
                        "Latency (ms)": claim.processing_latency_ms if claim.processing_latency_ms is not None else "",
                        "Mass (kg)": claim.mass_kg if claim.mass_kg is not None else "",
                        "Power (W)": claim.power_draw_w if claim.power_draw_w is not None else "",
                    }
                )
            elif isinstance(claim, BehaviorStateClaim):
                mode_info = ",".join(claim.states) if claim.states else (claim.trigger_condition or "")
                architecture_rows.append(
                    {
                        "Element Kind": "Operational Mode / State" if claim.behavior_kind == "state" else "Logical Function / Action",
                        "Name": claim.name,
                        "Boundary Role": "internal",
                        "Base Type": claim.behavior_kind,
                        "Hosted In / Allocated To": claim.allocated_to,
                        "Modes / Trigger": mode_info,
                        "Latency (ms)": "",
                        "Mass (kg)": "",
                        "Power (W)": "",
                    }
                )
            elif isinstance(claim, InterfaceFlowClaim):
                interface_rows.append(
                    {
                        "Flow ID": claim.flow_id,
                        "Source (Base Port)": claim.source_entity,
                        "Target (~Conjugated Port)": claim.target_entity,
                        "Signal / Payload": claim.payload,
                        "Port Type": claim.port_type_name or "",
                        "Action Verb": claim.verb,
                        "Assurance": claim.dal,
                        "Switch A": claim.channel_a_switch or "",
                        "Switch B": claim.channel_b_switch or "",
                        "Boundary Crossing": bool(claim.is_boundary_crossing),
                    }
                )
            elif isinstance(claim, ConstraintClaim):
                budget_rows.append(
                    {
                        "Budget Name": claim.name,
                        "Metric": claim.metric,
                        "Operator": claim.operator,
                        "Limit": float(claim.limit_value),
                        "Unit": claim.limit_unit,
                        "Contributing Elements": ", ".join(claim.path_entities),
                        "Linked Flow": claim.target_flow_id or "",
                    }
                )

        return AllocationTablesView(
            anatomy_rows=anatomy_rows,
            architecture_rows=architecture_rows,
            interface_rows=interface_rows,
            budget_rows=budget_rows,
        )

    def apply_se_tables_edit(
        self,
        req_id: str,
        tables: AllocationTablesView,
        *,
        rationale: str,
        satisfied_by: str | None = None,
    ) -> IntentBundle:
        """Reconstruct a frozen `IntentBundle` from edited MBSE tables, enforcing CM rationale on edits."""
        if req_id not in self.bundles:
            raise KeyError(f"Requirement '{req_id}' is not in Gate 1 review session.")
        old = self.bundles[req_id]

        existing_slot_claims = [c for c in old.claims if isinstance(c, SlotBundleClaim)]
        existing_qual_claims = [c for c in old.claims if isinstance(c, QualitativeSpecClaim)]
        existing_ver_claims = [c for c in old.claims if isinstance(c, VerificationClaim)]
        existing_entities_by_name = {
            c.name: c for c in old.claims if isinstance(c, EntityClaim)
        }
        existing_flows_by_id = {
            c.flow_id: c for c in old.claims if isinstance(c, InterfaceFlowClaim)
        }

        rebuilt_claims: list[ClaimUnion] = []

        # 1. Anatomy Slots (preserve entity_metrics/doc_section/rationale_note if SlotBundleClaim existed)
        if tables.anatomy_rows or existing_slot_claims:
            prev_sb = existing_slot_claims[0] if existing_slot_claims else None
            cat = (
                str(tables.anatomy_rows[0].get("Category") or "").strip()
                if tables.anatomy_rows
                else (prev_sb.category if prev_sb else "functional")
            )
            tier = (
                str(tables.anatomy_rows[0].get("Spec Tier") or "").strip()
                if tables.anatomy_rows
                else (prev_sb.spec_level if prev_sb else "")
            )
            slots: list[SlotAssignment] = []
            for row in tables.anatomy_rows:
                sid = str(row.get("Anatomy Slot") or "").strip()
                sval = str(row.get("Extracted Value") or "").strip()
                if sid and sval:
                    slots.append(SlotAssignment(slot_id=sid, value=sval))
            rebuilt_claims.append(
                SlotBundleClaim(
                    category=cat or "functional",
                    spec_level=tier,
                    doc_section=prev_sb.doc_section if prev_sb else "",
                    rationale_note=prev_sb.rationale_note if prev_sb else "",
                    slots=tuple(slots),
                    entity_metrics=prev_sb.entity_metrics if prev_sb else (),
                )
            )

        rebuilt_claims.extend(existing_qual_claims)

        # 2. Physical Entities & Logical Functions / States
        rebuilt_entities: list[EntityClaim] = []
        rebuilt_behaviors: list[BehaviorStateClaim] = []
        for row in tables.architecture_rows:
            kind = str(row.get("Element Kind") or "").strip().lower()
            name = str(row.get("Name") or "").strip()
            if not name:
                continue
            hosted_or_alloc = str(row.get("Hosted In / Allocated To") or "").strip()
            modes_or_trig = str(row.get("Modes / Trigger") or "").strip()

            if "mode" in kind or "state" in kind or str(row.get("Base Type") or "").strip() == "state":
                states_tuple = tuple(s.strip() for s in modes_or_trig.split(",") if s.strip())
                rebuilt_behaviors.append(
                    BehaviorStateClaim(
                        behavior_kind="state",
                        name=name,
                        allocated_to=hosted_or_alloc or self.soi_name,
                        states=states_tuple,
                    )
                )
            elif "function" in kind or "action" in kind or str(row.get("Base Type") or "").strip() == "action":
                rebuilt_behaviors.append(
                    BehaviorStateClaim(
                        behavior_kind="action",
                        name=name,
                        allocated_to=hosted_or_alloc or self.soi_name,
                        trigger_condition=modes_or_trig or None,
                    )
                )
            else:
                prev_ent = existing_entities_by_name.get(name)
                raw_role = str(row.get("Boundary Role") or (prev_ent.role if prev_ent else "internal")).strip().lower()
                role: BoundaryRole = (
                    "external" if raw_role == "external" else ("soi" if raw_role == "soi" else "internal")
                )
                base_type = str(row.get("Base Type") or (prev_ent.library_type if prev_ent else "LRU")).strip() or None
                rebuilt_entities.append(
                    EntityClaim(
                        name=name,
                        role=role,
                        library_type=base_type,
                        parent_entity=hosted_or_alloc or None,
                        processing_latency_ms=_float_or_none(row.get("Latency (ms)")),
                        mass_kg=_float_or_none(row.get("Mass (kg)")),
                        power_draw_w=_float_or_none(row.get("Power (W)")),
                        switch_id=prev_ent.switch_id if prev_ent else None,
                        channel=prev_ent.channel if prev_ent else "None",
                    )
                )

        # 3. Interfaces & Port Conjugation
        rebuilt_flows: list[InterfaceFlowClaim] = []
        for row in tables.interface_rows:
            fid = str(row.get("Flow ID") or "").strip()
            payload = str(row.get("Signal / Payload") or "").strip()
            if not fid or not payload:
                continue
            prev_fl = existing_flows_by_id.get(fid)
            rebuilt_flows.append(
                InterfaceFlowClaim(
                    flow_id=fid,
                    source_entity=str(row.get("Source (Base Port)") or "").strip(),
                    target_entity=str(row.get("Target (~Conjugated Port)") or "").strip(),
                    payload=payload,
                    verb=str(row.get("Action Verb") or "transmit").strip() or "transmit",
                    dal=str(row.get("Assurance") or old.dal).strip() or old.dal,
                    port_type_name=str(row.get("Port Type") or "").strip() or None,
                    channel_a_switch=str(row.get("Switch A") or "").strip() or None,
                    channel_b_switch=str(row.get("Switch B") or "").strip() or None,
                    is_boundary_crossing=bool(row.get("Boundary Crossing", False)),
                    trigger_state=prev_fl.trigger_state if prev_fl else None,
                )
            )

        # 4. Quantitative Budgets
        rebuilt_constraints: list[ConstraintClaim] = []
        for row in tables.budget_rows:
            bname = str(row.get("Budget Name") or "").strip()
            if not bname:
                continue
            op_raw = str(row.get("Operator") or "<=").strip()
            op: ConstraintOperator = op_raw if op_raw in ("<=", "<", ">=", ">", "==") else "<="  # type: ignore[assignment]
            contrib = tuple(
                p.strip()
                for p in str(row.get("Contributing Elements") or "").split(",")
                if p.strip()
            )
            rebuilt_constraints.append(
                ConstraintClaim(
                    name=bname,
                    metric=str(row.get("Metric") or "latency").strip() or "latency",
                    operator=op,
                    limit_value=float(row.get("Limit") or 0.0),
                    limit_unit=str(row.get("Unit") or "ms").strip() or "ms",
                    path_entities=contrib,
                    target_flow_id=str(row.get("Linked Flow") or "").strip() or None,
                )
            )

        rebuilt_claims.extend(rebuilt_entities)
        rebuilt_claims.extend(rebuilt_flows)
        rebuilt_claims.extend(rebuilt_behaviors)
        rebuilt_claims.extend(rebuilt_constraints)
        rebuilt_claims.extend(existing_ver_claims)

        new_sat = satisfied_by if satisfied_by is not None else old.satisfied_by
        candidate = old.model_copy(update={"claims": tuple(rebuilt_claims), "satisfied_by": new_sat})

        if candidate != old:
            if not rationale.strip():
                raise BaselineSignatureError(
                    f"Gate 1 tabular allocation edit on '{req_id}' rejected: non-empty engineering rationale is mandatory."
                )
            self.bundles[req_id] = candidate
            self.override_rationales[req_id] = rationale.strip()
            self.human_overridden = True
        return self.bundles[req_id]

    # Alias convenience names matching architecture spec
    bundle_to_tables = bundle_to_se_tables
    apply_tables_edit = apply_se_tables_edit

    def override_bundle_claims(
        self,
        req_id: str,
        new_claims: Sequence[ClaimUnion],
        *,
        rationale: str,
        satisfied_by: str | None = None,
    ) -> IntentBundle:
        """Replace extracted claims for `req_id` with human-corrected claims (mandatory rationale)."""
        if req_id not in self.bundles:
            raise KeyError(f"Requirement '{req_id}' is not in Gate 1 review session.")
        if not rationale.strip():
            raise BaselineSignatureError(
                f"Gate 1 override on '{req_id}' rejected: non-empty human rationale is mandatory."
            )
        old = self.bundles[req_id]
        updated = old.model_copy(
            update={
                "claims": tuple(new_claims),
                "satisfied_by": satisfied_by if satisfied_by is not None else old.satisfied_by,
            }
        )
        self.bundles[req_id] = updated
        self.override_rationales[req_id] = rationale.strip()
        self.human_overridden = True
        return updated

    def override_bundle_json(self, req_id: str, updated_json: str, *, rationale: str) -> IntentBundle:
        """Replace an entire IntentBundle from edited JSON text (mandatory rationale)."""
        if req_id not in self.bundles:
            raise KeyError(f"Requirement '{req_id}' is not in Gate 1 review session.")
        if not rationale.strip():
            raise BaselineSignatureError(
                f"Gate 1 JSON override on '{req_id}' rejected: non-empty human rationale is mandatory."
            )
        parsed = IntentBundle.model_validate_json(updated_json)
        if parsed.req_id != req_id:
            raise BaselineSignatureError(
                f"Cannot change req_id during override ('{req_id}' -> '{parsed.req_id}')."
            )
        self.bundles[req_id] = parsed
        self.override_rationales[req_id] = rationale.strip()
        self.human_overridden = True
        return parsed

    def quarantine_bundle(self, req_id: str) -> None:
        """Move a draft bundle out of the approved set into Quarantine."""
        self.bundles.pop(req_id, None)
        self.override_rationales.pop(req_id, None)
        self.quarantined_ids.add(req_id)

    def seal(
        self,
        *,
        reviewer_id: str,
        rationale: str = "",
        timestamp: str | None = None,
        req_version: str = "1.0",
        pack_id: str | None = None,
        pack_sha256: str | None = None,
    ) -> SignedBaseline:
        """Cryptographically lock approved bundles into an immutable SignedBaseline."""
        ts = timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        combined_rationale = rationale.strip()
        if self.override_rationales:
            override_notes = "; ".join(
                f"{rid}: {note}" for rid, note in sorted(self.override_rationales.items())
            )
            combined_rationale = f"{combined_rationale} | Overrides: {override_notes}".strip(" |")

        return SignedBaseline.seal(
            package_name=self.package_name,
            soi_name=self.soi_name,
            bundles=list(self.bundles.values()),
            quarantined_ids=sorted(self.quarantined_ids),
            reviewer_id=reviewer_id,
            timestamp=ts,
            rationale=combined_rationale or "Approved as extracted via Gate 1.",
            human_overridden=self.human_overridden,
            req_version=req_version,
            pack_id=pack_id if pack_id is not None else self.pack_id,
            pack_sha256=pack_sha256 if pack_sha256 is not None else self.pack_sha256,
        )


# Standard ISO/IEC/IEEE 15288 & INCOSE Technical Review alias (`Gate1Session` retained for backward test compatibility)
SFRBaselineReviewSession = Gate1Session
