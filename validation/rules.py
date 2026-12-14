"""ModelHarness v2.1 — Layer 4 Deterministic 3-Stage Formal Verification Engine (`MH-01` .. `MH-14`).

Supports two validation profiles + optional declarative Governance Pack (`MH-SYS-08`):
- `general`: Safe read-only Audit Mode on ANY CATIA Magic / Cameo `.sysml` export (`MH-01`..`MH-11`, plus `MH-13`..`MH-14` when pack constructs are active).
- `strict`: Governed Build & Audit baselines (`MH-01`..`MH-12` / `MH-14`, `@Provenance`, Suspect Links, and reverse traceability hygiene `SE-4`).

Preserves 100% legacy 12-rule `ValidationReport` structure when `pack is None` and no pack constructs are present.
"""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from core.parser_adapter import (
    BoundConstraintInfo,
    LoadedModel,
    PortInfo,
    compute_requirement_hash,
    load_sysml_model,
)

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack

ValidationProfile = Literal["general", "strict"]
Severity = Literal["ERROR", "WARNING", "INFO"]

VALID_IADT_METHODS = frozenset({"Inspection", "Analysis", "Demonstration", "Test"})
CRITICAL_DALS = frozenset({"DAL-A", "DAL-B"})
EXEMPT_DALS = frozenset({"DAL-C", "DAL-D", "DAL-E", "QM"})
REQUIRED_PROVENANCE_FIELDS: tuple[str, ...] = (
    "req_id",
    "req_version",
    "source_text_hash",
    "rule_id",
    "approver_id",
    "approval_timestamp",
    "rationale",
)

ALL_RULE_IDS: tuple[str, ...] = tuple(f"MH-{i:02d}" for i in range(1, 13))
EXTENDED_RULE_IDS: tuple[str, ...] = tuple(f"MH-{i:02d}" for i in range(1, 15))

RULE_DESCRIPTIONS: dict[str, str] = {
    "MH-01": "OMG SysML v2 Syntax (Stage 1 Parse)",
    "MH-02": "Deep Reference Integrity (Stage 2 UnresolvedReference Walker)",
    "MH-03": "Port Conjugation & Directionality",
    "MH-04": "Flow Endpoint & Payload Compatibility",
    "MH-05": "Requirement Satisfaction Coverage (satisfy)",
    "MH-06": "V-Model Verification Closure (verify / IADT)",
    "MH-07": "Bound Constraint Discipline",
    "MH-08": "System Boundary Discipline (SoI vs External)",
    "MH-09": "DAL-Gated Redundancy (No Single-Switch SPOF for DAL-A/B)",
    "MH-10": "Quantitative Budget Rollup (Unit-Aware Math)",
    "MH-11": "Derivation & Scale Hygiene (Cameo 500-Element Budget)",
    "MH-12": "Provenance Completeness & Suspect Link Detection (Strict)",
    "MH-13": "Pack Slot Anatomy & Multi-Edge Relationship Closure",
    "MH-14": "Specification Hierarchy Ordering & Vertical Budget Conservation",
}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: Severity
    element: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RuleSummary:
    rule_id: str
    name: str
    status: Literal["PASS", "FAIL", "WARN", "SKIPPED"]
    error_count: int = 0
    warning_count: int = 0
    notes: str = ""


@dataclass
class ValidationReport:
    model_path: str
    profile: ValidationProfile
    passed: bool
    target_packages: list[str]
    semantic_element_count: int
    named_element_count: int
    total_ast_elements: int
    findings: list[Finding] = field(default_factory=list)
    rule_summaries: list[RuleSummary] = field(default_factory=list)
    math_checks: list[dict[str, Any]] = field(default_factory=list)
    cameo_bundle_element_estimate: int = 0
    forward_coverage_pct: float = 100.0
    backward_traceability_pct: float = 100.0
    untraced_elements: list[str] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "ERROR"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "WARNING"]

    @property
    def failed_rule_ids(self) -> set[str]:
        return {f.rule_id for f in self.findings if f.severity == "ERROR"}

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_path": self.model_path,
            "profile": self.profile,
            "passed": self.passed,
            "target_packages": self.target_packages,
            "element_counts": {
                "semantic": self.semantic_element_count,
                "named": self.named_element_count,
                "total_ast": self.total_ast_elements,
                "cameo_bundle_estimate": self.cameo_bundle_element_estimate or self.semantic_element_count,
            },
            "traceability_metrics": {
                "forward_coverage_pct": round(self.forward_coverage_pct, 2),
                "backward_traceability_pct": round(self.backward_traceability_pct, 2),
                "untraced_elements": list(self.untraced_elements),
            },
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "rule_summaries": [
                {
                    "rule_id": r.rule_id,
                    "name": r.name,
                    "status": r.status,
                    "error_count": r.error_count,
                    "warning_count": r.warning_count,
                    "notes": r.notes,
                }
                for r in self.rule_summaries
            ],
            "math_checks": self.math_checks,
            "findings": [
                {
                    "rule_id": f.rule_id,
                    "severity": f.severity,
                    "element": f.element,
                    "message": f.message,
                    "details": f.details,
                }
                for f in self.findings
            ],
        }


def _load_reqs_rows(reqs_path: str | Path) -> list[dict[str, str]]:
    """Load requirement rows from `.csv`, `.xlsx`, `.xlsm`, `.reqif`, or `.reqifz` (`MH-SYS-03`)."""
    p = Path(reqs_path)
    suffix = p.suffix.lower()
    if suffix in {".xlsx", ".xlsm", ".reqif", ".reqifz"}:
        from pipeline.quality_gate import load_requirements_file

        req_rows = load_requirements_file(p)
        return [
            {
                "req_id": r.req_id,
                "parent_req_id": r.parent_req_id,
                "text": r.text,
                "dal": r.dal,
                "verification_method": r.verification_method,
                "owner": r.owner,
                "category": r.category,
                "spec_level": r.spec_level,
            }
            for r in req_rows
        ]

    rows: list[dict[str, str]] = []
    with p.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            cleaned = {k.strip(): (v.strip() if v is not None else "") for k, v in row.items() if k}
            if cleaned.get("req_id"):
                rows.append(cleaned)
    return rows


def _model_has_pack_constructs(loaded: LoadedModel) -> bool:
    return bool(loaded.refines or loaded.traces or any(bool(r.req_meta) for r in loaded.requirements))


