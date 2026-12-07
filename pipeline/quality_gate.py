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
from typing import Sequence

from openpyxl import load_workbook

from core.schemas import QualityScreeningResult, RequirementRow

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
    r"\b\d+(?:\.\d+)?\s*(?:ms|s|us|ns|kg|g|mg|w|mw|kw|hz|khz|mhz|mbps|kbps|%)\b",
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


def detect_vague_terms(text: str) -> tuple[str, ...]:
    """Return all vague/unmeasurable terms found in requirement text."""
    found: list[str] = []
    for label, pattern in VAGUE_PATTERNS:
        if pattern.search(text):
            found.append(label)
    opt_match = UNBOUNDED_OPTIMIZE_RE.search(text)
    if opt_match and not NUMERIC_BOUND_RE.search(text):
        found.append(f"{opt_match.group(1).lower()} (unbounded)")
    return tuple(sorted(set(found)))


def screen_requirement(row: RequirementRow) -> QualityScreeningResult:
    """Deterministically screen one RequirementRow; returns PASS or QUARANTINE."""
    text = " ".join(row.text.strip().split())
    dal = row.dal.strip().upper()
    # Normalize verification method casing if matching IADT
    ver_raw = row.verification_method.strip()
    ver_norm = next((v for v in VALID_VERIFICATION_METHODS if v.lower() == ver_raw.lower()), ver_raw)
    owner = row.owner.strip()
    parent_id = row.parent_req_id.strip() if row.parent_req_id and row.parent_req_id.strip() else None

    missing_fields: list[str] = []
    reasons: list[str] = []

    if not row.req_id.strip():
        missing_fields.append("req_id")
        reasons.append("Missing required req_id.")
    if not text:
        missing_fields.append("text")
        reasons.append("Missing requirement text.")
    if not dal:
        missing_fields.append("dal")
        reasons.append("Missing required Design Assurance Level (DAL-A..DAL-E or QM).")
    elif dal not in VALID_DALS:
        missing_fields.append("dal")
        reasons.append(f"Invalid DAL '{dal}'; expected one of {sorted(VALID_DALS)}.")
    if not ver_norm:
        missing_fields.append("verification_method")
        reasons.append("Missing required IADT verification_method.")
    elif ver_norm not in VALID_VERIFICATION_METHODS:
        missing_fields.append("verification_method")
        reasons.append(
            f"Invalid verification_method '{ver_raw}'; expected one of {sorted(VALID_VERIFICATION_METHODS)}."
        )
    if not owner:
        missing_fields.append("owner")
        reasons.append("Missing responsible owner.")

    if text and not re.search(r"\bshall\b", text, re.IGNORECASE):
        missing_fields.append("shall_imperative")
        reasons.append("Requirement text lacks mandatory imperative keyword 'shall'.")

    vague_terms = detect_vague_terms(text)
    if vague_terms:
        reasons.append(
            f"Contains non-verifiable vague term(s): {', '.join(vague_terms)}. Replace with quantitative bounds."
        )

    ears = classify_ears_pattern(text) if text else "Unknown"
    is_compound = detect_compound_requirement(text) if text else False
    status = "QUARANTINE" if (missing_fields or vague_terms) else "PASS"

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
    )


def load_requirements_csv(path: str | Path) -> list[RequirementRow]:
    """Load requirements from a structured CSV file."""
    return load_requirements_csv_text(Path(path).read_text(encoding="utf-8"))


def load_requirements_csv_text(csv_text: str) -> list[RequirementRow]:
    """Load requirements from CSV text content."""
    rows: list[RequirementRow] = []
    reader = csv.DictReader(io.StringIO(csv_text))
    for raw in reader:
        cleaned = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items() if k}
        if not any(cleaned.values()):
            continue
        rows.append(
            RequirementRow(
                req_id=cleaned.get("req_id", ""),
                parent_req_id=cleaned.get("parent_req_id") or None,
                text=cleaned.get("text", ""),
                dal=cleaned.get("dal", ""),
                verification_method=cleaned.get("verification_method", ""),
                owner=cleaned.get("owner", ""),
            )
        )
    return rows


def load_requirements_excel(path: str | Path) -> list[RequirementRow]:
    """Load requirements from an Excel `.xlsx` worksheet."""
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
        rows.append(
            RequirementRow(
                req_id=row_map.get("req_id", ""),
                parent_req_id=row_map.get("parent_req_id") or None,
                text=row_map.get("text", ""),
                dal=row_map.get("dal", ""),
                verification_method=row_map.get("verification_method", ""),
                owner=row_map.get("owner", ""),
            )
        )
    return rows


def load_requirements_file(path: str | Path) -> list[RequirementRow]:
    """Load requirements from CSV or Excel based on file extension."""
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        return load_requirements_excel(p)
    return load_requirements_csv(p)


def screen_batch(
    rows: Sequence[RequirementRow],
) -> tuple[list[QualityScreeningResult], list[QualityScreeningResult]]:
    """Screen a batch of requirements and partition into `(passed, quarantined)`."""
    passed: list[QualityScreeningResult] = []
    quarantined: list[QualityScreeningResult] = []
    for row in rows:
        res = screen_requirement(row)
        if res.status == "PASS":
            passed.append(res)
        else:
            quarantined.append(res)
    return passed, quarantined
