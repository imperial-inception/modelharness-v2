"""ModelHarness v2 — Gate 1 Human Review, Override Audit & SHA-256 Sealing Engine.

Enforces governance controls between non-deterministic Layer 1 AI extraction
and 100% deterministic Layers 2-5 compilation:
- Human reviewers can approve, edit/override claims, or quarantine any IntentBundle.
- Any human edit/override of extracted claims REQUIRES a non-empty rationale.
- Sealing computes canonical SHA-256 over approved bundles and locks the SignedBaseline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Sequence

from core.schemas import BaselineSignatureError, ClaimUnion, IntentBundle, SignedBaseline


@dataclass
class Gate1Session:
    """Mutable review workspace that seals into an immutable SHA-256 SignedBaseline."""

    package_name: str
    soi_name: str
    bundles: dict[str, IntentBundle] = field(default_factory=dict)
    quarantined_ids: set[str] = field(default_factory=set)
    override_rationales: dict[str, str] = field(default_factory=dict)
    human_overridden: bool = False

    @classmethod
    def from_extraction(
        cls,
        *,
        package_name: str,
        soi_name: str,
        extracted_bundles: Sequence[IntentBundle],
        layer0_quarantined_ids: Sequence[str] = (),
    ) -> Gate1Session:
        return cls(
            package_name=package_name,
            soi_name=soi_name,
            bundles={b.req_id: b for b in extracted_bundles},
            quarantined_ids=set(layer0_quarantined_ids),
        )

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
        )