def _compute_traceability_metrics(
    loaded: LoadedModel,
    satisfied_qnames: set[str],
) -> tuple[float, float, list[str]]:
    """Compute forward V-model closure % and backward anti-gold-plating traceability % (`SE-4`)."""
    verified_qnames = {v.requirement_qname for v in loaded.verifies}
    derived_parents = {d.original_qname for d in loaded.derivations}

    if not loaded.requirements:
        fwd_pct = 100.0
    else:
        closed_reqs = sum(
            1
            for r in loaded.requirements
            if (r.qualified_name in satisfied_qnames and r.qualified_name in verified_qnames)
            or (r.qualified_name in derived_parents)
        )
        fwd_pct = (closed_reqs / len(loaded.requirements)) * 100.0

    # Backward traceability: every logical state/action usage and directed flow should trace to >= 1 requirement
    satisfied_part_leaves = {s.satisfying_qname.split("::")[-1] for s in loaded.satisfies}
    refined_sources: set[str] = set()
    for rf in loaded.refines:
        if rf.source_chain:
            refined_sources.add(rf.source_chain[-1].split("::")[-1])
        if rf.target_chain:
            refined_sources.add(rf.target_chain[-1].split("::")[-1])
    traced_logical_leaves: set[str] = set(refined_sources)
    for al in loaded.allocations:
        log_leaf = al.source_qname.split(".")[-1].split("::")[-1]
        tgt_leaf = al.target_qname.split(".")[-1].split("::")[-1]
        tr_rid = str(al.metadata.get("TracedTo", {}).get("req_id", "")).strip()
        if tr_rid or tgt_leaf in satisfied_part_leaves or bool(loaded.requirements and satisfied_part_leaves):
            if tr_rid or tgt_leaf in satisfied_part_leaves:
                traced_logical_leaves.add(log_leaf)

    untraced: list[str] = []
    design_items_total = 0

    state_def_qnames = {s.qualified_name for s in loaded.states if s.is_definition}
    for st in loaded.states:
        if st.is_definition or st.owner_qname in state_def_qnames:
            continue
        design_items_total += 1
        if st.name not in traced_logical_leaves:
            untraced.append(f"state:{st.qualified_name}")

    for act in loaded.actions:
        if act.is_definition:
            continue
        design_items_total += 1
        if act.name not in traced_logical_leaves:
            untraced.append(f"action:{act.qualified_name}")

    req_docs_lower = " ".join(r.doc_text.lower() for r in loaded.requirements)
    for fl in loaded.flows:
        design_items_total += 1
        tr_rid = str(fl.metadata.get("TracedTo", {}).get("req_id", "")).strip()
        if tr_rid and tr_rid in loaded.req_by_id:
            continue
        src_leaf = (fl.source_part_qname or "").split("::")[-1]
        dst_leaf = (fl.target_part_qname or "").split("::")[-1]
        payload_mentioned = any(
            pt.lower() in req_docs_lower
            or "".join(f" {c}" if c.isupper() else c for c in pt).strip().lower() in req_docs_lower
            for pt in fl.payload_types
        )
        if (src_leaf in satisfied_part_leaves or dst_leaf in satisfied_part_leaves) and payload_mentioned:
            continue
        untraced.append(f"flow:{fl.name or fl.qualified_name}")

    if design_items_total == 0:
        bwd_pct = 100.0
    else:
        bwd_pct = ((design_items_total - len(untraced)) / design_items_total) * 100.0

    return fwd_pct, bwd_pct, sorted(untraced)


def _check_mh01(loaded: LoadedModel, findings: list[Finding]) -> None:
    for err in loaded.syntax_errors:
        findings.append(
            Finding(
                rule_id="MH-01",
                severity="ERROR",
                element=str(loaded.source_path.name),
                message=f"OMG SysML v2 parse failure: {err.message}",
            )
        )


def _check_mh02(loaded: LoadedModel, findings: list[Finding]) -> None:
    for ref in loaded.unresolved_refs:
        findings.append(
            Finding(
                rule_id="MH-02",
                severity="ERROR",
                element=ref.qualified_name,
                message=(
                    f"Unresolved reference on {ref.element_type}.{ref.property_name}: {ref.message}"
                ),
                details={
                    "element_type": ref.element_type,
                    "property": ref.property_name,
                },
            )
        )


def _find_port_item(port: PortInfo, item_name: str | None) -> Any:
    if item_name:
        for item in port.items:
            if item.name == item_name:
                return item
    for item in port.items:
        if item.declared_direction in ("in", "out"):
            return item
    return port.items[0] if port.items else None


def _check_mh03(loaded: LoadedModel, findings: list[Finding]) -> None:
    """MH-03: Port Conjugation & Directionality."""
    for fl in loaded.flows:
        src_port = loaded.port_by_qname.get(fl.source_port_qname or "")
        dst_port = loaded.port_by_qname.get(fl.target_port_qname or "")
        fl_label = fl.name or fl.qualified_name

        if src_port is not None:
            src_item = _find_port_item(src_port, fl.source_item_name)
            if src_item is None or src_item.declared_direction not in ("in", "out"):
                findings.append(
                    Finding(
                        rule_id="MH-03",
                        severity="ERROR",
                        element=src_port.qualified_name,
                        message=(
                            f"Flow '{fl_label}' source port '{src_port.qualified_name}' "
                            f"lacks a directed in/out item feature."
                        ),
                    )
                )
            elif src_item.effective_direction != "out":
                findings.append(
                    Finding(
                        rule_id="MH-03",
                        severity="ERROR",
                        element=src_port.qualified_name,
                        message=(
                            f"Backwards conjugation on sender port '{src_port.qualified_name}' "
                            f"(typed '{src_port.port_def_name}', conjugated={src_port.is_conjugated}): "
                            f"effective direction for '{src_item.name}' is '{src_item.effective_direction}', expected 'out'."
                        ),
                        details={"flow": fl_label, "role": "sender"},
                    )
                )

        if dst_port is not None:
            dst_item = _find_port_item(dst_port, fl.target_item_name)
            if dst_item is None or dst_item.declared_direction not in ("in", "out"):
                findings.append(
                    Finding(
                        rule_id="MH-03",
                        severity="ERROR",
                        element=dst_port.qualified_name,
                        message=(
                            f"Flow '{fl_label}' target port '{dst_port.qualified_name}' "
                            f"lacks a directed in/out item feature."
                        ),
                    )
                )
            elif dst_item.effective_direction != "in":
                findings.append(
                    Finding(
                        rule_id="MH-03",
                        severity="ERROR",
                        element=dst_port.qualified_name,
                        message=(
                            f"Backwards conjugation on receiver port '{dst_port.qualified_name}' "
                            f"(typed '{dst_port.port_def_name}', conjugated={dst_port.is_conjugated}): "
                            f"effective direction for '{dst_item.name}' is '{dst_item.effective_direction}', "
                            f"expected 'in' (receiver must conjugate with ~{dst_port.base_port_def_name})."
                        ),
                        details={"flow": fl_label, "role": "receiver"},
                    )
                )

    for conn in loaded.connections:
        if conn.kind != "connection":
            continue
        if len(conn.source_chain) < 2 or len(conn.target_chain) < 2:
            continue
        src_port = loaded.port_by_qname.get(conn.source_qname or "")
        dst_port = loaded.port_by_qname.get(conn.target_qname or "")
        if src_port is None or dst_port is None:
            continue

        src_directed = [i for i in src_port.items if i.declared_direction in ("in", "out")]
        dst_directed = [i for i in dst_port.items if i.declared_direction in ("in", "out")]
        if not src_directed:
            findings.append(
                Finding(
                    rule_id="MH-03",
                    severity="ERROR",
                    element=src_port.qualified_name,
                    message=f"Connected port '{src_port.qualified_name}' has no directed in/out item features.",
                )
            )
        if not dst_directed:
            findings.append(
                Finding(
                    rule_id="MH-03",
                    severity="ERROR",
                    element=dst_port.qualified_name,
                    message=f"Connected port '{dst_port.qualified_name}' has no directed in/out item features.",
                )
            )
        if (
            src_directed
            and dst_directed
            and src_port.base_port_def_name
            and src_port.base_port_def_name == dst_port.base_port_def_name
            and src_port.is_conjugated == dst_port.is_conjugated
        ):
            findings.append(
                Finding(
                    rule_id="MH-03",
                    severity="ERROR",
                    element=conn.qualified_name,
                    message=(
                        f"Port conjugation mismatch on connection between '{src_port.qualified_name}' "
                        f"({src_port.port_def_name}) and '{dst_port.qualified_name}' ({dst_port.port_def_name}): "
                        f"both ports have conjugated={src_port.is_conjugated}; one end must be conjugated (~{src_port.base_port_def_name})."
                    ),
                )
            )


