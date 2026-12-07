# ModelHarness v2 — Validation Rules, Traceability & Data Contracts

## 1. Frozen Pydantic v2 Data Contracts

All cross-layer schemas (implemented in `core/schemas.py` in Sprint 2) MUST enforce strict immutability and tamper resistance via:

```python
model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
```

### Layer 0 — `QualityScreeningResult`
| Field | Type | Description |
| :--- | :--- | :--- |
| `req_id` | `str` | Unique requirement identifier (e.g., `REQ-FMC-001`) |
| `parent_req_id` | `str \| None` | Parent requirement ID for `derive` chain (optional for top-level) |
| `raw_text` | `str` | Verbatim requirement text |
| `dal` | `Literal["DAL-A", "DAL-B", "DAL-C", "DAL-D", "DAL-E", "QM"]` | Design Assurance Level |
| `verification_method` | `Literal["Inspection", "Analysis", "Demonstration", "Test"]` | IADT verification method |
| `owner` | `str` | Responsible subsystem / engineering owner |
| `ears_pattern` | `str` | Detected EARS pattern (Ubiquitous, Event-Driven, State-Driven, Optional, Unwanted, Complex) |
| `is_compound` | `bool` | Whether the requirement contains multiple linked behavioral/interface/constraint claims |
| `missing_fields` | `tuple[str, ...]` | Required metadata or grammatical components missing |
| `vague_terms` | `tuple[str, ...]` | Detected non-verifiable terms (e.g., "fast", "adequately", "user-friendly") |
| `status` | `Literal["PASS", "QUARANTINE"]` | Screening decision |

### Layer 1 — `IntentBundle`
Preserves **multi-claim compound structure** without collapsing a requirement to a single verb:
| Field | Type | Description |
| :--- | :--- | :--- |
| `req_id` | `str` | Source requirement ID |
| `source_text_hash` | `str` | SHA-256 digest of normalized `raw_text` |
| `claims` | `tuple[EntityClaim \| InterfaceFlowClaim \| BehaviorStateClaim \| ConstraintClaim \| VerificationClaim, ...]` | Typed, linked semantic claims from the requirement |
| `rag_citations` | `tuple[str, ...]` | IDs of glossary entries, active model elements, and few-shot examples retrieved |
| `confidence` | `float` | Extraction confidence `[0.0, 1.0]` |
| `source_spans` | `tuple[SourceSpan, ...]` | Character/substring grounding spans linking claims back to `raw_text` |
| `ambiguity_flags` | `tuple[str, ...]` | Explicit ambiguities surfaced to Gate 1 |

### Gate 1 — `SignedBaseline`
Layer 2 **refuses** unsigned or tampered JSON where recomputed SHA-256 mismatches `bundle_sha256`.
| Field | Type | Description |
| :--- | :--- | :--- |
| `bundles` | `tuple[IntentBundle, ...]` | Approved intent bundles |
| `quarantined_ids` | `tuple[str, ...]` | Explicitly quarantined requirement IDs |
| `reviewer_id` | `str` | Approving engineer identifier |
| `timestamp` | `str` | ISO-8601 UTC approval timestamp |
| `rationale` | `str` | Approval rationale (**mandatory** on any human override of extracted claims) |
| `bundle_sha256` | `str` | Canonical SHA-256 digest over serialized `bundles` |

### Layer 2 — `ConstructDirective`
Produced deterministically by GoRules `zen-engine` evaluating YAML-compiled JDM tables (`pipeline/adt/rules/*.yaml` -> `compile_jdm.py`). Empty `{}` result triggers `UNMAPPED_PATTERN` Quarantine.
| Field | Type | Description |
| :--- | :--- | :--- |
| `rule_id` | `str` | Stable ADT rule identifier (recorded in `@Provenance`) |
| `sysml_construct` | `str` | Target SysML v2 construct type |
| `target_package` | `Literal["Requirements", "Logical", "Physical", "Verification"]` | Destination sub-package |
| `conjugation_policy` | `str` | Port conjugation directive (`sender_base_receiver_conjugated`, etc.) |
| `validation_tags` | `tuple[str, ...]` | Applicable Layer 4 validation tags |

