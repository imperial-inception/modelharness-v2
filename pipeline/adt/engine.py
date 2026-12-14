"""ModelHarness v2 — Layer 2 Deterministic GoRules `zen-engine` ADT Evaluator.

Zero LLMs. Evaluates compiled JDM tables deterministically.
Any unmatched pattern returning `{}` is NEVER guessed: it produces an explicit
`UnmappedPatternError` / `UnmappedPatternRecord` routed to the Quarantine Queue.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml
import zen

from core.parser_adapter import DEFAULT_LIBRARIES_DIR

from core.schemas import (
    BehaviorStateClaim,
    ClaimUnion,
    ConstraintClaim,
    ConstructDirective,
    EntityClaim,
    InterfaceFlowClaim,
    QualitativeSpecClaim,
    SlotBundleClaim,
    UnmappedPatternRecord,
    VerificationClaim,
)
from pipeline.adt.compile_jdm import COMPILED_DIR, RULES_DIR, compile_all_rules, compile_yaml_rule_dict

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack


class UnmappedPatternError(ValueError):
    """Raised when zen-engine ADT evaluation returns {} (no matching rule)."""

    def __init__(self, record: UnmappedPatternRecord) -> None:
        self.record = record
        super().__init__(
            f"UNMAPPED_PATTERN in ADT table '{record.table_name}' for {record.req_id} "
            f"({record.claim_type}): {record.input_payload}"
        )


class ADTEngine:
    """Deterministic GoRules zen-engine wrapper over compiled YAML Architecture Decision Tables."""

    TABLE_FILES: dict[str, str] = {
        "entity": "01_entities",
        "interface_flow": "02_interfaces",
        "behavior_state": "03_behaviors",
        "constraint": "04_constraints",
        "verification": "04_constraints",
        "requirement": "04_constraints",
        "satisfy": "04_constraints",
        "slot_bundle": "05_relationships",
    }

    def __init__(
        self,
        *,
        rules_dir: Path = RULES_DIR,
        compiled_dir: Path | None = COMPILED_DIR,
        auto_compile: bool = False,
        in_memory_only: bool = False,
        glossary_path: Path = DEFAULT_LIBRARIES_DIR / "domain_glossary.yaml",
    ) -> None:
        self.rules_dir = rules_dir
        self.compiled_dir = compiled_dir
        self._glossary_defaults: dict[str, tuple[str, str]] = {}
        if glossary_path.exists():
            data = yaml.safe_load(glossary_path.read_text(encoding="utf-8")) or {}
            for item in data.get("entities", []):
                cid = str(item["canonical_id"]).strip()
                role = str(item.get("role", "internal")).strip()
                lib_short = str(item.get("library_type", "LRU")).split("::")[-1].strip()
                self._glossary_defaults[cid.lower()] = (role, lib_short)
                for alias in item.get("aliases", []):
                    self._glossary_defaults[str(alias).strip().lower()] = (role, lib_short)

        self._engine = zen.ZenEngine()
        self._decisions: dict[str, Any] = {}

        if in_memory_only or self.compiled_dir is None:
            for yaml_path in sorted(self.rules_dir.glob("*.yaml")):
                spec = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
                jdm = compile_yaml_rule_dict(spec)
                self._decisions[yaml_path.stem] = self._engine.create_decision(
                    json.dumps(jdm, sort_keys=True)
                )
        else:
            existing_jdms = sorted(self.compiled_dir.glob("*.jdm.json")) if self.compiled_dir.exists() else []
            if auto_compile or not existing_jdms:
                compile_all_rules(rules_dir=self.rules_dir, compiled_dir=self.compiled_dir)
            for jdm_path in sorted(self.compiled_dir.glob("*.jdm.json")):
                key = jdm_path.name.removesuffix(".jdm.json")
                self._decisions[key] = self._engine.create_decision(
                    jdm_path.read_text(encoding="utf-8")
                )

    @classmethod
    def from_pack(cls, pack: GovernancePack) -> ADTEngine:
        """Compile a GovernancePack's YAML decision tables in-memory (`~15 µs`, zero stale cache drift)."""
        return cls(
            rules_dir=pack.rules_dir,
            compiled_dir=None,
            in_memory_only=True,
            glossary_path=pack.glossary_path,
        )

    @staticmethod
    def _dict_to_directive(result: dict[str, Any], fallback_claim_type: str) -> ConstructDirective:
        raw_tags = str(result.get("validation_tags", "")).strip()
        tags = tuple(t.strip() for t in raw_tags.split(",") if t.strip())
        return ConstructDirective(
            rule_id=str(result["rule_id"]),
            claim_type=fallback_claim_type,
            sysml_construct=str(result["sysml_construct"]),
            target_package=result["target_package"],
            conjugation_policy=str(result.get("conjugation_policy", "none")),
            redundancy_policy=str(result.get("redundancy_policy", "none")),
            validation_tags=tags,
        )

    def evaluate_raw_many(
        self,
        table_stem: str,
        payload: dict[str, Any],
        *,
        req_id: str = "",
        claim_type: str = "",
        require_match: bool = False,
    ) -> tuple[ConstructDirective, ...]:
        """Evaluate a `collect` or `first` JDM table returning all matching ConstructDirectives in rule order."""
        if table_stem not in self._decisions:
            if require_match:
                raise KeyError(f"ADT compiled decision table '{table_stem}' not found.")
            return ()

        response = self._decisions[table_stem].evaluate(payload)
        raw_res = response.get("result")
        rows: list[dict[str, Any]] = []
        if isinstance(raw_res, list):
            rows = [r for r in raw_res if isinstance(r, dict) and r.get("rule_id")]
        elif isinstance(raw_res, dict) and raw_res.get("rule_id"):
            rows = [raw_res]

        if not rows and require_match:
            rec = UnmappedPatternRecord(
                req_id=req_id,
                claim_type=claim_type or table_stem,
                table_name=table_stem,
                input_payload=dict(payload),
                reason="UNMAPPED_PATTERN",
            )
            raise UnmappedPatternError(rec)

        return tuple(self._dict_to_directive(r, claim_type or table_stem) for r in rows)

    def evaluate_slot_bundle(
        self,
        claim: SlotBundleClaim,
        *,
        req_id: str,
        has_parent: bool,
    ) -> tuple[ConstructDirective, ...]:
        """Evaluate multi-edge relationship directives (`hitPolicy: collect`) over populated anatomy slots."""
        payload = {
            "category": claim.category,
            "populated_slots": [s.slot_id for s in claim.slots if s.value.strip()],
            "has_parent": has_parent,
        }
        return self.evaluate_raw_many(
            "05_relationships",
            payload,
            req_id=req_id,
            claim_type="slot_bundle",
            require_match=False,
        )

    def evaluate_raw(
        self,
        table_stem: str,
        payload: dict[str, Any],
        *,
        req_id: str = "",
        claim_type: str = "",
    ) -> ConstructDirective:
        """Evaluate a compiled JDM table and return a strict ConstructDirective or raise UnmappedPatternError."""
        if table_stem not in self._decisions:
            raise KeyError(f"ADT compiled decision table '{table_stem}' not found.")

        response = self._decisions[table_stem].evaluate(payload)
        result = response.get("result") or {}
        if not isinstance(result, dict) or not result.get("rule_id"):
            rec = UnmappedPatternRecord(
                req_id=req_id,
                claim_type=claim_type or table_stem,
                table_name=table_stem,
                input_payload=dict(payload),
                reason="UNMAPPED_PATTERN",
            )
            raise UnmappedPatternError(rec)

        raw_tags = str(result.get("validation_tags", "")).strip()
        tags = tuple(t.strip() for t in raw_tags.split(",") if t.strip())
        return ConstructDirective(
            rule_id=str(result["rule_id"]),
            claim_type=claim_type or table_stem,
            sysml_construct=str(result["sysml_construct"]),
            target_package=result["target_package"],
            conjugation_policy=str(result["conjugation_policy"]),
            redundancy_policy=str(result.get("redundancy_policy", "none")),
            validation_tags=tags,
        )

    def evaluate_claim(
        self,
        claim: ClaimUnion,
        *,
        req_id: str,
        req_dal: str,
    ) -> ConstructDirective:
        """Deterministically map a typed IntentBundle claim to a ConstructDirective via zen-engine."""
        if isinstance(claim, EntityClaim):
            g_role, g_lib = self._glossary_defaults.get(claim.name.strip().lower(), ("internal", "LRU"))
            norm_role = claim.role if claim.role is not None else g_role
            raw_lib = claim.library_type if claim.library_type is not None else g_lib
            norm_lib = raw_lib.split("::")[-1].strip()
            if norm_role == "external" and claim.library_type is None:
                norm_lib = "ExternalActor"
            elif norm_role == "soi" and claim.library_type is None:
                norm_lib = "SystemOfInterest"
            payload = {
                "role": norm_role,
                "library_type": norm_lib,
                "has_parent": claim.parent_entity is not None,
            }
            return self.evaluate_raw("01_entities", payload, req_id=req_id, claim_type="entity")

        if isinstance(claim, InterfaceFlowClaim):
            has_dual = bool(
                claim.channel_a_switch
                and claim.channel_b_switch
                and claim.channel_a_switch != claim.channel_b_switch
            )
            is_unilateral = not claim.source_entity.strip() or not claim.target_entity.strip()
            payload = {
                "verb": claim.verb.lower().strip(),
                "dal": claim.dal,
                "is_boundary_crossing": claim.is_boundary_crossing or is_unilateral,
                "has_dual_switches": has_dual,
            }
            return self.evaluate_raw("02_interfaces", payload, req_id=req_id, claim_type="interface_flow")

        if isinstance(claim, BehaviorStateClaim):
            payload = {
                "behavior_kind": claim.behavior_kind,
                "has_trigger": bool(claim.trigger_condition),
                "has_states": len(claim.states) > 0,
                "has_allocation_target": bool(claim.allocated_to.strip()),
            }
            return self.evaluate_raw("03_behaviors", payload, req_id=req_id, claim_type="behavior_state")

        if isinstance(claim, ConstraintClaim):
            payload = {
                "claim_kind": "constraint",
                "metric_or_method": claim.metric,
                "dal": req_dal,
            }
            return self.evaluate_raw("04_constraints", payload, req_id=req_id, claim_type="constraint")

        if isinstance(claim, VerificationClaim):
            payload = {
                "claim_kind": "verification",
                "metric_or_method": claim.method,
                "dal": claim.dal,
            }
            return self.evaluate_raw("04_constraints", payload, req_id=req_id, claim_type="verification")

        if isinstance(claim, SlotBundleClaim):
            many = self.evaluate_slot_bundle(claim, req_id=req_id, has_parent=False)
            if many:
                return many[0]
            return ConstructDirective(
                rule_id="ADT-SLOT-000",
                claim_type="slot_bundle",
                sysml_construct="slot_bundle_metadata",
                target_package="Requirements",
                conjugation_policy="none",
                redundancy_policy="none",
                validation_tags=("MH-13",),
            )

        if isinstance(claim, QualitativeSpecClaim):
            return ConstructDirective(
                rule_id="ADT-QUAL-001",
                claim_type="qualitative_spec",
                sysml_construct="qualitative_spec_doc_and_refine",
                target_package="Requirements",
                conjugation_policy="none",
                redundancy_policy="none",
                validation_tags=("MH-05", "MH-13"),
            )

        rec = UnmappedPatternRecord(
            req_id=req_id,
            claim_type=type(claim).__name__,
            table_name="unknown",
            input_payload={"type": type(claim).__name__},
            reason="UNMAPPED_PATTERN",
        )
        raise UnmappedPatternError(rec)

    def evaluate_requirement_meta(self, *, req_id: str, has_parent: bool, dal: str) -> ConstructDirective:
        return self.evaluate_raw(
            "04_constraints",
            {
                "claim_kind": "requirement",
                "metric_or_method": "derived" if has_parent else "top_level",
                "dal": dal,
            },
            req_id=req_id,
            claim_type="requirement",
        )

    def evaluate_satisfy(self, *, req_id: str, dal: str) -> ConstructDirective:
        return self.evaluate_raw(
            "04_constraints",
            {"claim_kind": "satisfy", "metric_or_method": "direct", "dal": dal},
            req_id=req_id,
            claim_type="satisfy",
        )