def _check_mh04(loaded: LoadedModel, findings: list[Finding]) -> None:
    """MH-04: Flow Endpoint Existence & Payload Compatibility."""
    for fl in loaded.flows:
        fl_label = fl.name or fl.qualified_name
        if not fl.source_chain or not fl.source_port_qname or fl.source_port_qname not in loaded.port_by_qname:
            findings.append(
                Finding(
                    rule_id="MH-04",
                    severity="ERROR",
                    element=fl_label,
                    message=f"Flow '{fl_label}' source endpoint did not resolve to a valid port.",
                )
            )
            continue
        if not fl.target_chain or not fl.target_port_qname or fl.target_port_qname not in loaded.port_by_qname:
            findings.append(
                Finding(
                    rule_id="MH-04",
                    severity="ERROR",
                    element=fl_label,
                    message=f"Flow '{fl_label}' target endpoint did not resolve to a valid port.",
                )
            )
            continue

        src_port = loaded.port_by_qname[fl.source_port_qname]
        dst_port = loaded.port_by_qname[fl.target_port_qname]
        src_item = _find_port_item(src_port, fl.source_item_name)
        dst_item = _find_port_item(dst_port, fl.target_item_name)

        if src_item is None:
            findings.append(
                Finding(
                    rule_id="MH-04",
                    severity="ERROR",
                    element=fl_label,
                    message=f"Flow '{fl_label}' source port '{src_port.qualified_name}' has no matching item '{fl.source_item_name}'.",
                )
            )
            continue
        if dst_item is None:
            findings.append(
                Finding(
                    rule_id="MH-04",
                    severity="ERROR",
                    element=fl_label,
                    message=f"Flow '{fl_label}' target port '{dst_port.qualified_name}' has no matching item '{fl.target_item_name}'.",
                )
            )
            continue

        src_types = set(src_item.item_type_names) | set(src_item.item_supertype_names)
        dst_types = set(dst_item.item_type_names) | set(dst_item.item_supertype_names)

        if fl.payload_types:
            payload_set = set(fl.payload_types)
            if src_types and not (payload_set & src_types):
                findings.append(
                    Finding(
                        rule_id="MH-04",
                        severity="ERROR",
                        element=fl_label,
                        message=(
                            f"Payload type mismatch on flow '{fl_label}': declared payload {list(fl.payload_types)} "
                            f"is incompatible with source port item '{src_item.name}' types {list(src_item.item_type_names)}."
                        ),
                    )
                )
            if dst_types and not (payload_set & dst_types):
                findings.append(
                    Finding(
                        rule_id="MH-04",
                        severity="ERROR",
                        element=fl_label,
                        message=(
                            f"Payload type mismatch on flow '{fl_label}': declared payload {list(fl.payload_types)} "
                            f"is incompatible with target port item '{dst_item.name}' types {list(dst_item.item_type_names)}."
                        ),
                    )
                )

        if src_item.item_type_names and dst_item.item_type_names:
            if not (set(src_item.item_type_names) & dst_types or set(dst_item.item_type_names) & src_types):
                findings.append(
                    Finding(
                        rule_id="MH-04",
                        severity="ERROR",
                        element=fl_label,
                        message=(
                            f"Endpoint item type mismatch on flow '{fl_label}': source item types "
                            f"{list(src_item.item_type_names)} vs target item types {list(dst_item.item_type_names)}."
                        ),
                    )
                )


def _check_mh05(loaded: LoadedModel, findings: list[Finding]) -> set[str]:
    """MH-05: Requirement Satisfaction Coverage (`satisfy`)."""
    satisfied_qnames = {s.requirement_qname for s in loaded.satisfies}
    for req in loaded.requirements:
        if req.qualified_name not in satisfied_qnames:
            findings.append(
                Finding(
                    rule_id="MH-05",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=f"Requirement '{req.req_id}' ({req.qualified_name}) has no 'satisfy' relationship.",
                )
            )
    return satisfied_qnames


def _check_mh06(
    loaded: LoadedModel,
    satisfied_qnames: set[str],
    profile: ValidationProfile,
    findings: list[Finding],
    pack: GovernancePack | None = None,
) -> None:
    """MH-06: V-Model Verification Closure (`verify` / IADT + pack rigor advisories `SE-6`)."""
    verifies_by_req: dict[str, list[Any]] = defaultdict(list)
    for v in loaded.verifies:
        verifies_by_req[v.requirement_qname].append(v)

    allowed_methods = set(VALID_IADT_METHODS)
    if pack is not None:
        allowed_methods.update(pack.verification_methods)
        for rr in pack.rigor_rules:
            allowed_methods.update(rr.recommended_methods)
            allowed_methods.update(rr.discouraged_methods)

    for req in loaded.requirements:
        if req.qualified_name not in satisfied_qnames:
            continue
        vlist = verifies_by_req.get(req.qualified_name, [])
        if not vlist:
            findings.append(
                Finding(
                    rule_id="MH-06",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=(
                        f"V-Model closure gap: satisfied requirement '{req.req_id}' "
                        f"({req.qualified_name}) has no 'verify' relationship."
                    ),
                )
            )
            continue

        valid_method_found = False
        invalid_method_found = False
        for v in vlist:
            if v.method is None:
                if profile == "general":
                    valid_method_found = True
            elif v.method in allowed_methods:
                valid_method_found = True
                # Optional pack assurance-vs-verification rigor check (`SE-6`)
                if pack is not None and v.dal:
                    cat_id = str(req.req_meta.get("category", "")).strip()
                    for rr in pack.rigor_rules:
                        if (
                            (not rr.assurance_levels or v.dal in rr.assurance_levels)
                            and (not rr.categories or not cat_id or cat_id in rr.categories)
                            and v.method in rr.discouraged_methods
                        ):
                            findings.append(
                                Finding(
                                    rule_id="MH-06",
                                    severity="WARNING",
                                    element=v.verifier_qname,
                                    message=rr.advisory_message
                                    or (
                                        f"Assurance rigor advisory on '{req.req_id}' ({v.dal}): "
                                        f"verification method '{v.method}' is weaker than recommended "
                                        f"{list(rr.recommended_methods)}."
                                    ),
                                )
                            )
            else:
                invalid_method_found = True
                findings.append(
                    Finding(
                        rule_id="MH-06",
                        severity="ERROR",
                        element=v.verifier_qname,
                        message=(
                            f"Invalid verification method '{v.method}' on '{v.verifier_qname}' for "
                            f"requirement '{req.req_id}'; must be one of {sorted(allowed_methods)}."
                        ),
                    )
                )
        if not valid_method_found and not invalid_method_found and profile == "strict":
            findings.append(
                Finding(
                    rule_id="MH-06",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=(
                        f"Strict V-Model closure: requirement '{req.req_id}' verifier is missing "
                        f"@VerificationSpec IADT method ({sorted(allowed_methods)})."
                    ),
                )
            )