### Layer 3 — `SemanticModelGraph`
Canonicalized, deduplicated cross-requirement intermediate representation:
- `context_actors`: External actors vs. System-of-Interest (`SoI`) boundary definitions.
- `requirements`: Requirement definitions/usages with `derive` parent->child links.
- `logical_behaviors`: Genuine logical `action` and `state` elements (no dummy physical mirror boxes).
- `physical_parts`: Canonical deduplicated hardware LRUs/components.
- `ports`: Base and conjugated (`~`) ports with typed `in`/`out` items.
- `connections_and_flows`: Directed connections, item flows, and channel/switch routing paths.
- `allocations`: `allocate` mappings from Logical behaviors -> Physical parts.
- `constraints`: Bound quantitative timing/mass/budget constraints with unit-aware rollup computations.
- `verifications`: `verification` elements tagged with IADT method and DAL, linked via `verify`.
- `provenance_map`: Per-element `@Provenance` metadata records.
- `conflicts`: Detected cross-requirement naming, typing, or budget conflicts.

---

## 2. 4-Chain Traceability & Automated Engineering Reports

Every generated or governed model maintains **4 explicit traceability chains**:
1. **Derivation (`derive`):** Parent Requirement -> Child Derived Requirement.
2. **Satisfaction (`satisfy`):** Physical Component / System -> Requirement.
3. **Allocation (`allocate`):** Logical Function / State / Action -> Physical Component.
4. **Verification (`verify`):** Verification Case (`@VerificationSpec` with IADT + DAL) -> Requirement.

Every governed element additionally carries `@Provenance` (`req_id`, `req_version`, `source_text_hash`, `rule_id`, `approver_id`, `approval_timestamp`, `rationale`).

### Automated 4-Sheet Excel Report (`ModelHarness_Report.xlsx`) + HTML Report
Generated directly from the validated `sysml-sdk` AST:
1. **RTM (Requirements Traceability Matrix):**
   `Req ID | Parent ID | DAL | Text | Satisfied By | Allocated Functions | Verified By (IADT) | Math Check | Suspect Flag | Approver & Rationale`
2. **ICD (Interface Control Document):**
   `Flow ID | Source Part | Source Port | Dir | Payload | Target Port | Target Part | Channel/Switch | Limit | Actual Rollup | Margin | Source Req`
3. **N² Matrix:**
   Component-by-component directed flow grid.
4. **Audit Log:**
   Pass/fail status and diagnostic findings for `MH-01`..`MH-12`.

---

## 3. Layer 4 Validation Engine (`MH-01` through `MH-12`)

Layer 4 enforces a **3-Stage Validation Pipeline** across two profiles:
- **`general` Profile (`--profile general`):** Safe to run on **any** hand-written CATIA Magic / Cameo `.sysml` export (`MH-01`..`MH-11`).
- **`strict` Profile (`--profile strict`):** Build Mode & Governed Baselines; runs all `general` rules **plus** `MH-12`.

