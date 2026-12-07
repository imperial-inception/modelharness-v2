# AGENTS.md — ModelHarness v2 Persistent Engineering Rules & Guardrails

This file is the authoritative, persistent contract for all AI agents and engineers working in `ModelHarness v2` (`C:\Users\Admin\Desktop\Documents\Projects\sysmlv2`). Every future session MUST read and obey these rules without exception.

## Project Identity & Honest Scope
- **Name:** `ModelHarness v2` — Governed Deterministic Requirements-to-SysML v2 Compiler & Read-Only Validation Sidecar for CATIA Magic / Cameo 2026x.
- **License:** Apache-2.0.
- **Python Compatibility:** Strictly **Python 3.12+ compatible code** (`pyproject.toml`: `requires-python = ">=3.12"`). Local execution uses `.venv` (Python 3.14.7 on Windows 11).
- **Two Modes on One Shared Core:**
  1. **Build Mode (AeroSEC / EDGE Abstract):** Converts **derived architectural and interface requirements** (structured CSV/Excel with columns `req_id, parent_req_id, text, dal, verification_method, owner`, plus a single-requirement text box for demos) into connected, formally validated, traceable `.sysml` starter models + 4-sheet Excel/HTML reports. It accelerates modeling *after* architectural allocation and **never** invents hardware from vague stakeholder wishes.
  2. **Audit Mode (Day-2 CATIA Magic Sidecar):** Runs 100% **read-only** on any `.sysml` file exported from CATIA Magic / Cameo 2026x to check grammar, deep references, port conjugation, quantitative timing/mass math, DAL-gated redundancy, V-model closure, plain-English semantic diffs, and Suspect Links—without overwriting Cameo diagrams.
- **CATIA Magic Integration Boundary:** Community Edition (`MSOSA 2026x Refresh2`, 500-element cap) has no headless CLI or SysML v2 OpenAPI JARs. Integration is strictly via `.sysml` textual file import/export.

## Non-Negotiable Architectural Guardrails

1. **Strict AI Boundary:**
   LLMs are invoked **ONLY in Layer 1** to extract structured Pydantic v2 JSON (`IntentBundle`). The LLM must **NEVER** emit raw `.sysml` text, edit ASTs, or silently auto-repair validation failures.

2. **Zero Agentic Orchestration in Layers 2–5:**
   Downstream rule mapping, multi-requirement assembly, math rollups, validation, and emission are 100% deterministic Python + Rust (`zen-engine`, `sysml-sdk`). Running Layers 2–5 ten times on the same signed input must produce **10/10 bit-for-bit identical `.sysml` files** (verified by SHA-256).

3. **Real SysML v2 Parser Only (Zero Regex):**
   Never parse or lint `.sysml` files with regex/string matching. Always use Open-MBEE `sysml-sdk` (`sysml==0.3.1`, `Model.from_toolkit(..., library_dir=standard_library())`).

4. **3-Stage Mandatory Validation (Preflight Finding):**
   `sysml==0.3.1` raises `ToolkitError` (`SdkError`) on syntax errors, **but loads unresolved type references silently until traversed** (`UnresolvedReference`). Layer 4 MUST always run:
   - **Stage 1:** Parse via `sysml-sdk` (`Model.from_toolkit`)
   - **Stage 2:** Deep Reference Walker over all `ownedRelationship` / `ownedTyping` / port / connection / flow / allocation / requirement targets
   - **Stage 3:** Semantic, Math & Aerospace Rules (`MH-03`..`MH-12`)
   Wrap large model parses in a 16 MB worker thread helper (`threading.stack_size(16 * 1024 * 1024)`) as defensive stack hygiene on Windows.

5. **Correct SysML v2 Port Conjugation:**
   Sender ports exposing `out item` use the base `PortDef` (`FeatureTyping`). Receiver ports conjugate with `~PortDef` (`ConjugatedPortTyping` / `ConjugatedPortDefinition`). Layer 4 MUST reject backwards conjugation.

6. **Multi-Claim Compound Preservation:**
   Never collapse a requirement to a single winning verb or emit disconnected floating snippets. Triggers/states, directed flows, and timing/mass constraints from one requirement stay linked in one semantic bundle (`IntentBundle`), with explicit `satisfy`, `allocate`, `verify`, and `@Provenance`.

7. **Logical vs. Physical Hygiene (No Fake Mirror Boxes):**
   Only emit `Logical` elements for actual functions/actions/states and `allocate` them onto `Physical` LRUs. Never duplicate every physical box as a dummy logical box (this also protects the 500-element Cameo Community limit).

8. **Human-Readable ADT Rules:**
   Author Layer 2 Architecture Decision Tables in clean, PR-reviewable YAML (`pipeline/adt/rules/*.yaml`, 10–15 rows each) and compile them deterministically via `compile_jdm.py` into `zen-engine` JDM JSON. Unmatched patterns return `{}` and go to the **Quarantine Queue** (never guess).

9. **Dual-Provider AI Adapter:**
   Support both local **Ollama** (`qwen2.5-coder:14b` / `gemma4:12b`) and company **Enterprise OpenAI-compatible API** via `.env` (`LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `EMBEDDING_MODEL`).

10. **Purpose-Built 3-Store RAG (Layer 1 Only):**
    Never dump raw SysML v2 grammar PDFs into RAG. Retrieve strictly from:
    - **Store 1:** Canonical System Glossary & Library Catalog (`libraries/domain_glossary.yaml` + `AvionicsLibrary.sysml`) — canonical IDs, aliases (`"Flight Management Computer" -> FMC`), boundary roles (`soi | internal | external`).
    - **Store 2:** Dynamic Active Model Index — parsed via `sysml-sdk` from existing `.sysml` baselines or earlier requirements in the batch (solves cross-requirement dependency resolution).
    - **Store 3:** Approved Few-Shot Extraction Bank (`libraries/extraction_examples.yaml`).
    Use pure **`rank-bm25`** as the zero-dependency default; automatically enable hybrid **BM25 + ChromaDB MMR (Reciprocal Rank Fusion)** when an embedding model is configured. Log retrieved snippet IDs in `IntentBundle` for Gate 1 visibility.

## Reference Documentation
- Architecture & RAG Design: `docs/ARCHITECTURE.md`
- Validation Rules (`MH-01`..`MH-12`), 4-Chain Traceability & Pydantic Contracts: `docs/RULES_AND_SCHEMAS.md`
- 3-Sprint Delivery Plan & Exit Gates: `docs/SPRINT_PLAN.md`
- Environment Preflight Verification: `PREFLIGHT_REPORT.md`

## Commands & Environment Hygiene
- Always invoke Python and pytest from the project `.venv` (e.g., `.\.venv\Scripts\python.exe`, `.\.venv\Scripts\pytest.exe`).
- Keep `preflight_tests/` intact and passing.
- Respect sprint stop-gates documented in `docs/SPRINT_PLAN.md`. Do not start Sprint N+1 until Sprint N exit verification is approved by the user.