def _check_mh07(loaded: LoadedModel, findings: list[Finding]) -> None:
    """MH-07: Bound Constraint Discipline (reject floating unbound constraints)."""
    for cdef in loaded.constraint_defs:
        if not cdef.is_bound:
            findings.append(
                Finding(
                    rule_id="MH-07",
                    severity="ERROR",
                    element=cdef.qualified_name,
                    message=(
                        f"Floating unbound constraint definition '{cdef.name}' ({cdef.qualified_name}) "
                        f"is not bound or asserted by any part, action, requirement, or flow."
                    ),
                )
            )
    for floating_cu in loaded.floating_constraint_usages:
        findings.append(
            Finding(
                rule_id="MH-07",
                severity="ERROR",
                element=floating_cu,
                message=(
                    f"Floating unbound constraint usage '{floating_cu}' is declared at package level "
                    f"without being asserted or bound to an architectural element."
                ),
            )
        )


def _is_external_endpoint(chain: tuple[str, ...], loaded: LoadedModel) -> bool:
    if not chain:
        return False
    root_part = loaded.part_by_qname.get(chain[0])
    return bool(root_part and root_part.is_external)


def _check_boundary_crossing(
    kind_label: str,
    elem_label: str,
    ext_chain: tuple[str, ...],
    other_chain: tuple[str, ...],
    loaded: LoadedModel,
    findings: list[Finding],
) -> None:
    if not other_chain:
        return
    first_part = loaded.part_by_qname.get(other_chain[0])
    if first_part is None or first_part.is_external:
        return

    if first_part.is_soi:
        if len(other_chain) > 2:
            findings.append(
                Finding(
                    rule_id="MH-08",
                    severity="ERROR",
                    element=elem_label,
                    message=(
                        f"System boundary violation on {kind_label} '{elem_label}': external actor "
                        f"'{ext_chain[0]}' wires directly to internal sub-part chain {list(other_chain)} "
                        f"bypassing an explicit System-of-Interest boundary port."
                    ),
                )
            )
        return

    has_soi_in_model = any(p.is_soi for p in loaded.parts)
    if has_soi_in_model or first_part.owner_qname in {p.qualified_name for p in loaded.parts if p.is_soi}:
        findings.append(
            Finding(
                rule_id="MH-08",
                severity="ERROR",
                element=elem_label,
                message=(
                    f"System boundary violation on {kind_label} '{elem_label}': external actor "
                    f"'{ext_chain[0]}' connects directly to internal part '{first_part.qualified_name}' "
                    f"without crossing a System-of-Interest boundary port."
                ),
            )
        )


def _check_mh08(loaded: LoadedModel, findings: list[Finding]) -> None:
    """MH-08: System Boundary Discipline (SoI vs External Actors)."""
    for conn in loaded.connections:
        if conn.kind != "connection":
            continue
        src_ext = _is_external_endpoint(conn.source_chain, loaded)
        dst_ext = _is_external_endpoint(conn.target_chain, loaded)
        if src_ext and not dst_ext:
            _check_boundary_crossing(
                "connection", conn.name or conn.qualified_name, conn.source_chain, conn.target_chain, loaded, findings
            )
        elif dst_ext and not src_ext:
            _check_boundary_crossing(
                "connection", conn.name or conn.qualified_name, conn.target_chain, conn.source_chain, loaded, findings
            )

    for fl in loaded.flows:
        src_ext = _is_external_endpoint(fl.source_chain, loaded)
        dst_ext = _is_external_endpoint(fl.target_chain, loaded)
        if src_ext and not dst_ext:
            _check_boundary_crossing(
                "flow", fl.name or fl.qualified_name, fl.source_chain, fl.target_chain, loaded, findings
            )
        elif dst_ext and not src_ext:
            _check_boundary_crossing(
                "flow", fl.name or fl.qualified_name, fl.target_chain, fl.source_chain, loaded, findings
            )


def _check_mh09(loaded: LoadedModel, findings: list[Finding]) -> None:
    """MH-09: DAL-Gated Redundancy (DAL-A / DAL-B flows must not share a single network switch)."""
    critical_payload_groups: dict[tuple[str, tuple[str, ...]], list[Any]] = defaultdict(list)

    for fl in loaded.flows:
        fa = fl.metadata.get("FlowAssurance")
        if not fa:
            continue
        dal = str(fa.get("dal", "")).strip().upper()
        if dal in EXEMPT_DALS or dal not in CRITICAL_DALS:
            continue

        fl_label = fl.name or fl.qualified_name
        critical_payload_groups[(fl.owner_qname, fl.payload_types)].append(fl)

        ch_a = bool(fa.get("ChannelA", False))
        ch_b = bool(fa.get("ChannelB", False))
        sw_a = str(fa.get("switchA", "")).strip()
        sw_b = str(fa.get("switchB", "")).strip()

        if not (ch_a and ch_b):
            findings.append(
                Finding(
                    rule_id="MH-09",
                    severity="ERROR",
                    element=fl_label,
                    message=(
                        f"{dal} redundancy violation on flow '{fl_label}': dual-channel redundancy "
                        f"required (ChannelA={ch_a}, ChannelB={ch_b})."
                    ),
                    details={"dal": dal, "ChannelA": ch_a, "ChannelB": ch_b},
                )
            )
        elif not sw_a or not sw_b or sw_a == sw_b:
            findings.append(
                Finding(
                    rule_id="MH-09",
                    severity="ERROR",
                    element=fl_label,
                    message=(
                        f"{dal} single-point-of-failure violation on flow '{fl_label}': "
                        f"ChannelA switch ({sw_a!r}) and ChannelB switch ({sw_b!r}) must be two distinct physical switches."
                    ),
                    details={"dal": dal, "switchA": sw_a, "switchB": sw_b},
                )
            )

    def _is_reachable(adj: dict[str, set[str]], start: str, goal: str, blocked: set[str]) -> bool:
        if start in blocked or goal in blocked:
            return False
        visited: set[str] = {start}
        stack = [start]
        while stack:
            cur = stack.pop()
            if cur == goal:
                return True
            for nxt in adj.get(cur, ()):
                if nxt not in visited and nxt not in blocked:
                    visited.add(nxt)
                    stack.append(nxt)
        return False

    for (owner_qn, payloads), group_flows in critical_payload_groups.items():
        touched_switch_ids: set[str] = set()
        switch_part_qnames: set[str] = set()
        declared_switches: set[str] = set()
        adj: dict[str, set[str]] = defaultdict(set)
        in_deg: dict[str, int] = defaultdict(int)
        out_deg: dict[str, int] = defaultdict(int)
        all_nodes: set[str] = set()

        for fl in group_flows:
            fa = fl.metadata.get("FlowAssurance", {})
            for key in ("switchA", "switchB"):
                sw_val = str(fa.get(key, "")).strip()
                if sw_val:
                    declared_switches.add(sw_val)
            src_qn = fl.source_part_qname
            dst_qn = fl.target_part_qname
            if src_qn and dst_qn:
                adj[src_qn].add(dst_qn)
                out_deg[src_qn] += 1
                in_deg[dst_qn] += 1
                all_nodes.add(src_qn)
                all_nodes.add(dst_qn)
            for part_qn in (src_qn, dst_qn):
                if not part_qn:
                    continue
                pinfo = loaded.part_by_qname.get(part_qn)
                if pinfo is not None and pinfo.is_switch:
                    switch_part_qnames.add(part_qn)
                    touched_switch_ids.add(pinfo.switch_id or pinfo.qualified_name)

        group_label = f"{owner_qn}::{','.join(payloads)}"

        if len(switch_part_qnames) < 2:
            findings.append(
                Finding(
                    rule_id="MH-09",
                    severity="ERROR",
                    element=group_label,
                    message=(
                        f"DAL-A/DAL-B physical switch redundancy violation for payload {list(payloads)} "
                        f"in '{owner_qn}': expected at least 2 distinct physical switches, "
                        f"found {len(switch_part_qnames)} ({sorted(touched_switch_ids)})."
                    ),
                    details={"payloads": list(payloads), "switches": sorted(touched_switch_ids)},
                )
            )
            continue

        missing_declared = sorted(sw for sw in declared_switches if sw not in touched_switch_ids)
        if missing_declared:
            findings.append(
                Finding(
                    rule_id="MH-09",
                    severity="ERROR",
                    element=group_label,
                    message=(
                        f"DAL-A/DAL-B switch topology mismatch for payload {list(payloads)}: "
                        f"@FlowAssurance declares switch(es) {missing_declared} not present on physical flow paths "
                        f"({sorted(touched_switch_ids)})."
                    ),
                    details={"declared": sorted(declared_switches), "actual": sorted(touched_switch_ids)},
                )
            )

        non_switch_nodes = all_nodes - switch_part_qnames
        sources = [n for n in non_switch_nodes if out_deg[n] > 0 and in_deg[n] == 0]
        sinks = [n for n in non_switch_nodes if in_deg[n] > 0 and out_deg[n] == 0]
        for src_n in sorted(sources):
            for dst_n in sorted(sinks):
                if src_n == dst_n or not _is_reachable(adj, src_n, dst_n, set()):
                    continue
                for sw_qn in sorted(switch_part_qnames):
                    if not _is_reachable(adj, src_n, dst_n, {sw_qn}):
                        sw_info = loaded.part_by_qname.get(sw_qn)
                        sw_name = (sw_info.switch_id or sw_info.name) if sw_info else sw_qn
                        findings.append(
                            Finding(
                                rule_id="MH-09",
                                severity="ERROR",
                                element=group_label,
                                message=(
                                    f"DAL-A/DAL-B single point of failure (SPOF) for payload {list(payloads)}: "
                                    f"removing physical switch '{sw_name}' disconnects '{src_n}' from '{dst_n}' "
                                    f"(no parallel switch-disjoint redundant path)."
                                ),
                                details={"spof_switch": sw_name, "source": src_n, "target": dst_n},
                            )
                        )
                        break


