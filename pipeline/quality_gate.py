"""ModelHarness v2 — Layer 0 Deterministic Requirements Quality Screening Gate.

Pure Python (ZERO LLMs):
- Ingests structured CSV/Excel (`req_id, parent_req_id, text, dal, verification_method, owner`)
  or single-requirement text for interactive demos.
- Classifies EARS pattern, detects compound multi-claim clauses, validates required SE fields
  (DAL and IADT verification method), and catches vague/non-verifiable language.
- Routes defective rows directly to the Quarantine Queue so they never enter Layer 1.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Sequence

from openpyxl import load_workbook

from core.schemas import QualityScreeningResult, RequirementRow
from pipeline.reqif_loader import load_requirements_reqif

if TYPE_CHECKING:
    from core.pack_loader import GovernancePack

VALID_DALS = frozenset({"DAL-A", "DAL-B", "DAL-C", "DAL-D", "DAL-E", "QM"})
VALID_VERIFICATION_METHODS = frozenset({"Inspection", "Analysis", "Demonstration", "Test"})

# Non-verifiable / ambiguous terms that disqualify requirements from deterministic compilation
VAGUE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("quickly", re.compile(r"\bquickly\b", re.IGNORECASE)),
    ("safely", re.compile(r"\bsafely\b", re.IGNORECASE)),
    ("adequate", re.compile(r"\badequate(?:ly)?\b", re.IGNORECASE)),
    ("efficiently", re.compile(r"\befficient(?:ly)?\b", re.IGNORECASE)),
    ("user-friendly", re.compile(r"\buser[- ]friendly\b", re.IGNORECASE)),
    ("fast", re.compile(r"\bfast\b", re.IGNORECASE)),
    ("reliable", re.compile(r"\breliabl[ey]\b", re.IGNORECASE)),
    ("robust", re.compile(r"\brobust(?:ly)?\b", re.IGNORECASE)),
    ("seamlessly", re.compile(r"\bseamless(?:ly)?\b", re.IGNORECASE)),
    ("properly", re.compile(r"\bproperly\b", re.IGNORECASE)),
    ("timely", re.compile(r"\btimely\b", re.IGNORECASE)),
    ("reasonable", re.compile(r"\breasonabl[ey]\b", re.IGNORECASE)),
    ("as soon as possible", re.compile(r"\bas\s+soon\s+as\s+possible\b", re.IGNORECASE)),
    ("appropriate", re.compile(r"\bappropriate(?:ly)?\b", re.IGNORECASE)),
)

UNBOUNDED_OPTIMIZE_RE = re.compile(r"\b(minimize|maximize|optimize)\b", re.IGNORECASE)
NUMERIC_BOUND_RE = re.compile(
    r"(?:[-+]?\b\d+(?:\.\d+)?)\s*(?:ms|s|us|ns|min|h|hour|hours|d|day|days|kg|g|mg|lb|w|mw|kw|hz|khz|mhz|ghz|gbps|mbps|kbps|bps|mb/s|%|pct|degc|°c|k)\b",
    re.IGNORECASE,
)


def classify_ears_pattern(text: str) -> str:
    """Classify a requirement sentence into its INCOSE / EARS pattern."""
    lower = text.strip().lower()
    has_when = bool(re.search(r"\bwhen\b", lower))
    has_while = bool(re.search(r"\bwhile\b", lower))
    has_where = bool(re.search(r"\bwhere\b", lower))
    has_if = bool(re.search(r"\bif\b", lower))

    triggers = sum([has_when, has_while, has_where, has_if])
    if triggers >= 2:
        return "Complex"
    if has_when:
        return "Event-Driven"
    if has_while:
        return "State-Driven"
    if has_where:
        return "Optional"
    if has_if:
        return "Unwanted"
    return "Ubiquitous"


def detect_compound_requirement(text: str) -> bool:
    """Detect whether a requirement contains multiple linked behavioral/interface/constraint claims."""
    lower = text.lower()
    signals = 0
    if re.search(r"\b(when|while|if)\b", lower):
        signals += 1
    if re.search(r"\b(transmit|send|acquire|receive|route|forward|notify|distribute)\b", lower):
        signals += 1
    if NUMERIC_BOUND_RE.search(text) or re.search(r"\b(within|not exceed|less than|at most|<=)\b", lower):
        signals += 1
    if re.search(r"\b(house|host|contain|execute|monitor|detect|isolate)\b", lower):
        signals += 1
    if re.search(r"\b(dual[- ]redundant|channel\s*a|channel\s*b|redundant)\b", lower):
        signals += 1
    return signals >= 2


def detect_vague_terms(text: str, extra_terms: Sequence[str] = ()) -> tuple[str, ...]:
    """Return all vague/unmeasurable terms found in requirement text."""
    found: list[str] = []
    for label, pattern in VAGUE_PATTERNS:
        if pattern.search(text):
            found.append(label)
    for term in extra_terms:
        clean_term = term.strip()
        if clean_term and re.search(rf"\b{re.escape(clean_term)}\b", text, re.IGNORECASE):
            found.append(clean_term.lower())
    opt_match = UNBOUNDED_OPTIMIZE_RE.search(text)
    if opt_match and not NUMERIC_BOUND_RE.search(text):
        found.append(f"{opt_match.group(1).lower()} (unbounded)")
    return tuple(sorted(set(found)))


def _infer_pack_category(row: RequirementRow, text: str, pack: GovernancePack) -> str:
    cat_map = pack.category_by_id
    if row.category.strip() in cat_map:
        return row.category.strip()
    sec = row.doc_section.strip()
    if sec:
        for cat in pack.categories:
            if any(sec.startswith(pref) for pref in cat.section_prefixes):
                return cat.category_id
    lower_text = text.lower()
    best_cat = pack.default_category
    best_hits = 0
    for cat in pack.categories:
        hits = sum(1 for cue in cat.keyword_cues if cue.lower() in lower_text)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat.category_id
    return best_cat


def _detect_pack_slots(row: RequirementRow, text: str, pack: GovernancePack) -> tuple[str, ...]:
    populated: list[str] = []
    for slot in pack.slots:
        if slot.universal_role == "rationale" and row.rationale_note.strip():
            populated.append(slot.slot_id)
            continue
        matched = any(re.search(pat, text, re.IGNORECASE) for pat in slot.cue_patterns)
        if matched:
            populated.append(slot.slot_id)
    return tuple(populated)


def screen_requirement(
    row: RequirementRow,
    *,
    pack: GovernancePack | None = None,
    slot_profile: Literal["standard", "strict"] = "standard",
) -> QualityScreeningResult:
    """Deterministically screen one RequirementRow; returns PASS or QUARANTINE."""
    text = " ".join(row.text.strip().split())
    allowed_dals = set(pack.assurance_levels) if pack is not None else set(VALID_DALS)
    allowed_vers = set(pack.verification_methods) if pack is not None else set(VALID_VERIFICATION_METHODS)

    dal_raw = row.dal.strip()
    dal = next((d for d in allowed_dals if d.lower() == dal_raw.lower()), dal_raw.upper())
    ver_raw = row.verification_method.strip()
    ver_norm = next((v for v in allowed_vers if v.lower() == ver_raw.lower()), ver_raw)
    owner = row.owner.strip()
    parent_id = row.parent_req_id.strip() if row.parent_req_id and row.parent_req_id.strip() else None

    missing_fields: list[str] = []
    reasons: list[str] = []
    remediation_hints: list[str] = []
    advisories: list[str] = []

    if not row.req_id.strip():
        missing_fields.append("req_id")
        reasons.append("Missing required req_id.")
        remediation_hints.append("Assign a unique requirement identifier (e.g., L2-CCS-001).")
    if not text:
        missing_fields.append("text")
        reasons.append("Missing requirement text.")
        remediation_hints.append("Provide a verifiable 'shall' statement.")
    if not dal:
        missing_fields.append("dal")
        reasons.append(f"Missing required assurance level ({sorted(allowed_dals)}).")
        remediation_hints.append(f"Select an assurance level from {', '.join(sorted(allowed_dals))}.")
    elif dal not in allowed_dals:
        missing_fields.append("dal")
        reasons.append(f"Invalid DAL/assurance '{dal}'; expected one of {sorted(allowed_dals)}.")
    if not ver_norm:
        missing_fields.append("verification_method")
        reasons.append("Missing required verification_method.")
        remediation_hints.append(f"Select a V&V method ({', '.join(sorted(allowed_vers))}).")
    elif ver_norm not in allowed_vers:
        missing_fields.append("verification_method")
        reasons.append(
            f"Invalid verification_method '{ver_raw}'; expected one of {sorted(allowed_vers)}."
        )
    if not owner:
        missing_fields.append("owner")
        reasons.append("Missing responsible owner.")
        remediation_hints.append("Assign an owning subsystem or engineering team.")

    if text and not re.search(r"\bshall\b", text, re.IGNORECASE):
        missing_fields.append("shall_imperative")
        reasons.append("Requirement text lacks mandatory imperative keyword 'shall'.")
        remediation_hints.append("Rewrite using active mandatory voice: 'The <Actor> shall <Action>...'.")

    extra_vague = pack.vague_terms if pack is not None else ()
    vague_terms = detect_vague_terms(text, extra_terms=extra_vague)
    if vague_terms:
        reasons.append(
            f"Contains non-verifiable vague term(s): {', '.join(vague_terms)}. Replace with quantitative bounds."
        )
        remediation_hints.append(
            f"Replace subjective terms ({', '.join(vague_terms)}) with measurable thresholds and explicit units."
        )

    inferred_category = ""
    spec_level = row.spec_level.strip()
    populated_slots: tuple[str, ...] = ()
    missing_slots_list: list[str] = []

    if pack is not None and text:
        inferred_category = _infer_pack_category(row, text, pack)
        resolved_lvl = pack.hierarchy.resolve_level(row.req_id, spec_level)
        if resolved_lvl:
            spec_level = resolved_lvl
        populated_slots = _detect_pack_slots(row, text, pack)
        pop_set = set(populated_slots)
        cat_rule = pack.category_by_id.get(inferred_category)

        if cat_rule is not None:
            for req_slot in cat_rule.required_slots:
                if req_slot not in pop_set:
                    missing_slots_list.append(req_slot)
                    slot_label = pack.slot_by_id[req_slot].label if req_slot in pack.slot_by_id else req_slot
                    remediation_hints.append(
                        f"Add mandatory '{slot_label}' ({req_slot}) for category '{cat_rule.label}'."
                    )

            # Co-required all-or-none slot triad evaluation
            for grp in cat_rule.co_required_groups:
                present_in_grp = [s for s in grp if s in pop_set]
                if 0 < len(present_in_grp) < len(grp):
                    missing_peers = [s for s in grp if s not in pop_set]
                    for mp in missing_peers:
                        if mp not in missing_slots_list:
                            missing_slots_list.append(mp)
                    remediation_hints.append(
                        f"Incomplete trigger triad {list(grp)}: present {present_in_grp}, missing {missing_peers}."
                    )
                    if slot_profile == "strict":
                        reasons.append(
                            f"Co-required slot triad violation in '{cat_rule.category_id}': "
                            f"present {present_in_grp} requires {missing_peers}."
                        )

            # Forbidden slot check
            violated_forbidden = [s for s in cat_rule.forbidden_slots if s in pop_set]
            if violated_forbidden and slot_profile == "strict":
                reasons.append(
                    f"Category '{cat_rule.category_id}' contains forbidden slot(s): {violated_forbidden}."
                )
                remediation_hints.append(
                    f"Split mixed-concern clause(s) {violated_forbidden} into a dedicated requirement."
                )

            if cat_rule.requires_measurable_bound and not NUMERIC_BOUND_RE.search(text):
                if "measurable_unit_bound" not in missing_slots_list:
                    missing_slots_list.append("measurable_unit_bound")
                remediation_hints.append(
                    "Specify an explicit numeric threshold with engineering units (e.g., '<= 50 ms', '-55 degC', '99.5%')."
                )
                if slot_profile == "strict":
                    reasons.append(
                        f"Category '{cat_rule.category_id}' requires an explicit unit-bearing numeric bound."
                    )

            if slot_profile == "strict" and missing_slots_list:
                reasons.append(
                    f"Missing mandatory anatomy slot(s) for '{cat_rule.category_id}': {missing_slots_list}."
                )

        # Assurance-vs-Verification rigor advisories (`SE-6`)
        for rigor in pack.rigor_rules:
            if (
                (not rigor.assurance_levels or dal in rigor.assurance_levels)
                and (not rigor.categories or inferred_category in rigor.categories)
                and ver_norm in rigor.discouraged_methods
            ):
                msg = rigor.advisory_message or (
                    f"Assurance rigor advisory: {dal} '{inferred_category}' requirement uses '{ver_norm}'; "
                    f"prefer {', '.join(rigor.recommended_methods)}."
                )
                advisories.append(msg)

    ears = classify_ears_pattern(text) if text else "Unknown"
    is_compound = detect_compound_requirement(text) if text else False
    strict_slot_fail = slot_profile == "strict" and bool(reasons)
    status: Literal["PASS", "QUARANTINE"] = (
        "QUARANTINE" if (missing_fields or vague_terms or strict_slot_fail) else "PASS"
    )

    return QualityScreeningResult(
        req_id=row.req_id.strip(),
        parent_req_id=parent_id,
        raw_text=text,
        dal=dal,
        verification_method=ver_norm,
        owner=owner,
        ears_pattern=ears,
        is_compound=is_compound,
        missing_fields=tuple(missing_fields),
        vague_terms=vague_terms,
        quarantine_reasons=tuple(reasons),
        status=status,
        inferred_category=inferred_category,
        spec_level=spec_level,
        populated_slots=populated_slots,
        missing_slots=tuple(missing_slots_list),
        remediation_hints=tuple(dict.fromkeys(remediation_hints)),
        advisories=tuple(dict.fromkeys(advisories)),
    )


COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "req_id": ("req_id", "id", "requirement_id", "req id", "object identifier", "foreign id", "reqif.foreignid", "identifier"),
    "parent_req_id": ("parent_req_id", "parent_id", "parent", "parent req", "parent id", "derived_from", "derived from", "traces_to", "trace_to"),
    "text": ("text", "requirement", "requirement_text", "requirement text", "specification", "specification text", "description", "statement", "object text", "reqif.text"),
    "dal": ("dal", "assurance", "assurance_level", "assurance level", "safety_level", "safety level", "criticality", "asil", "sil"),
    "verification_method": ("verification_method", "verification method", "verification", "verify", "v&v", "v&v_method", "v&v method", "iadt", "method"),
    "owner": ("owner", "team", "subsystem", "discipline", "responsible", "assigned_to", "assignee"),
    "category": ("category", "type", "req_type", "requirement_type", "requirement type"),
    "spec_level": ("spec_level", "spec level", "level", "tier", "spec_tier", "spec tier", "hierarchy_level"),
    "doc_section": ("doc_section", "section", "chapter", "paragraph"),
    "rationale_note": ("rationale_note", "rationale", "justification", "notes", "comment"),
}


def detect_column_mapping(headers: Sequence[str]) -> dict[str, str]:
    """Map real-world DOORS/Polarion/Excel column headers to canonical ModelHarness field names."""
    norm_to_orig = {h.strip().lower(): h.strip() for h in headers if h and h.strip()}
    mapping: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in norm_to_orig:
                mapping[canonical] = norm_to_orig[alias]
                break
    return mapping


def _extract_canonical_field(cleaned: dict[str, str], canonical: str) -> str:
    for alias in COLUMN_ALIASES.get(canonical, (canonical,)):
        val = cleaned.get(alias)
        if val:
            return val
    return ""


def _row_from_cleaned_map(cleaned: dict[str, str]) -> RequirementRow:
    return RequirementRow(
        req_id=_extract_canonical_field(cleaned, "req_id"),
        parent_req_id=_extract_canonical_field(cleaned, "parent_req_id") or None,
        text=_extract_canonical_field(cleaned, "text"),
        dal=_extract_canonical_field(cleaned, "dal"),
        verification_method=_extract_canonical_field(cleaned, "verification_method"),
        owner=_extract_canonical_field(cleaned, "owner"),
        category=_extract_canonical_field(cleaned, "category"),
        spec_level=_extract_canonical_field(cleaned, "spec_level"),
        doc_section=_extract_canonical_field(cleaned, "doc_section"),
        rationale_note=_extract_canonical_field(cleaned, "rationale_note"),
    )


def load_requirements_csv(path: str | Path) -> list[RequirementRow]:
    """Load requirements from a structured CSV file."""
    return load_requirements_csv_text(Path(path).read_text(encoding="utf-8"))


def load_requirements_csv_text(csv_text: str) -> list[RequirementRow]:
    """Load requirements from CSV text content (supporting standard & DOORS/Polarion header aliases)."""
    rows: list[RequirementRow] = []
    reader = csv.DictReader(io.StringIO(csv_text))
    for raw in reader:
        cleaned = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items() if k}
        if not any(cleaned.values()):
            continue
        rows.append(_row_from_cleaned_map(cleaned))
    return rows


def load_requirements_excel(path: str | Path) -> list[RequirementRow]:
    """Load requirements from an Excel `.xlsx` worksheet (supporting standard & DOORS/Polarion header aliases)."""
    wb = load_workbook(Path(path), read_only=True, data_only=True)
    ws = wb.active
    raw_rows = list(ws.iter_rows(values_only=True))
    if not raw_rows:
        return []
    headers = [str(h or "").strip().lower() for h in raw_rows[0]]
    rows: list[RequirementRow] = []
    for values in raw_rows[1:]:
        row_map = {headers[i]: ("" if values[i] is None else str(values[i]).strip()) for i in range(min(len(headers), len(values)))}
        if not any(row_map.values()):
            continue
        rows.append(_row_from_cleaned_map(row_map))
    return rows


def load_requirements_file(path: str | Path) -> list[RequirementRow]:
    """Load requirements from CSV, Excel (`.xlsx`), or OMG ReqIF (`.reqif` / `.reqifz`)."""
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix in (".reqif", ".reqifz"):
        return load_requirements_reqif(p)
    if suffix in (".xlsx", ".xlsm"):
        return load_requirements_excel(p)
    return load_requirements_csv(p)


def screen_batch(
    rows: Sequence[RequirementRow],
    *,
    pack: GovernancePack | None = None,
    slot_profile: Literal["standard", "strict"] = "standard",
) -> tuple[list[QualityScreeningResult], list[QualityScreeningResult]]:
    """Screen a batch of requirements and partition into `(passed, quarantined)`."""
    passed: list[QualityScreeningResult] = []
    quarantined: list[QualityScreeningResult] = []
    for row in rows:
        res = screen_requirement(row, pack=pack, slot_profile=slot_profile)
        if res.status == "PASS":
            passed.append(res)
        else:
            quarantined.append(res)
    return passed, quarantined
