"""ModelHarness v2 — Layer 4 Deterministic Validation Engine (MH-01 through MH-12).

Supports two profiles:
- `general`: Safe read-only Audit Mode on ANY hand-written CATIA Magic / Cameo `.sysml` export (MH-01..MH-11).
- `strict`: Build Mode & Governed Baselines (MH-01..MH-12 including @Provenance and CSV Suspect Link detection).
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from core.parser_adapter import (
    LoadedModel,
    PortInfo,
    compute_requirement_hash,
    load_sysml_model,
)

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


def _load_reqs_csv(reqs_csv_path: str | Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with Path(reqs_csv_path).open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            cleaned = {k.strip(): (v.strip() if v is not None else "") for k, v in row.items() if k}
            if cleaned.get("req_id"):
                rows.append(cleaned)
    return rows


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
    # 1. Check all directed FlowUsages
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

    # 2. Check peer ConnectionUsages (`connect a.p to b.q`)
    for conn in loaded.connections:
        if conn.kind != "connection":
            continue
        # Peer connections connect two sub-parts (chain length >= 2 on both sides)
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

        # Check declared flow payload compatibility against both source and target item types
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

        # Check direct source-to-target item type compatibility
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
) -> None:
    """MH-06: V-Model Verification Closure (`verify` / IADT)."""
    verifies_by_req: dict[str, list[Any]] = defaultdict(list)
    for v in loaded.verifies:
        verifies_by_req[v.requirement_qname].append(v)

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

        # Validate IADT method when specified (and require it in strict mode)
        valid_method_found = False
        invalid_method_found = False
        for v in vlist:
            if v.method is None:
                if profile == "general":
                    valid_method_found = True
            elif v.method in VALID_IADT_METHODS:
                valid_method_found = True
            else:
                invalid_method_found = True
                findings.append(
                    Finding(
                        rule_id="MH-06",
                        severity="ERROR",
                        element=v.verifier_qname,
                        message=(
                            f"Invalid verification method '{v.method}' on '{v.verifier_qname}' for "
                            f"requirement '{req.req_id}'; must be one of {sorted(VALID_IADT_METHODS)}."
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
                        f"@VerificationSpec IADT method ({sorted(VALID_IADT_METHODS)})."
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
    """Ensure an external actor only connects/flows to an SoI boundary port, never directly to an internal sub-part."""
    if not other_chain:
        return
    first_part = loaded.part_by_qname.get(other_chain[0])
    if first_part is None:
        return
    if first_part.is_external:
        return  # External-to-external is outside SoI

    # Case A: Chain starts at SoI (`[soi, boundaryPort]` OK; `[soi, internalPart, port]` VIOLATION!)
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

    # Case B: External actor wired directly to a non-SoI internal part (e.g. an LRU directly inside context or SoI)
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
                "connection",
                conn.name or conn.qualified_name,
                conn.source_chain,
                conn.target_chain,
                loaded,
                findings,
            )
        elif dst_ext and not src_ext:
            _check_boundary_crossing(
                "connection",
                conn.name or conn.qualified_name,
                conn.target_chain,
                conn.source_chain,
                loaded,
                findings,
            )

    for fl in loaded.flows:
        src_ext = _is_external_endpoint(fl.source_chain, loaded)
        dst_ext = _is_external_endpoint(fl.target_chain, loaded)
        if src_ext and not dst_ext:
            _check_boundary_crossing(
                "flow",
                fl.name or fl.qualified_name,
                fl.source_chain,
                fl.target_chain,
                loaded,
                findings,
            )
        elif dst_ext and not src_ext:
            _check_boundary_crossing(
                "flow",
                fl.name or fl.qualified_name,
                fl.target_chain,
                fl.source_chain,
                loaded,
                findings,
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
            continue  # Explicitly exempt DAL-C, DAL-D, DAL-E, QM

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

    # Physical switch topology & switch-disjoint path verification (closes zero-switch & series-switch bypasses)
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

        # 1. Must traverse at least 2 distinct physical switches (catches BOTH zero-switch and single-switch SPOFs)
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

        # 2. Declared switchA/switchB in @FlowAssurance must actually exist in physical topology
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

        # 3. Graph-theoretic switch-disjoint path check (catches series chains like src -> acsA -> acsB -> dst)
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
    """MH-10: Quantitative Budget Rollup (Unit-Aware Numeric Evaluation)."""
    for bc in loaded.bound_constraints:
        traced = bc.metadata.get("TracedTo", {})
        entry: dict[str, Any] = {
            "constraint": bc.name,
            "owner": bc.owner_qname,
            "operator": bc.operator or "?",
            "expression": f"{bc.lhs_expr} {bc.operator or '?'} {bc.rhs_expr}".strip(),
            "actual": bc.lhs_quantity.format_str() if bc.lhs_quantity else None,
            "limit": bc.rhs_quantity.format_str() if bc.rhs_quantity else None,
            "margin": bc.margin.format_str() if bc.margin else None,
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


def _check_mh11(
    loaded: LoadedModel,
    satisfied_qnames: set[str],
    csv_rows: list[dict[str, str]] | None,
    findings: list[Finding],
) -> None:
    """MH-11: Derivation & Scale Hygiene (Orphans, Uncovered Parents, Cameo 500-Element Cap)."""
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

    has_sys_parents = any(r.req_id.upper().startswith("SYS-") for r in loaded.requirements)

    for req in loaded.requirements:
        expected_parent_id = req.declared_parent_id or csv_parent_map.get(req.req_id)
        actual_parents = parents_of.get(req.qualified_name, set())

        # Orphan child checks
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
        elif has_sys_parents and req.req_id.upper().startswith("REQ-") and not actual_parents:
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

        # Uncovered parent check
        if req.req_id.upper().startswith("SYS-"):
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

    # Cameo Community Edition 500-element scale hygiene
    count = loaded.semantic_element_count
    if count > 500:
        findings.append(
            Finding(
                rule_id="MH-11",
                severity="ERROR",
                element=str(loaded.source_path.name),
                message=(
                    f"Model semantic element count ({count}) exceeds CATIA Magic Community Edition "
                    f"hard cap of 500 elements."
                ),
                details={"semantic_element_count": count, "limit": 500},
            )
        )
    elif count > 400:
        findings.append(
            Finding(
                rule_id="MH-11",
                severity="WARNING",
                element=str(loaded.source_path.name),
                message=(
                    f"Model semantic element count ({count}) exceeds 400-element Cameo Community safety buffer "
                    f"(500-element hard cap)."
                ),
                details={"semantic_element_count": count, "buffer": 400, "limit": 500},
            )
        )


def _check_mh12(
    loaded: LoadedModel,
    csv_rows: list[dict[str, str]] | None,
    findings: list[Finding],
) -> None:
    """MH-12 (Strict Profile): @Provenance Completeness & CSV source_text_hash Suspect Link Detection."""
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

    # Suspect Link detection against updated requirements CSV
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
                            f"Requirement '{csv_req_id}' present in requirements CSV is missing from the SysML model."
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
                            f"(model source_text_hash={actual_hash[:12]}... != current CSV hash={expected_hash[:12]}...)."
                        ),
                        details={
                            "req_id": csv_req_id,
                            "suspect": True,
                            "model_hash": actual_hash,
                            "csv_hash": expected_hash,
                        },
                    )
                )


def validate_loaded_model(
    loaded: LoadedModel,
    *,
    profile: ValidationProfile = "general",
    reqs_csv_path: str | Path | None = None,
) -> ValidationReport:
    """Run Layer 4 validation rules (MH-01..MH-12) on a LoadedModel."""
    findings: list[Finding] = []
    math_checks: list[dict[str, Any]] = []
    csv_rows = _load_reqs_csv(reqs_csv_path) if reqs_csv_path is not None else None

    # Stage 1: MH-01
    _check_mh01(loaded, findings)
    stage1_failed = any(f.rule_id == "MH-01" and f.severity == "ERROR" for f in findings)

    skipped_rules: set[str] = set()
    if stage1_failed:
        skipped_rules.update(f"MH-{i:02d}" for i in range(2, 13))
    else:
        # Stage 2: MH-02
        _check_mh02(loaded, findings)

        # Stage 3: Semantic, Math & Aerospace Rules (MH-03..MH-11)
        _check_mh03(loaded, findings)
        _check_mh04(loaded, findings)
        satisfied_qnames = _check_mh05(loaded, findings)
        _check_mh06(loaded, satisfied_qnames, profile, findings)
        _check_mh07(loaded, findings)
        _check_mh08(loaded, findings)
        _check_mh09(loaded, findings)
        _check_mh10(loaded, findings, math_checks)
        _check_mh11(loaded, satisfied_qnames, csv_rows, findings)

        if profile == "strict":
            _check_mh12(loaded, csv_rows, findings)
        else:
            skipped_rules.add("MH-12")

    # Build per-rule summaries
    summaries: list[RuleSummary] = []
    for rid in ALL_RULE_IDS:
        r_findings = [f for f in findings if f.rule_id == rid]
        errs = [f for f in r_findings if f.severity == "ERROR"]
        warns = [f for f in r_findings if f.severity == "WARNING"]
        if rid in skipped_rules:
            status: Literal["PASS", "FAIL", "WARN", "SKIPPED"] = "SKIPPED"
            notes = "Skipped (Strict profile only)" if rid == "MH-12" and not stage1_failed else "Skipped due to Stage 1 syntax error"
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
                notes = f"{loaded.semantic_element_count} semantic elements (limit: 500)"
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
    )


def validate_model_file(
    model_path: str | Path,
    *,
    profile: ValidationProfile = "general",
    reqs_csv_path: str | Path | None = None,
    include_workspace_libraries: bool = True,
) -> ValidationReport:
    """Convenience entry point: load `.sysml` via 3-stage adapter and run MH-01..MH-12."""
    loaded = load_sysml_model(
        model_path,
        include_workspace_libraries=include_workspace_libraries,
    )
    return validate_loaded_model(loaded, profile=profile, reqs_csv_path=reqs_csv_path)