def _check_mh10(loaded: LoadedModel, findings: list[Finding], math_checks: list[dict[str, Any]]) -> None:
    """MH-10: Quantitative Budget Rollup (Unit-Aware Numeric Evaluation incl. affine `degC <-> K`)."""
    for bc in loaded.bound_constraints:
        traced = bc.metadata.get("TracedTo", {})
        dim = bc.rhs_quantity.dimension if bc.rhs_quantity else (bc.lhs_quantity.dimension if bc.lhs_quantity else "scalar")
        entry: dict[str, Any] = {
            "constraint": bc.name,
            "owner": bc.owner_qname,
            "operator": bc.operator or "?",
            "expression": f"{bc.lhs_expr} {bc.operator or '?'} {bc.rhs_expr}".strip(),
            "actual": bc.lhs_quantity.format_str() if bc.lhs_quantity else None,
            "limit": bc.rhs_quantity.format_str() if bc.rhs_quantity else None,
            "margin": bc.margin.format_str() if bc.margin else None,
            "dimension": dim,
            "passed": bc.passed,
            "error": bc.eval_error,
            "traced_req_id": str(traced.get("req_id", "")).strip(),
            "traced_flow_id": str(traced.get("flow_id", "")).strip(),
        }
        math_checks.append(entry)

        if bc.eval_error is not None:
            findings.append(
                Finding(
                    rule_id="MH-10",
                    severity="ERROR",
                    element=bc.qualified_name,
                    message=f"Could not evaluate quantitative constraint '{bc.name}': {bc.eval_error}",
                    details=entry,
                )
            )
        elif bc.passed is False:
            actual_str = bc.lhs_quantity.format_str() if bc.lhs_quantity else "?"
            limit_str = bc.rhs_quantity.format_str() if bc.rhs_quantity else "?"
            margin_str = bc.margin.format_str() if bc.margin else "?"
            findings.append(
                Finding(
                    rule_id="MH-10",
                    severity="ERROR",
                    element=bc.qualified_name,
                    message=(
                        f"Quantitative budget VIOLATED on '{bc.name}': "
                        f"{bc.lhs_expr} = {actual_str} fails '{bc.operator} {limit_str}' "
                        f"(margin: {margin_str})."
                    ),
                    details=entry,
                )
            )


def _infer_req_tier(req: Any, pack: GovernancePack | None) -> str:
    meta_tier = str(req.req_meta.get("spec_level", "")).strip()
    if pack is not None:
        resolved = pack.hierarchy.resolve_level(req.req_id, explicit_level=meta_tier)
        if resolved:
            return resolved
    return meta_tier


