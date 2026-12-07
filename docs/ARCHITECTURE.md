# ModelHarness v2 — System Architecture

## 1. Overview & Operating Modes

**ModelHarness v2** is a governed, deterministic Requirements-to-SysML v2 Compiler and Read-Only Validation Sidecar designed to interoperate with **CATIA Magic / Magic Systems of Systems Architect (MSOSA) 2026x Refresh2**.

Both operating modes share a single deterministic core (`core/` + `validation/`):

1. **Build Mode (AeroSEC / EDGE Abstract):**
   - **Input:** Derived architectural and interface requirements in structured CSV/Excel (`req_id, parent_req_id, text, dal, verification_method, owner`), or a single-requirement text box for interactive demos.
   - **Scope Honesty:** Accelerates formal SysML v2 modeling *after* architectural allocation has been decided by systems engineers. It never invents hardware from vague stakeholder wishes; ambiguous or incomplete requirements are routed to Quarantine.
   - **Output:** Connected, formally validated, 4-chain traceable `.sysml` starter models + 4-sheet Excel workbook (`ModelHarness_Report.xlsx`) and HTML engineering report.

2. **Audit Mode (Day-2 CATIA Magic Sidecar):**
   - **Input:** Any `.sysml` textual file exported from CATIA Magic / Cameo 2026x (and optionally an updated requirements CSV for Suspect Link detection).
   - **Guarantee:** 100% **read-only**—never overwrites Cameo diagram layouts or model files.
   - **Output:** Structured diagnostics across `MH-01`..`MH-12` (`general` or `strict` profile), quantitative timing/mass math rollups, DAL-gated redundancy verification, plain-English semantic diffs between two model revisions, and Suspect Link alerts.

### CATIA Magic 2026x Integration Boundary
Community Edition (`MSOSA 2026x Refresh2`, 500-element limit) provides no headless batch CLI and ships no SysML v2 Java OpenAPI JARs. ModelHarness v2 therefore integrates strictly through OMG standard `.sysml` textual file import/export (`File > Import From > SysML v2 Textual File...`).

---

## 2. Layered Pipeline Architecture

```mermaid
flowchart TD
    IN["Structured Requirements CSV/Excel<br/>(req_id, parent_req_id, text, dal, verification_method, owner)"] --> L0
    L0["Layer 0: Quality Screening Gate<br/>(Deterministic EARS / Completeness / Vagueness Check)"]
    L0 -->|QUARANTINE| Q0["Quarantine Queue"]
    L0 -->|PASS| L1

    subgraph AI_BOUNDARY["Strict AI Boundary (LLM ONLY Here)"]
        RAG["3-Store Purpose-Built RAG<br/>Store 1: Glossary & Library Catalog<br/>Store 2: Dynamic Active Model Index (sysml-sdk)<br/>Store 3: Approved Few-Shot Bank"]
        L1["Layer 1: Structured Intent Extractor<br/>(Dual-Provider: Ollama / OpenAI-Compat)<br/>Outputs Pydantic v2 IntentBundle JSON"]
        RAG --> L1
    end

    L1 --> G1["Gate 1: Human Review & SHA-256 Sign-Off<br/>(SignedBaseline — mandatory rationale on overrides)"]

    subgraph DET_CORE["100% Deterministic Core (Python + Rust, Zero LLMs)"]
        L2["Layer 2: Architecture Decision Tables (ADT)<br/>YAML Rules -> compile_jdm.py -> zen-engine JDM"]
        L2 -->|Unmapped {}| Q2["UNMAPPED_PATTERN Quarantine"]
        L2 -->|ConstructDirective| L3["Layer 3: Multi-Req Canonical Assembler<br/>SemanticModelGraph + Unit-Aware Rollups"]
        L3 --> L5["Layer 5: Deterministic SysML v2 Emitter<br/>10/10 Bit-for-Bit Identical SHA-256 Output"]
        L5 --> L4["Layer 4: 3-Stage Validation Engine<br/>Stage 1: sysml-sdk Parse<br/>Stage 2: Deep Reference Walker<br/>Stage 3: Semantic/Math/Aerospace Rules (MH-01..MH-12)"]
        L4 --> RPT["Reports & Semantic Diff<br/>4-Sheet Excel (RTM, ICD, N², Audit Log) + HTML/MD"]
    end

    G1 --> L2
    CAMEO["CATIA Magic / Cameo 2026x<br/>(.sysml Export)"] -->|"Audit Mode (Read-Only)"| L4
    L5 -.->|"Manual .sysml Import"| CAMEO
```