| Rule ID | Stage | Profile | Name | Enforcement Specification |
| :--- | :--- | :--- | :--- | :--- |
| **`MH-01`** | Stage 1 | General | OMG SysML v2 Syntax | Zero syntax errors during `sysml.Model.from_toolkit(..., library_dir=standard_library())`. Catches `ToolkitError` / `SdkError`. |
| **`MH-02`** | Stage 2 | General | Deep Reference Integrity | Exhaustive AST walker traverses all `ownedRelationship`, `ownedTyping`, `portDefinition`, connection/flow endpoints, allocations, satisfy/verify/derive targets, and metadata types. Rejects any `UnresolvedReference`. |
| **`MH-03`** | Stage 3 | General | Port Conjugation & Directionality | Sender ports exposing `out item` must type to the base `PortDef` (`FeatureTyping`). Receiver ports must conjugate with `~PortDef` (`ConjugatedPortTyping` / `ConjugatedPortDefinition`). Ports used in connections/flows must define directed `in`/`out` item features; rejects backwards conjugation (e.g., receiver using base `out` port or sender using `~` conjugated port for outgoing flow). |
| **`MH-04`** | Stage 3 | General | Flow Endpoint & Payload Compatibility | Flow source and target endpoints must resolve to valid part/port/feature paths, and the flow payload item type must match the declared source and target port item types. |
| **`MH-05`** | Stage 3 | General | Requirement Satisfaction Coverage | Every concrete leaf/derived `RequirementUsage` (non-abstract requirement in `Requirements`) must be targeted by at least one `satisfy` relationship (`SatisfyRequirementUsage`). |
| **`MH-06`** | Stage 3 | General | V-Model Verification Closure | Every requirement covered by `satisfy` must also be targeted by a `verify` relationship (`RequirementVerificationMembership` inside a `VerificationCaseUsage` / `VerificationCaseDefinition`) carrying a valid IADT verification method. |
| **`MH-07`** | Stage 3 | General | Bound Constraint Discipline | Reject floating `constraint def` / `ConstraintUsage` definitions that are never asserted, assumed, required, or bound to any part, action, requirement, or flow. |
| **`MH-08`** | Stage 3 | General | System Boundary Discipline | Internal `SoI` parts cannot connect or flow directly to `external` actors (declared outside the `SoI` boundary or tagged/classified as external) without crossing an explicit System-of-Interest boundary port. |
| **`MH-09`** | Stage 3 | General | DAL-Gated Redundancy (No SPOF) | For **`DAL-A` and `DAL-B` flows ONLY**: redundant `ChannelA` and `ChannelB` paths must route through distinct physical network switches (no single point of failure sharing one switch). Non-critical (`DAL-C`, `DAL-D`, `DAL-E`, `QM`) flows are explicitly exempt and must not false-positive. |
| **`MH-10`** | Stage 3 | General | Quantitative Budget Rollup | Unit-aware numeric rollup across flow/path component attributes (e.g., `ms`, `s`, `us`, `kg`, `g`, `W`, `mW`) checked against the bound constraint limit. Example: `40 ms + 60 ms + 120 ms = 220 ms > 200 ms -> VIOLATED (margin: -20 ms)`. |
| **`MH-11`** | Stage 3 | General | Derivation & Scale Hygiene | Flags: (a) orphan child requirements declaring a parent or expected derivation without an actual `derive` relationship, (b) parent requirements with zero derived children and no direct satisfaction (uncovered parent), and (c) element count warning when user model elements exceed `400` (Cameo Community 500-element safety buffer; ERROR if `> 500`). |
| **`MH-12`** | Stage 3 | **Strict** | Provenance & Suspect Link Detection | Verifies `@Provenance` completeness (`req_id`, `req_version`, `source_text_hash`, `rule_id`, `approver_id`, `approval_timestamp`) on governed requirements/elements. When `--reqs <csv>` is supplied, recomputes normalized SHA-256 hashes of CSV requirement text and flags any mismatch as a **Suspect Link**. |

---

## 4. Scoped Semantic Diff (`validation/semantic_diff.py`)

Compares two `.sysml` revisions directly via `sysml-sdk` (never raw line-by-line text diffs) and emits a plain-English impact summary across seven semantic buckets:
1. **Parts** (added, removed, retyped)
2. **Ports & Conjugation** (added, removed, type changes, conjugation flips `Port <-> ~Port`)
3. **Connections & Flows** (added, removed, endpoint or payload changes)
4. **Constraints & Quantitative Budgets** (added, removed, limit/attribute expression changes)
5. **Requirements** (added, removed, text/attribute/derivation changes)
6. **Satisfaction Links (`satisfy`)** (added, removed, target/satisfier changes)
7. **Verification Links (`verify`)** (added, removed, verifier/method changes)