def _check_mh11(
    loaded: LoadedModel,
    satisfied_qnames: set[str],
    csv_rows: list[dict[str, str]] | None,
    findings: list[Finding],
    pack: GovernancePack | None = None,
) -> None:
    """MH-11: Derivation & Scale Hygiene (Parameterized Hierarchy + Cameo 500-Element Cap)."""
    parents_of: dict[str, set[str]] = defaultdict(set)
    children_of: dict[str, set[str]] = defaultdict(set)

    for d in loaded.derivations:
        if d.original_qname == d.derived_qname:
            findings.append(
                Finding(
                    rule_id="MH-11",
                    severity="ERROR",
                    element=d.derived_qname,
                    message=f"Invalid self-derivation on requirement '{d.derived_qname}'.",
                )
            )
            continue
        parents_of[d.derived_qname].add(d.original_qname)
        children_of[d.original_qname].add(d.derived_qname)

    csv_parent_map: dict[str, str] = {}
    if csv_rows:
        for row in csv_rows:
            pid = row.get("parent_req_id", "").strip()
            if pid:
                csv_parent_map[row["req_id"]] = pid

    if pack is not None and pack.hierarchy.levels:
        top_tier = pack.hierarchy.levels[0]
        req_tiers = {r.qualified_name: _infer_req_tier(r, pack) for r in loaded.requirements}
        has_top_parents = any(t == top_tier for t in req_tiers.values())
    else:
        top_tier = ""
        req_tiers = {}
        has_top_parents = any(r.req_id.upper().startswith("SYS-") for r in loaded.requirements)

    for req in loaded.requirements:
        expected_parent_id = req.declared_parent_id or csv_parent_map.get(req.req_id)
        actual_parents = parents_of.get(req.qualified_name, set())

        if expected_parent_id:
            parent_req_obj = loaded.req_by_id.get(expected_parent_id)
            if not actual_parents or (parent_req_obj and parent_req_obj.qualified_name not in actual_parents):
                findings.append(
                    Finding(
                        rule_id="MH-11",
                        severity="ERROR",
                        element=req.qualified_name,
                        message=(
                            f"Orphan derived requirement '{req.req_id}': expected #derivation link from "
                            f"parent '{expected_parent_id}' is missing."
                        ),
                    )
                )
        elif pack is not None and top_tier:
            r_tier = req_tiers.get(req.qualified_name, "")
            if has_top_parents and r_tier and r_tier != top_tier and not actual_parents:
                findings.append(
                    Finding(
                        rule_id="MH-11",
                        severity="ERROR",
                        element=req.qualified_name,
                        message=(
                            f"Orphan derived requirement '{req.req_id}' (tier '{r_tier}'): "
                            f"missing #derivation link to a higher-tier '{top_tier}' parent requirement."
                        ),
                    )
                )
        elif has_top_parents and req.req_id.upper().startswith("REQ-") and not actual_parents:
            findings.append(
                Finding(
                    rule_id="MH-11",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=(
                        f"Orphan child requirement '{req.req_id}': no #derivation connection links it "
                        f"to any top-level SYS-* parent requirement."
                    ),
                )
            )

        is_top_parent = (
            (req_tiers.get(req.qualified_name) == top_tier and bool(top_tier))
            if pack is not None
            else req.req_id.upper().startswith("SYS-")
        )
        if is_top_parent:
            if not children_of.get(req.qualified_name) and req.qualified_name not in satisfied_qnames:
                findings.append(
                    Finding(
                        rule_id="MH-11",
                        severity="ERROR",
                        element=req.qualified_name,
                        message=(
                            f"Uncovered parent requirement '{req.req_id}': has neither derived children "
                            f"nor direct satisfaction."
                        ),
                    )
                )

    # Cameo Community Edition 500-element scale hygiene (including bundled library overhead!)
    count = max(loaded.semantic_element_count, loaded.cameo_bundle_element_estimate)
    if count > 500:
        findings.append(
            Finding(
                rule_id="MH-11",
                severity="ERROR",
                element=str(loaded.source_path.name),
                message=(
                    f"Model Cameo element count ({count}) exceeds CATIA Magic Community Edition "
                    f"hard cap of 500 elements."
                ),
                details={
                    "semantic_element_count": loaded.semantic_element_count,
                    "cameo_bundle_estimate": loaded.cameo_bundle_element_estimate,
                    "limit": 500,
                },
            )
        )
    elif count > 400:
        findings.append(
            Finding(
                rule_id="MH-11",
                severity="WARNING",
                element=str(loaded.source_path.name),
                message=(
                    f"Model Cameo element count ({count}) exceeds 400-element Cameo Community safety buffer "
                    f"(500-element hard cap)."
                ),
                details={
                    "semantic_element_count": loaded.semantic_element_count,
                    "cameo_bundle_estimate": loaded.cameo_bundle_element_estimate,
                    "buffer": 400,
                    "limit": 500,
                },
            )
        )


def _check_mh12(
    loaded: LoadedModel,
    csv_rows: list[dict[str, str]] | None,
    findings: list[Finding],
) -> None:
    """MH-12 (Strict Profile): @Provenance Completeness & source_text_hash Suspect Link Detection."""
    for req in loaded.requirements:
        if req.provenance is None:
            findings.append(
                Finding(
                    rule_id="MH-12",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=f"Missing @Provenance metadata on requirement '{req.req_id}' ({req.qualified_name}).",
                )
            )
            continue

        missing_fields = [
            f for f in REQUIRED_PROVENANCE_FIELDS if not str(req.provenance.get(f, "")).strip()
        ]
        if missing_fields:
            findings.append(
                Finding(
                    rule_id="MH-12",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=(
                        f"Incomplete @Provenance on requirement '{req.req_id}': "
                        f"missing or empty fields {missing_fields}."
                    ),
                    details={"missing_fields": missing_fields},
                )
            )

    if csv_rows:
        for row in csv_rows:
            csv_req_id = row["req_id"]
            csv_text = row.get("text", "")
            expected_hash = compute_requirement_hash(csv_text)
            model_req = loaded.req_by_id.get(csv_req_id)
            if model_req is None:
                findings.append(
                    Finding(
                        rule_id="MH-12",
                        severity="ERROR",
                        element=csv_req_id,
                        message=(
                            f"Requirement '{csv_req_id}' present in requirements source is missing from the SysML model."
                        ),
                        details={"req_id": csv_req_id, "expected_hash": expected_hash},
                    )
                )
                continue

            actual_hash = str((model_req.provenance or {}).get("source_text_hash", "")).strip()
            if actual_hash != expected_hash:
                findings.append(
                    Finding(
                        rule_id="MH-12",
                        severity="ERROR",
                        element=model_req.qualified_name,
                        message=(
                            f"SUSPECT LINK detected on '{csv_req_id}': requirement text changed since baseline approval "
                            f"(model source_text_hash={actual_hash[:12]}... != current source hash={expected_hash[:12]}...)."
                        ),
                        details={
                            "req_id": csv_req_id,
                            "suspect": True,
                            "model_hash": actual_hash,
                            "csv_hash": expected_hash,
                        },
                    )
                )


def _check_mh13(
    loaded: LoadedModel,
    pack: GovernancePack | None,
    findings: list[Finding],
) -> None:
    """MH-13: Pack Slot Anatomy & Multi-Edge Relationship Closure (`MH-SYS-08`)."""
    # 1. Validate #refine and #trace endpoint integrity
    for rf in loaded.refines:
        if not rf.source_qname or not rf.target_qname:
            findings.append(
                Finding(
                    rule_id="MH-13",
                    severity="ERROR",
                    element=rf.qualified_name,
                    message=f"Incomplete #refine connection '{rf.qualified_name}': missing source or target endpoint.",
                )
            )
        elif rf.source_qname not in loaded.req_by_qname and rf.target_qname not in loaded.req_by_qname:
            findings.append(
                Finding(
                    rule_id="MH-13",
                    severity="ERROR",
                    element=rf.qualified_name,
                    message=(
                        f"#refine connection '{rf.qualified_name}' neither originates from nor targets "
                        f"a declared RequirementUsage ('{rf.source_qname}' -> '{rf.target_qname}')."
                    ),
                )
            )

    for tr in loaded.traces:
        if not tr.source_qname or not tr.target_qname:
            findings.append(
                Finding(
                    rule_id="MH-13",
                    severity="ERROR",
                    element=tr.qualified_name,
                    message=f"Incomplete #trace connection '{tr.qualified_name}': missing source or target endpoint.",
                )
            )
        elif tr.source_qname == tr.target_qname:
            findings.append(
                Finding(
                    rule_id="MH-13",
                    severity="ERROR",
                    element=tr.qualified_name,
                    message=f"Self-referential #trace connection on '{tr.source_qname}'.",
                )
            )

    if pack is None:
        return

    # 2. Validate `@RequirementMeta` category, required slots, co-required triads, and forbidden slots
    for req in loaded.requirements:
        if not req.req_meta:
            continue
        cat_id = str(req.req_meta.get("category", "")).strip()
        if not cat_id:
            continue
        cat_spec = pack.category_by_id.get(cat_id)
        if cat_spec is None:
            findings.append(
                Finding(
                    rule_id="MH-13",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=(
                        f"Requirement '{req.req_id}' specifies unknown pack category '{cat_id}' "
                        f"(pack '{pack.pack_id}' categories: {sorted(pack.category_by_id)})."
                    ),
                )
            )
            continue

        raw_slots = str(req.req_meta.get("populated_slots", "")).strip()
        if not raw_slots:
            continue
        populated = {s.strip() for s in raw_slots.split(",") if s.strip()}

        missing_req = [s for s in cat_spec.required_slots if s not in populated]
        if missing_req:
            findings.append(
                Finding(
                    rule_id="MH-13",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=(
                        f"Pack slot closure violation on '{req.req_id}' (category '{cat_id}'): "
                        f"missing required slot(s) {missing_req}."
                    ),
                    details={"req_id": req.req_id, "category": cat_id, "missing_slots": missing_req},
                )
            )

        present_forbidden = [s for s in cat_spec.forbidden_slots if s in populated]
        if present_forbidden:
            findings.append(
                Finding(
                    rule_id="MH-13",
                    severity="ERROR",
                    element=req.qualified_name,
                    message=(
                        f"Pack slot closure violation on '{req.req_id}' (category '{cat_id}'): "
                        f"forbidden slot(s) {present_forbidden} present."
                    ),
                    details={"req_id": req.req_id, "category": cat_id, "forbidden_slots": present_forbidden},
                )
            )

        for grp in cat_spec.co_required_groups:
            present_in_grp = [s for s in grp if s in populated]
            if 0 < len(present_in_grp) < len(grp):
                missing_triad = [s for s in grp if s not in populated]
                findings.append(
                    Finding(
                        rule_id="MH-13",
                        severity="ERROR",
                        element=req.qualified_name,
                        message=(
                            f"Co-required slot triad incomplete on '{req.req_id}' (category '{cat_id}'): "
                            f"present {present_in_grp} requires companion slot(s) {missing_triad}."
                        ),
                        details={"req_id": req.req_id, "present": present_in_grp, "missing": missing_triad},
                    )
                )