### Architectural Invariants
- **AI Boundary Isolation:** LLMs execute solely inside Layer 1 to produce strict Pydantic v2 JSON (`IntentBundle`). LLMs never generate `.sysml` syntax, never mutate ASTs, and never auto-repair Layer 4 failures.
- **Determinism Proof:** Re-running Layers 2–5 ten times on the exact same `SignedBaseline` JSON must produce **10/10 bit-for-bit identical `.sysml` artifacts** (verified via SHA-256).
- **Zero Regex Parsing:** Every inspection, validation, diff, and report reads directly from the real Open-MBEE `sysml-sdk` (`sysml==0.3.1`) typed model graph backed by the bundled OMG SysML v2 Standard Library (`standard_library()`).
- **Defensive Thread Stack Wrapper:** `core/parser_adapter.py` wraps `Model.from_toolkit(...)` loads in a 16 MB stack worker thread helper (`threading.stack_size(16 * 1024 * 1024)`) to prevent stack overflows on deeply nested Windows ASTs.

---

## 3. Layer 1 Purpose-Built 3-Store RAG Architecture

RAG is strictly restricted to Layer 1 extraction grounding. Raw OMG SysML v2 specification PDFs are **never** indexed into RAG (grammar correctness is guaranteed structurally by Layers 2–5).

1. **Store 1 — Canonical System Glossary & Library Catalog:**
   - Sources: `libraries/domain_glossary.yaml` + `libraries/AvionicsLibrary.sysml`.
   - Content: Canonical identifiers, human aliases (e.g., `"Flight Management Computer" -> FMC`), hardware base classes (`LRU`, `CCR`, `GPM`, `ACS`, `ARS`, `RDC`), port definitions (`ARINC664Port`), and system boundary roles (`soi | internal | external`).
2. **Store 2 — Dynamic Active Model Index:**
   - Source: Live AST elements extracted via `sysml-sdk` (`core/parser_adapter.py`) from an existing `.sysml` baseline or earlier requirements already processed in the batch.
   - Purpose: Resolves cross-requirement dependencies (e.g., REQ-005 referencing a port or payload introduced by REQ-002).
3. **Store 3 — Approved Few-Shot Extraction Bank:**
   - Source: `libraries/extraction_examples.yaml`.
   - Purpose: Curated, human-approved `(requirement text -> IntentBundle JSON)` exemplars preserving compound multi-claim structure.

### Retrieval Engine & Provenance
- **Zero-Dependency Default:** Pure `rank-bm25` lexical retrieval (works completely offline with zero embedding weights).
- **Hybrid Upgrade:** Automatically enables hybrid **BM25 + ChromaDB MMR fused via Reciprocal Rank Fusion (RRF)** whenever `EMBEDDING_MODEL` is configured and reachable.
- **Transparency:** Every retrieved snippet ID is logged in `IntentBundle.rag_citations` so engineers reviewing Gate 1 can see exactly which glossary terms, active model elements, and few-shot examples grounded the extraction.

---

## 4. Dual-Provider AI Adapter (Layer 1 Only)

Configured via `.env` (template in `.env.example`):
- `LLM_PROVIDER`: `ollama` | `openai_compat`
- `LLM_BASE_URL`: e.g. `http://localhost:11434` (Ollama) or enterprise HTTPS endpoint
- `LLM_API_KEY`: empty/placeholder for local Ollama, bearer key for enterprise OpenAI-compatible gateways
- `LLM_MODEL`: e.g. `qwen2.5-coder:14b` or `gemma4:12b`
- `EMBEDDING_MODEL`: optional (e.g. `nomic-embed-text`; leave blank to run pure `rank-bm25`)

---

## 5. SysML v2 Model Structure & Logical/Physical Hygiene

