"""Smoke Test C: Pydantic v2 + SHA-256 Deterministic Gate Pattern."""

from __future__ import annotations

import hashlib
from typing import Literal

import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class IntentAtom(BaseModel):
    """Minimal deterministic IntentAtom schema for ModelHarness v2 gate verification."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    atom_id: str = Field(..., pattern=r"^ATOM-[0-9]{4}$")
    source_part: str = Field(..., min_length=1)
    verb: Literal["transmit", "contain", "monitor"]
    target_part: str = Field(..., min_length=1)
    payload_type: str = Field(..., min_length=1)
    dal_level: Literal["A", "B", "C", "D", "E"]


def compute_gate_sha256(atom: IntentAtom) -> str:
    canonical_json = atom.model_dump_json()
    return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()


def test_deterministic_serialization_and_sha256() -> None:
    atom_1 = IntentAtom(
        atom_id="ATOM-0001",
        source_part="FMC",
        verb="transmit",
        target_part="CAS",
        payload_type="FailureAlert",
        dal_level="B",
    )
    atom_2 = IntentAtom(
        atom_id="ATOM-0001",
        source_part="FMC",
        verb="transmit",
        target_part="CAS",
        payload_type="FailureAlert",
        dal_level="B",
    )

    json_1 = atom_1.model_dump_json()
    json_2 = atom_2.model_dump_json()
    assert json_1 == json_2

    digest_1 = compute_gate_sha256(atom_1)
    digest_2 = compute_gate_sha256(atom_2)
    assert digest_1 == digest_2
    assert len(digest_1) == 64


def test_tampered_and_invalid_fields_rejected() -> None:
    atom = IntentAtom(
        atom_id="ATOM-0001",
        source_part="FMC",
        verb="transmit",
        target_part="CAS",
        payload_type="FailureAlert",
        dal_level="B",
    )
    baseline_digest = compute_gate_sha256(atom)

    # 1. Direct mutation blocked by frozen=True
    with pytest.raises(ValidationError):
        atom.dal_level = "C"  # type: ignore[misc]

    # 2. Invalid enum/verb rejected
    with pytest.raises(ValidationError):
        IntentAtom(
            atom_id="ATOM-0001",
            source_part="FMC",
            verb="tampered_verb",  # type: ignore[arg-type]
            target_part="CAS",
            payload_type="FailureAlert",
            dal_level="B",
        )

    # 3. Extra unexpected field rejected by extra="forbid"
    with pytest.raises(ValidationError):
        IntentAtom.model_validate(
            {
                **atom.model_dump(),
                "injected_field": "malicious",
            }
        )

    # 4. Valid field modification produces distinct SHA-256 gate digest (tamper detection)
    modified_atom = IntentAtom(
        atom_id="ATOM-0001",
        source_part="FMC",
        verb="transmit",
        target_part="CAS",
        payload_type="FailureAlert",
        dal_level="C",
    )
    assert compute_gate_sha256(modified_atom) != baseline_digest


if __name__ == "__main__":
    test_deterministic_serialization_and_sha256()
    test_tampered_and_invalid_fields_rejected()
    sample = IntentAtom(
        atom_id="ATOM-0001",
        source_part="FMC",
        verb="transmit",
        target_part="CAS",
        payload_type="FailureAlert",
        dal_level="B",
    )
    print("Canonical JSON:", sample.model_dump_json())
    print("SHA-256 Digest:", compute_gate_sha256(sample))
    print("Smoke Test C: PASS")