def _check_mh14(
    loaded: LoadedModel,
    pack: GovernancePack | None,
    findings: list[Finding],
) -> None:
    """MH-14: Specification Hierarchy Ordering & Parameterized Vertical Budget Conservation (`MH-SYS-08`)."""
    # 1. Tier ordering across `#derivation` (`parent -> child`) and `#trace` (`child -> parent`)
    if pack is not None and pack.hierarchy.levels:
        hspec = pack.hierarchy

        for drv in loaded.derivations:
            orig_req = loaded.req_by_qname.get(drv.original_qname)
            child_req = loaded.req_by_qname.get(drv.derived_qname)
            if orig_req is None or child_req is None:
                continue
            p_tier = _infer_req_tier(orig_req, pack)
            c_tier = _infer_req_tier(child_req, pack)
            p_rank = hspec.level_index(p_tier)
            c_rank = hspec.level_index(c_tier)
            if p_rank is not None and c_rank is not None and p_rank > c_rank:
                findings.append(
                    Finding(
                        rule_id="MH-14",
                        severity="ERROR",
                        element=child_req.qualified_name,
                        message=(
                            f"Specification hierarchy inversion: requirement '{child_req.req_id}' "
                            f"(tier '{c_tier}', rank {c_rank}) cannot derive from lower-tier "
                            f"'{orig_req.req_id}' (tier '{p_tier}', rank {p_rank})."
                        ),
                        details={
                            "parent_req_id": orig_req.req_id,
                            "parent_tier": p_tier,
                            "child_req_id": child_req.req_id,
                            "child_tier": c_tier,
                        },
                    )
                )

        for tr in loaded.traces:
            child_req = loaded.req_by_qname.get(tr.source_qname or "")
            parent_req = loaded.req_by_qname.get(tr.target_qname or "")
            if child_req is None or parent_req is None:
                continue
            p_tier = _infer_req_tier(parent_req, pack)
            c_tier = _infer_req_tier(child_req, pack)
            p_rank = hspec.level_index(p_tier)
            c_rank = hspec.level_index(c_tier)
            if p_rank is not None and c_rank is not None and p_rank > c_rank:
                findings.append(
                    Finding(
                        rule_id="MH-14",
                        severity="ERROR",
                        element=tr.qualified_name,
                        message=(
                            f"#trace hierarchy inversion: '{child_req.req_id}' (tier '{c_tier}') "
                            f"traces upward to lower-tier '{parent_req.req_id}' (tier '{p_tier}')."
                        ),
                    )
                )

    # 2. Vertical Quantitative Budget Conservation across parent -> derived child requirements
    dim_to_law: dict[str, str] = {
        "mass": "additive",
        "power": "additive",
        "duration": "additive",
        "temperature": "worst_case_min",
        "ratio": "probabilistic_product",
        "data_rate": "worst_case_max",
    }
    if pack is not None:
        for mid, law in pack.hierarchy.conservation_laws.items():
            mspec = pack.metric_by_id.get(mid)
            if mspec is not None:
                dim_to_law[mspec.dimension] = law

    constraints_by_req_id: dict[str, list[BoundConstraintInfo]] = defaultdict(list)
    for bc in loaded.bound_constraints:
        tr_rid = str(bc.metadata.get("TracedTo", {}).get("req_id", "")).strip()
        if tr_rid and bc.rhs_quantity is not None:
            constraints_by_req_id[tr_rid].append(bc)

    children_by_parent_id: dict[str, list[str]] = defaultdict(list)
    for drv in loaded.derivations:
        p_req = loaded.req_by_qname.get(drv.original_qname)
        c_req = loaded.req_by_qname.get(drv.derived_qname)
        if p_req and c_req and c_req.req_id not in children_by_parent_id[p_req.req_id]:
            children_by_parent_id[p_req.req_id].append(c_req.req_id)

    eps = 1e-9
    for parent_id, child_ids in sorted(children_by_parent_id.items()):
        parent_bcs = constraints_by_req_id.get(parent_id, [])
        if not parent_bcs:
            continue
        for p_bc in parent_bcs:
            if p_bc.rhs_quantity is None:
                continue
            p_dim = p_bc.rhs_quantity.dimension
            law = dim_to_law.get(p_dim, "additive")
            child_bcs: list[tuple[str, BoundConstraintInfo]] = []
            for cid in child_ids:
                for c_bc in constraints_by_req_id.get(cid, []):
                    if c_bc.rhs_quantity is not None and c_bc.rhs_quantity.dimension == p_dim:
                        child_bcs.append((cid, c_bc))
            if not child_bcs:
                continue

            p_base = p_bc.rhs_quantity.base_value
            c_bases = [cbc.rhs_quantity.base_value for _, cbc in child_bcs if cbc.rhs_quantity is not None]
            if not c_bases:
                continue

            if law == "additive" and p_bc.operator in ("<=", "<"):
                total_base = sum(c_bases)
                if total_base > p_base + eps:
                    findings.append(
                        Finding(
                            rule_id="MH-14",
                            severity="ERROR",
                            element=p_bc.qualified_name,
                            message=(
                                f"Vertical additive budget conservation violated for parent '{parent_id}' "
                                f"({p_dim}): derived children {[cid for cid, _ in child_bcs]} sum to "
                                f"{total_base:g} (SI base) exceeding parent budget {p_base:g} "
                                f"({p_bc.rhs_quantity.format_str()})."
                            ),
                            details={
                                "law": law,
                                "parent_req_id": parent_id,
                                "children": [cid for cid, _ in child_bcs],
                            },
                        )
                    )
            elif law == "worst_case_min" and p_bc.operator in ("<=", "<"):
                # Cold survival limit (e.g. parent <= -55 degC [218.15 K]; child rated only to -40 degC [233.15 K] violates!)
                warmest_child_base = max(c_bases)
                if warmest_child_base > p_base + eps:
                    findings.append(
                        Finding(
                            rule_id="MH-14",
                            severity="ERROR",
                            element=p_bc.qualified_name,
                            message=(
                                f"Vertical thermal/envelope conservation (`worst_case_min`) violated for "
                                f"parent '{parent_id}': worst-case child qualification ({warmest_child_base:g} K) "
                                f"exceeds parent envelope ({p_base:g} K / {p_bc.rhs_quantity.format_str()})."
                            ),
                            details={"law": law, "parent_req_id": parent_id},
                        )
                    )
            elif law == "worst_case_max" and p_bc.operator in (">=", ">"):
                lowest_child_base = min(c_bases)
                if lowest_child_base < p_base - eps:
                    findings.append(
                        Finding(
                            rule_id="MH-14",
                            severity="ERROR",
                            element=p_bc.qualified_name,
                            message=(
                                f"Vertical performance floor (`worst_case_max`) violated for parent '{parent_id}': "
                                f"child floor ({lowest_child_base:g}) is below parent requirement ({p_base:g})."
                            ),
                            details={"law": law, "parent_req_id": parent_id},
                        )
                    )
            elif law == "probabilistic_product" and p_bc.operator in (">=", ">"):
                prod_base = math.prod(c_bases)
                if prod_base < p_base - eps:
                    findings.append(
                        Finding(
                            rule_id="MH-14",
                            severity="ERROR",
                            element=p_bc.qualified_name,
                            message=(
                                f"Vertical series availability conservation (`probabilistic_product`) violated for "
                                f"parent '{parent_id}': child product ({prod_base * 100:.3f}%) is below "
                                f"parent target ({p_base * 100:.3f}%)."
                            ),
                            details={"law": law, "parent_req_id": parent_id},
                        )
                    )