### Reusable Libraries (`libraries/`)
- **`libraries/AvionicsLibrary.sysml`:** Reusable aerospace/IMA base definitions (`LRU`, `CCR`, `GPM`, `ACS`, `ARS`, `RDC`, `ARINC664Port`, `VirtualLink`, `ChannelA`/`ChannelB` attributes, `SI` & `ISQ` unit imports).
- **`libraries/TraceabilityLibrary.sysml`:** Governed metadata definitions:
  - `@Provenance`: `req_id`, `req_version`, `source_text_hash`, `rule_id`, `approver_id`, `approval_timestamp`, `rationale`.
  - `@VerificationSpec`: `method` (`Inspection | Analysis | Demonstration | Test`) and `dal` (`DAL-A`..`DAL-E`, `QM`).

### Generated Model Sub-Packages
1. **`Requirements`:** `requirement def` / `requirement` usages, parent->child `derive` links, `source_text_hash`, and `@Provenance`.
2. **`Logical`:** Actual functional `action def`/`action`, `state def`/`state`, logical item flows, and System Context boundary separating `SoI` internal subsystems from `external` actors.
3. **`Physical`:** Hardware `part def`/usages, properly conjugated ports (`out` on sender via base `PortDef`; `~PortDef` on receiver), connections/flows, quantitative timing/mass attributes, bound constraints, `allocate` from Logical -> Physical, and `satisfy` -> Requirements.
4. **`Verification`:** `verification def`/usages tagged with `@VerificationSpec` (IADT method + DAL) and `verify` -> Requirements.

### Logical vs. Physical Hygiene Rule
Only emit `Logical` elements for genuine functions, actions, states, or logical context boundaries, and `allocate` them onto `Physical` LRUs. **Never** create dummy 1-to-1 logical mirror boxes for every physical part—this preserves architectural clarity and respects the 500-element Cameo Community Edition budget.

---

## 6. Repository Layout

```text
C:\Users\Admin\Desktop\Documents\Projects\sysmlv2\
├── AGENTS.md                        # Persistent rules & guardrails
├── pyproject.toml                   # Python >=3.12, dependencies, pytest config
├── .env.example                     # Dual-provider LLM config (ollama | openai_compat)
├── PREFLIGHT_REPORT.md              # Verified toolchain & Cameo discovery report
├── docs/
│   ├── ARCHITECTURE.md              # System architecture, modes, and 3-store RAG
│   ├── RULES_AND_SCHEMAS.md         # MH-01..MH-12 specs, 4-chain traceability, Pydantic contracts
│   └── SPRINT_PLAN.md               # Sprints 1, 2, 3 deliverables & hard stop-gates
├── libraries/
│   ├── AvionicsLibrary.sysml        # Reusable avionics/IMA definitions
│   ├── TraceabilityLibrary.sysml    # @Provenance and @VerificationSpec metadata
│   ├── domain_glossary.yaml         # Canonical IDs, aliases, and boundary roles
│   └── extraction_examples.yaml     # Sprint 3: Approved few-shot extraction bank
├── core/
│   ├── parser_adapter.py            # Sprint 1: 3-stage sysml-sdk loader + Deep Ref Walker
│   ├── schemas.py                   # Sprint 2: Frozen Pydantic v2 contracts
│   ├── assembler.py                 # Sprint 2: Canonical multi-req SemanticModelGraph builder
│   └── emitter.py                   # Sprint 2: Deterministic SysML v2 textual emitter
├── validation/
│   ├── rules.py                     # Sprint 1: MH-01..MH-12 validator (general & strict profiles)
│   ├── semantic_diff.py             # Sprint 1: Scoped plain-English semantic diff
│   └── reports.py                   # Sprint 1: JSON/MD summaries (Sprint 2: 4-sheet Excel + HTML)
├── pipeline/                        # Sprint 2 (adt/) & Sprint 3 (quality_gate, retriever, llm_adapter, extractor, human_gate)
├── ui/                              # Sprint 3: Streamlit 4-tab demo app
├── cli.py                           # Unified CLI (`check`, `diff`; `compile`, `demo` later)
├── preflight_tests/                 # Baseline toolchain smoke tests (kept intact)
└── tests/
    ├── golden/
    │   ├── pilot1_fmc_cas.sysml
    │   └── pilot2_arinc664.sysml
    ├── inputs/
    │   ├── pilot1_reqs.csv
    │   └── pilot2_reqs.csv
    ├── broken_models/               # 12+ dedicated fault-injection models (MH-01..MH-12)
    └── test_sprint1_validation.py   # Sprint 1 verification suite
```
