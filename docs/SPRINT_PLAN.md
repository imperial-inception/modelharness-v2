# ModelHarness v2 — 3-Sprint Delivery Plan & Hard Exit Gates

## Sprint 1: Libraries, Golden Pilots & Audit Mode Core (CURRENT SPRINT)

### Deliverables
1. **Persistent Architecture & Project Config:**
   - `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/RULES_AND_SCHEMAS.md`, `docs/SPRINT_PLAN.md`, `pyproject.toml`, `.env.example`.
   - Install missing `.venv` packages: `pyyaml`, `openai`, `python-dotenv`.
2. **SysML v2 Libraries & Domain Glossary:**
   - `libraries/AvionicsLibrary.sysml` (`LRU`, `CCR`, `GPM`, `ACS`, `ARS`, `RDC`, `ARINC664Port`, `VirtualLink`, `ChannelA`/`ChannelB`, `SI`/`ISQ` imports).
   - `libraries/TraceabilityLibrary.sysml` (`@Provenance`, `@VerificationSpec`).
   - `libraries/domain_glossary.yaml` (canonical IDs, aliases, boundary roles `soi | internal | external`).
3. **Golden Pilots 1 & 2 + Input Requirement CSVs:**
   - `tests/inputs/pilot1_reqs.csv` + `tests/golden/pilot1_fmc_cas.sysml` (FMC sensor failure -> Failure Alert to CAS within 200 ms, `DAL-A`, `Test`, `derive` from `SYS-ALERT-001`, linked `SensorFailure` state allocated to `FMC`, `out` on `FMC` and `~` on `CAS`, `40 + 50 + 60 = 150 ms <= 200 ms`, `satisfy`, `verify`, `@Provenance`).
   - `tests/inputs/pilot2_reqs.csv` + `tests/golden/pilot2_arinc664.sysml` (6–8 interconnected ARINC 664 Part 7 IMA requirements: `CCR`, `GPM`, dual-channel `ACS_A`/`ACS_B` for `DAL-A`, `RDC`, external `AirDataSensor`, plus 1 `DAL-D` maintenance flow proving no false positives on DAL-gated redundancy; element count well below 350).
4. **Core 3-Stage Parser Adapter & Layer 4 Validation Engine:**
   - `core/parser_adapter.py`: `sysml-sdk 0.3.1` loader + bundled stdlib + local `libraries/` + 16 MB worker thread wrapper + Stage 2 Deep Reference Walker + typed helper accessors.
   - `validation/rules.py`: All 12 rules (`MH-01`..`MH-12`) supporting `--profile general` and `--profile strict`, unit-aware math rollups (`MH-10`), DAL-gated switch redundancy (`MH-09`), and CSV Suspect Link detection (`MH-12`).
   - `validation/semantic_diff.py`: Scoped AST semantic diff across Parts, Ports/Conjugation, Flows, Constraints, Requirements, `satisfy`, and `verify`.
   - `validation/reports.py`: JSON and Markdown audit/diff report formatters (Excel/HTML expanded in Sprint 2).
   - `cli.py`: `python cli.py check <file.sysml> --profile general|strict [--reqs <csv>]` and `python cli.py diff <old.sysml> <new.sysml>`.
5. **Fault-Injection Verification Suite (`tests/broken_models/` & `tests/test_sprint1_validation.py`):**
   - 12+ intentionally broken `.sysml` models covering every rule `MH-01`..`MH-12` individually.
   - Golden Pilot 1 & 2 pass 100% in both `general` and `strict` profiles with zero errors.
   - Semantic diff tests catching flipped port conjugation and removed `satisfy` links.

### Hard Exit Gate (MANDATORY STOP BEFORE SPRINT 2)
- `pytest` passes 100% (including preserved `preflight_tests/`).
- Produce `SPRINT1_SUMMARY.md` detailing element counts for Pilots 1 & 2, pytest results, and exact SysML v2 syntax constructs used.
- **STOP:** User manually imports `AvionicsLibrary.sysml`, `TraceabilityLibrary.sysml`, `pilot1_fmc_cas.sysml`, and `pilot2_arinc664.sysml` into **CATIA Magic MSOSA 2026x Refresh2 Community Edition** to confirm zero dialect errors before Sprint 2 begins.

---

## Sprint 2: Deterministic Compiler Core (Layers 2, 3, 5 + Gate 1 + Excel/HTML Reports) *(DO NOT START YET)*

### Deliverables
1. `core/schemas.py`: Strict frozen Pydantic v2 contracts (`QualityScreeningResult`, `IntentBundle`, `SignedBaseline`, `ConstructDirective`, `SemanticModelGraph`) with SHA-256 verification.
2. `pipeline/adt/rules/*.yaml` + `pipeline/adt/compile_jdm.py` + `pipeline/adt/evaluator.py`: Human-readable YAML Architecture Decision Tables compiled deterministically to `zen-engine` JDM JSON (unmapped `{}` -> `UNMAPPED_PATTERN` Quarantine).
3. `core/assembler.py`: Multi-requirement canonicalizer, alias resolver, Logical/Physical hygiene enforcer, and unit-aware budget rollup engine producing `SemanticModelGraph`.
4. `core/emitter.py`: Deterministic SysML v2 textual emitter targeting the CATIA Magic-verified syntax dialect from Sprint 1.
5. `validation/reports.py` (Expanded): 4-sheet Excel workbook (`ModelHarness_Report.xlsx`: RTM, ICD, N² Matrix, Audit Log) + self-contained HTML engineering report generated directly from validated `sysml-sdk` AST.
6. CLI expansion: `python cli.py compile <signed_baseline.json> --out <dir>`.

### Hard Exit Gate
- Compiling signed Pilot 1 and Pilot 2 intent bundles produces `.sysml` models passing `MH-01`..`MH-12` (`strict` profile) with 0 errors.
- **Determinism Test:** 10 consecutive runs of Layers 2–5 yield 10/10 identical SHA-256 hashes.
- Tampered `SignedBaseline` JSON rejected before Layer 2 runs.

---

## Sprint 3: Layer 0, Layer 1 Dual-Provider AI + 3-Store RAG, Gate 1 UI & End-to-End Demo *(DO NOT START YET)*

### Deliverables
1. `libraries/extraction_examples.yaml`: Approved few-shot extraction bank (Store 3).
2. `pipeline/quality_gate.py`: Deterministic Layer 0 EARS, completeness, and vague-term screening gate.
3. `pipeline/retriever.py`: Purpose-built 3-Store RAG (`rank-bm25` default; hybrid BM25 + ChromaDB MMR via RRF when `EMBEDDING_MODEL` configured).
4. `pipeline/llm_adapter.py`: Dual-provider client supporting local Ollama and Enterprise OpenAI-compatible APIs via `.env`.
5. `pipeline/extractor.py`: Layer 1 structured Pydantic v2 `IntentBundle` extractor with citation logging and ambiguity flagging (never emits `.sysml`).
6. `pipeline/human_gate.py`: Gate 1 approval workflow enforcing mandatory rationale on overrides and SHA-256 sealing.
7. `ui/app.py`: Streamlit 4-tab demo app (Build Mode, Gate 1 Review & Sign-off, Audit Mode Sidecar, Semantic Diff & Reports) + `python cli.py demo`.

### Hard Exit Gate
- Full end-to-end build + audit + Cameo round-trip demonstration passes on Pilot 1 and Pilot 2 requirements without AI ever emitting raw `.sysml`.