def validate_loaded_model(
    loaded: LoadedModel,
    *,
    profile: ValidationProfile = "general",
    reqs_csv_path: str | Path | None = None,
    pack: GovernancePack | None = None,
) -> ValidationReport:
    """Run Layer 4 validation rules (`MH-01`..`MH-12`, or `MH-01`..`MH-14` when pack is active)."""
    findings: list[Finding] = []
    math_checks: list[dict[str, Any]] = []
    csv_rows = _load_reqs_rows(reqs_csv_path) if reqs_csv_path is not None else None
    include_pack_rules = (pack is not None) or _model_has_pack_constructs(loaded)
    active_rule_ids = EXTENDED_RULE_IDS if include_pack_rules else ALL_RULE_IDS

    # Stage 1: MH-01
    _check_mh01(loaded, findings)
    stage1_failed = any(f.rule_id == "MH-01" and f.severity == "ERROR" for f in findings)

    satisfied_qnames: set[str] = set()
    skipped_rules: set[str] = set()
    if stage1_failed:
        skipped_rules.update(rid for rid in active_rule_ids if rid != "MH-01")
    else:
        # Stage 2: MH-02
        _check_mh02(loaded, findings)

        # Stage 3: Semantic, Math & Domain Rules (MH-03..MH-14)
        _check_mh03(loaded, findings)
        _check_mh04(loaded, findings)
        satisfied_qnames = _check_mh05(loaded, findings)
        _check_mh06(loaded, satisfied_qnames, profile, findings, pack=pack)
        _check_mh07(loaded, findings)
        _check_mh08(loaded, findings)
        _check_mh09(loaded, findings)
        _check_mh10(loaded, findings, math_checks)
        _check_mh11(loaded, satisfied_qnames, csv_rows, findings, pack=pack)

        if profile == "strict":
            _check_mh12(loaded, csv_rows, findings)
        else:
            skipped_rules.add("MH-12")

        if include_pack_rules:
            _check_mh13(loaded, pack, findings)
            _check_mh14(loaded, pack, findings)

    fwd_pct, bwd_pct, untraced = _compute_traceability_metrics(loaded, satisfied_qnames)
    if include_pack_rules and profile == "strict" and untraced:
        findings.append(
            Finding(
                rule_id="MH-13",
                severity="WARNING",
                element=str(loaded.source_path.name),
                message=(
                    f"Reverse traceability ('gold-plating') advisory: {len(untraced)} architectural "
                    f"element(s) lack an explicit backward requirement link: {untraced[:5]}."
                ),
                details={"untraced_elements": untraced},
            )
        )

    summaries: list[RuleSummary] = []
    for rid in active_rule_ids:
        r_findings = [f for f in findings if f.rule_id == rid]
        errs = [f for f in r_findings if f.severity == "ERROR"]
        warns = [f for f in r_findings if f.severity == "WARNING"]
        if rid in skipped_rules:
            status: Literal["PASS", "FAIL", "WARN", "SKIPPED"] = "SKIPPED"
            notes = (
                "Skipped (Strict profile only)"
                if rid == "MH-12" and not stage1_failed
                else "Skipped due to Stage 1 syntax error"
            )
        elif errs:
            status = "FAIL"
            notes = errs[0].message
        elif warns:
            status = "WARN"
            notes = warns[0].message
        else:
            status = "PASS"
            notes = ""
            if rid == "MH-10" and math_checks:
                notes = f"{len(math_checks)} quantitative budget check(s) passed"
            elif rid == "MH-11":
                est = loaded.cameo_bundle_element_estimate or loaded.semantic_element_count
                notes = f"{loaded.semantic_element_count} semantic / {est} bundle est. elements (limit: 500)"
            elif rid == "MH-13":
                notes = f"Slot & multi-edge closure verified (reverse trace: {bwd_pct:.0f}%)"
            elif rid == "MH-14":
                notes = "Hierarchy tier ordering & vertical conservation verified"
        summaries.append(
            RuleSummary(
                rule_id=rid,
                name=RULE_DESCRIPTIONS[rid],
                status=status,
                error_count=len(errs),
                warning_count=len(warns),
                notes=notes,
            )
        )

    passed = not any(f.severity == "ERROR" for f in findings)
    return ValidationReport(
        model_path=str(loaded.source_path),
        profile=profile,
        passed=passed,
        target_packages=loaded.target_packages,
        semantic_element_count=loaded.semantic_element_count,
        named_element_count=loaded.named_element_count,
        total_ast_elements=loaded.total_ast_elements,
        findings=findings,
        rule_summaries=summaries,
        math_checks=math_checks,
        cameo_bundle_element_estimate=loaded.cameo_bundle_element_estimate or loaded.semantic_element_count,
        forward_coverage_pct=fwd_pct,
        backward_traceability_pct=bwd_pct,
        untraced_elements=untraced,
    )


def validate_model_file(
    model_path: str | Path,
    *,
    profile: ValidationProfile = "general",
    reqs_csv_path: str | Path | None = None,
    include_workspace_libraries: bool = True,
    pack: GovernancePack | None = None,
) -> ValidationReport:
    """Load `.sysml` inside a 16 MB worker thread, close session deterministically, and run Layer 4 rules."""
    extra_libs = list(pack.extra_library_files) if pack is not None else None
    with load_sysml_model(
        model_path,
        include_workspace_libraries=include_workspace_libraries,
        extra_library_files=extra_libs,
    ) as loaded:
        return validate_loaded_model(
            loaded,
            profile=profile,
            reqs_csv_path=reqs_csv_path,
            pack=pack,
        )
