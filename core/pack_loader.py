"""ModelHarness v2.1 — Declarative Governance Pack Registry & Loader (`V-L3` Pack ICD).

Isolates all domain, standard, syntax-slot, hierarchy, conservation, dictionary,
profile-stereotype, and JDM rule policy inside swappable YAML packs (`packs/<pack_id>/`).
Zero proprietary or single-standard literals live in Python code (`MH-SYS-01`, `SA-2`).
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKS_ROOT = REPO_ROOT / "packs"
WORKSPACE_LIBRARIES_DIR = REPO_ROOT / "libraries"

PACK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

UniversalSlotRole = Literal[
    "actor_subject",
    "action_capability",
    "output_channel",
    "input_channel",
    "stimulus_trigger",
    "scope_mode",
    "measurable_bound",
    "rationale",
]

ConservationLaw = Literal[
    "additive",
    "worst_case_max",
    "worst_case_min",
    "probabilistic_product",
]

ProjectionMode = Literal[
    "vanilla",
    "metadata_tags",
    "semantic_dsl",
]

PACK_FROZEN_CONFIG = ConfigDict(extra="forbid", frozen=True)


class PackValidationError(ValueError):
    """Raised when a pack ID, directory, or YAML manifest violates GovernancePack contracts."""


def validate_pack_id(pack_id: str) -> str:
    """Validate `pack_id` against strict slug regex to prevent path traversal (`SA-2`)."""
    candidate = pack_id.strip()
    if not PACK_ID_RE.match(candidate):
        raise PackValidationError(
            f"Invalid pack_id {pack_id!r}: must match ^[a-z0-9][a-z0-9_-]{{0,63}}$ (no path separators or '..')."
        )
    return candidate


def compute_pack_sha256(pack_dir: Path) -> str:
    """Compute canonical SHA-256 across all sorted files in `pack_dir` (LF-normalized for text)."""
    root = pack_dir.resolve()
    if not root.is_dir():
        raise PackValidationError(f"Pack directory does not exist: {root}")

    text_suffixes = {".yaml", ".yml", ".sysml", ".json", ".md", ".txt", ".csv"}
    hasher = hashlib.sha256()

    all_files = sorted(
        (p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts),
        key=lambda p: p.relative_to(root).as_posix(),
    )
    if not all_files:
        raise PackValidationError(f"Pack directory is empty: {root}")

    for file_path in all_files:
        rel_posix = file_path.relative_to(root).as_posix()
        raw = file_path.read_bytes()
        if file_path.suffix.lower() in text_suffixes:
            raw = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        hasher.update(rel_posix.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(raw)
        hasher.update(b"\x00")

    return hasher.hexdigest()


class SlotSpec(BaseModel):
    """Maps a pack-defined requirement anatomy slot to one of 8 universal semantic roles."""

    model_config = PACK_FROZEN_CONFIG

    slot_id: str
    label: str
    universal_role: UniversalSlotRole
    description: str = ""
    cue_patterns: tuple[str, ...] = ()


class AssuranceRigorRule(BaseModel):
    """Optional assurance-vs-verification rigor advisory rule (`SE-6`)."""

    model_config = PACK_FROZEN_CONFIG

    assurance_levels: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    discouraged_methods: tuple[str, ...] = ()
    recommended_methods: tuple[str, ...] = ()
    advisory_message: str = ""


class CategoryRuleSpec(BaseModel):
    """Declarative slot matrix, co-required triads, and required semantic edges for a requirement category."""

    model_config = PACK_FROZEN_CONFIG

    category_id: str
    label: str
    description: str = ""
    required_slots: tuple[str, ...] = ()
    optional_slots: tuple[str, ...] = ()
    co_required_groups: tuple[tuple[str, ...], ...] = ()
    forbidden_slots: tuple[str, ...] = ()
    requires_state: bool = False
    requires_measurable_bound: bool = False
    required_edges: tuple[str, ...] = ("satisfy", "verify")
    section_prefixes: tuple[str, ...] = ()
    keyword_cues: tuple[str, ...] = ()


class HierarchySpec(BaseModel):
    """Ordered specification decomposition tiers and vertical budget conservation laws (`MH-14`)."""

    model_config = PACK_FROZEN_CONFIG

    levels: tuple[str, ...] = ("System", "Subsystem", "Component", "Software")
    level_prefixes: dict[str, str] = Field(default_factory=dict)
    conservation_laws: dict[str, ConservationLaw] = Field(default_factory=dict)

    def resolve_level(self, req_id: str, explicit_level: str = "") -> str | None:
        if explicit_level and explicit_level in self.levels:
            return explicit_level
        upper_id = req_id.strip().upper()
        for prefix, lvl in sorted(self.level_prefixes.items(), key=lambda kv: -len(kv[0])):
            if upper_id.startswith(prefix.upper()):
                return lvl
        return None

    def level_index(self, level_name: str | None) -> int | None:
        if level_name is None or level_name not in self.levels:
            return None
        return self.levels.index(level_name)


class MetricTypeSpec(BaseModel):
    """Declarative quantitative metric mapping to SysML v2 types, part attributes, and units."""

    model_config = PACK_FROZEN_CONFIG

    metric_id: str
    dimension: str
    sysml_value_type: str
    part_attribute: str
    default_unit: str


class TechnicalGateSpec(BaseModel):
    """Standard ISO/IEC/IEEE 15288 & INCOSE Systems Engineering Technical Review Gate descriptor."""

    model_config = PACK_FROZEN_CONFIG

    gate_code: str
    full_name: str
    vee_position: Literal["left_vee", "vee_apex", "right_vee"]
    purpose: str


STANDARD_SE_GATES: tuple[TechnicalGateSpec, ...] = (
    TechnicalGateSpec(
        gate_code="SRR",
        full_name="System Requirements Review (SRR)",
        vee_position="left_vee",
        purpose="Specification quality, requirement anatomy completeness, and parent-child decomposition readiness.",
    ),
    TechnicalGateSpec(
        gate_code="SFR / PDR",
        full_name="System Functional & Preliminary Design Review (SFR / PDR)",
        vee_position="left_vee",
        purpose="Logical/physical architecture allocation, interface conjugation review, and CCB baseline freeze.",
    ),
    TechnicalGateSpec(
        gate_code="CDR",
        full_name="Critical Design & Synthesis Review (CDR)",
        vee_position="vee_apex",
        purpose="Deterministic SysML v2 baseline compilation, repeatability verification, and Cameo merge integrity.",
    ),
    TechnicalGateSpec(
        gate_code="TRR / SVR",
        full_name="Test Readiness & System Verification Review (TRR / SVR)",
        vee_position="right_vee",
        purpose="Formal design-rule verification, margin conservation rollups, blast-radius regression, and V-Model closure.",
    ),
)


class OntologyProfileSpec(BaseModel):
    """Pluggable view projection (`vanilla` | `metadata_tags` | `semantic_dsl`) & base library bindings."""

    model_config = PACK_FROZEN_CONFIG

    projection_mode: ProjectionMode = "vanilla"
    concept_tags: dict[str, str] = Field(default_factory=dict)
    semantic_keywords: dict[str, str] = Field(default_factory=dict)
    library_packages: tuple[str, ...] = ("AvionicsLibrary", "TraceabilityLibrary")
    default_item_supertype: str | None = "ARINC664Frame"
    default_port_supertype: str | None = "ARINC664Port"
    default_internal_part_type: str = "LRU"
    default_soi_type: str = "SystemOfInterest"
    default_external_type: str = "ExternalActor"
    switch_types: tuple[str, ...] = ("ACS", "ARS")


class GovernancePack(BaseModel):
    """Complete, immutable, SHA-256-fingerprinted Governance Pack loaded from `packs/<pack_id>/`."""

    model_config = PACK_FROZEN_CONFIG

    pack_id: str
    name: str
    version: str = "1.0.0"
    description: str = ""
    pack_dir: str
    pack_sha256: str
    assurance_levels: tuple[str, ...] = ("DAL-A", "DAL-B", "DAL-C", "DAL-D", "DAL-E", "QM")
    critical_assurance_levels: tuple[str, ...] = ("DAL-A", "DAL-B")
    verification_methods: tuple[str, ...] = ("Inspection", "Analysis", "Demonstration", "Test")
    vague_terms: tuple[str, ...] = ()
    rigor_rules: tuple[AssuranceRigorRule, ...] = ()
    slots: tuple[SlotSpec, ...] = ()
    categories: tuple[CategoryRuleSpec, ...] = ()
    default_category: str = ""
    hierarchy: HierarchySpec = Field(default_factory=HierarchySpec)
    metrics: tuple[MetricTypeSpec, ...] = ()
    ontology: OntologyProfileSpec = Field(default_factory=OntologyProfileSpec)
    review_gates: tuple[TechnicalGateSpec, ...] = STANDARD_SE_GATES

    @property
    def root_path(self) -> Path:
        return Path(self.pack_dir)

    @property
    def glossary_path(self) -> Path:
        candidate = self.root_path / "glossary.yaml"
        if candidate.exists():
            return candidate
        return WORKSPACE_LIBRARIES_DIR / "domain_glossary.yaml"

    @property
    def examples_path(self) -> Path:
        candidate = self.root_path / "examples.yaml"
        if candidate.exists():
            return candidate
        return WORKSPACE_LIBRARIES_DIR / "extraction_examples.yaml"

    @property
    def rules_dir(self) -> Path:
        candidate = self.root_path / "rules"
        if candidate.is_dir():
            return candidate
        return REPO_ROOT / "pipeline" / "adt" / "rules"

    @property
    def pack_libraries_dir(self) -> Path:
        return self.root_path / "libraries"

    @property
    def extra_library_files(self) -> tuple[Path, ...]:
        lib_dir = self.pack_libraries_dir
        if not lib_dir.is_dir():
            return ()
        return tuple(sorted(lib_dir.glob("*.sysml")))

    @property
    def all_library_files(self) -> tuple[Path, ...]:
        """Return ordered workspace + pack `.sysml` library files matching `ontology.library_packages`."""
        by_stem: dict[str, Path] = {}
        if WORKSPACE_LIBRARIES_DIR.is_dir():
            for p in sorted(WORKSPACE_LIBRARIES_DIR.glob("*.sysml")):
                by_stem[p.stem] = p
        for p in self.extra_library_files:
            by_stem[p.stem] = p

        ordered: list[Path] = []
        for pkg_name in self.ontology.library_packages:
            if pkg_name in by_stem:
                ordered.append(by_stem[pkg_name])
        for stem in sorted(by_stem):
            if stem in self.ontology.library_packages and by_stem[stem] not in ordered:
                ordered.append(by_stem[stem])
        return tuple(ordered)

    @property
    def slot_by_id(self) -> dict[str, SlotSpec]:
        return {s.slot_id: s for s in self.slots}

    @property
    def category_by_id(self) -> dict[str, CategoryRuleSpec]:
        return {c.category_id: c for c in self.categories}

    @property
    def metric_by_id(self) -> dict[str, MetricTypeSpec]:
        return {m.metric_id: m for m in self.metrics}


def _read_yaml_dict(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise PackValidationError(f"Expected YAML mapping in {path}, got {type(loaded).__name__}.")
    return loaded


class PackRegistry:
    """Thread-safe discovery and validated loading of declarative Governance Packs."""

    DEFAULT_PACK_ID = "ears_incose_default"

    @classmethod
    def discover(cls, packs_root: Path = PACKS_ROOT) -> list[GovernancePack]:
        root = packs_root.resolve()
        if not root.is_dir():
            return []
        packs: list[GovernancePack] = []
        for child in sorted(root.iterdir(), key=lambda p: p.name):
            if not child.is_dir() or child.name.startswith((".", "_")):
                continue
            if (child / "pack.yaml").is_file():
                packs.append(cls.load_from_dir(child))
        return packs

    @classmethod
    def list_pack_ids(cls, packs_root: Path = PACKS_ROOT) -> list[str]:
        return [p.pack_id for p in cls.discover(packs_root=packs_root)]

    @classmethod
    def load(cls, pack_id: str = DEFAULT_PACK_ID, *, packs_root: Path = PACKS_ROOT) -> GovernancePack:
        """Load a pack by validated `pack_id` under `packs_root` (strictly prevents path traversal)."""
        valid_id = validate_pack_id(pack_id)
        base_root = packs_root.resolve()
        target_dir = (base_root / valid_id).resolve()
        if target_dir.parent != base_root or not target_dir.is_dir():
            raise PackValidationError(f"Governance pack '{valid_id}' not found under {base_root}.")
        pack = cls.load_from_dir(target_dir)
        if pack.pack_id != valid_id:
            raise PackValidationError(
                f"Pack directory name '{valid_id}' does not match manifest pack_id '{pack.pack_id}'."
            )
        return pack

    @classmethod
    def load_from_dir(cls, pack_dir: str | Path) -> GovernancePack:
        """Load and validate a GovernancePack directly from an explicit filesystem directory."""
        root = Path(pack_dir).resolve()
        manifest_path = root / "pack.yaml"
        if not manifest_path.is_file():
            raise PackValidationError(f"Missing mandatory pack.yaml in {root}.")

        manifest = _read_yaml_dict(manifest_path)
        raw_id = str(manifest.get("pack_id", "")).strip()
        valid_id = validate_pack_id(raw_id)

        grammar_data = _read_yaml_dict(root / "grammar_slots.yaml")
        ontology_data = _read_yaml_dict(root / "ontology_profile.yaml")

        slots = tuple(SlotSpec.model_validate(s) for s in grammar_data.get("slots", []))
        slot_ids = {s.slot_id for s in slots}

        categories: list[CategoryRuleSpec] = []
        for cat_raw in grammar_data.get("categories", []):
            cat = CategoryRuleSpec.model_validate(cat_raw)
            referenced = (
                set(cat.required_slots)
                | set(cat.optional_slots)
                | set(cat.forbidden_slots)
                | {s for grp in cat.co_required_groups for s in grp}
            )
            unknown_slots = referenced - slot_ids
            if unknown_slots and slot_ids:
                raise PackValidationError(
                    f"Pack '{valid_id}' category '{cat.category_id}' references undefined slots: {sorted(unknown_slots)}."
                )
            categories.append(cat)

        hierarchy = HierarchySpec.model_validate(manifest.get("hierarchy", {}))
        metrics = tuple(MetricTypeSpec.model_validate(m) for m in manifest.get("metrics", []))
        rigor_rules = tuple(AssuranceRigorRule.model_validate(r) for r in manifest.get("rigor_rules", []))
        ontology = OntologyProfileSpec.model_validate(ontology_data) if ontology_data else OntologyProfileSpec()

        default_cat = str(
            grammar_data.get("default_category")
            or (categories[0].category_id if categories else "")
        )

        digest = compute_pack_sha256(root)

        return GovernancePack(
            pack_id=valid_id,
            name=str(manifest.get("name", valid_id)),
            version=str(manifest.get("version", "1.0.0")),
            description=str(manifest.get("description", "")),
            pack_dir=str(root),
            pack_sha256=digest,
            assurance_levels=tuple(
                manifest.get("assurance_levels", ("DAL-A", "DAL-B", "DAL-C", "DAL-D", "DAL-E", "QM"))
            ),
            critical_assurance_levels=tuple(
                manifest.get("critical_assurance_levels", ("DAL-A", "DAL-B"))
            ),
            verification_methods=tuple(
                manifest.get("verification_methods", ("Inspection", "Analysis", "Demonstration", "Test"))
            ),
            vague_terms=tuple(manifest.get("vague_terms", ())),
            rigor_rules=rigor_rules,
            slots=slots,
            categories=tuple(categories),
            default_category=default_cat,
            hierarchy=hierarchy,
            metrics=metrics,
            ontology=ontology,
        )
