# ModelHarness v2

**Governed Deterministic Requirements-to-SysML v2 Compiler & Read-Only Validation Sidecar for CATIA Magic / Cameo 2026x**  
License: Apache-2.0 | Compatibility: Python 3.12+ (verified on Windows 11 + Python 3.14.7)

---

## Documentation & Guides

| Guide | PDF (Print / GitHub Viewer) | Markdown Source | What's Inside |
| :--- | :--- | :--- | :--- |
| **Absolute Beginner's Visual Guide *(Start Here!)*** | **[Download / View PDF](docs/ModelHarness_Beginners_Guide.pdf)** *(14 pages)* | [BEGINNERS_GUIDE.md](BEGINNERS_GUIDE.md) | Zero-jargon, visual first-principles guide explaining BOTH aerospace & software terms, the caged-AI philosophy, 1 real requirement end-to-end, 4-minute SysML v2 primer, all 14 rules in 4 checklists, complete repo folder map & 5-minute hands-on tour. |
| **The Complete Step-by-Step Course to ModelHarness v2.1** | **[Download / View PDF](docs/ModelHarness_Complete_Guide.pdf)** *(46 pages)* | [MODELHARNESS_COMPLETE_BOOK.md](MODELHARNESS_COMPLETE_BOOK.md) | Strictly linear **4-Part, 12-Lesson zero-to-mastery course** built for readers starting from absolute zero — **every technical term spelled out in full inline** (no end-of-book glossary, zero backtracking). Part I teaches foundations (`MBSE`, Requirements & V-Model, Avionics, reading `SysML v2`); Part II explains how the 6-layer engine, 14 safety checks & Day-2 change intelligence work with worked examples; Part III provides a complete screen-by-screen Studio manual covering `MODEL EXPLORER`, `PROPERTIES INSPECTOR`, and all 5 modes across **6 live screenshots** (`IBD`, Dark `N²`, `Overview`, `Specs`, `Allocate` with `5x` Determinism Proof, and `Audit & ECR` What-If Lab) plus all 4 practice projects; Part IV covers the codebase, 9-stage private workflow, CATIA Magic MCP automation, live demo scripts & 20 Q&A. |
| **Studio Demo & Presenter Guide** | **[Download / View PDF](docs/ModelHarness_Demo_Presenter_Guide.pdf)** *(9 pages)* | [DEMO_PRESENTER_GUIDE.md](DEMO_PRESENTER_GUIDE.md) | Plain-English MBSE/SysML v2 cheat sheet, 5-station factory overview, 60-second setup checklist, word-for-word 7-minute live demo script, and executive Q&A sheet. |
| **Private SE Process & Cameo MCP Prompts** | — *(included in Complete Course Lesson 10)* | [docs/PRIVATE_SE_AND_CAMEO_MCP_PROMPTS.md](docs/PRIVATE_SE_AND_CAMEO_MCP_PROMPTS.md) · [run_cameo_mcp_workflow.ps1](integrations/run_cameo_mcp_workflow.ps1) | End-to-end 9-stage SE lifecycle, copy-paste AI prompts for converting private/confidential requirements to ModelHarness format, and turnkey PowerShell + MCP scripts to push validated models into CATIA Magic / Cameo. |
| **Technical Architecture & Rules** | — | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/RULES_AND_SCHEMAS.md](docs/RULES_AND_SCHEMAS.md) · [docs/STUDIO_AND_MCP_BLUEPRINT.md](docs/STUDIO_AND_MCP_BLUEPRINT.md) | Architecture blueprint, Pydantic v2 contracts, 3-Store RAG design, and Studio/MCP specifications. |

---

## Two Operating Modes on One Shared Deterministic Core

1. **Build Mode (AeroSEC / EDGE):** Converts structured, derived architectural & interface requirements (CSV/Excel or single requirement text) into connected, formally validated, 4-chain traceable `.sysml` starter models + 4-sheet Excel (`RTM`, `ICD`, `N2_Matrix`, `Audit_Log`) and HTML reports. Accelerates SysML v2 modeling *after* architectural allocation; vague or incomplete rows go to the **Quarantine Queue**.
2. **Audit Mode (Day-2 CATIA Magic Sidecar):** Runs 100% **read-only** on any `.sysml` file exported from CATIA Magic / MSOSA 2026x to check OMG grammar, deep references, port conjugation, quantitative timing/mass math rollups, DAL-gated redundancy, V-model closure, plain-English semantic diffs, and CSV Suspect Links—never overwriting Cameo diagrams.

### Non-Negotiable Architecture Highlights
- **Strict AI Boundary:** LLMs run **ONLY in Layer 1** (`pipeline/extractor.py`) to produce strict Pydantic v2 JSON (`IntentBundle`) grounded by a purpose-built **3-Store RAG** (Glossary/Library, Active Model via `sysml-sdk`, Approved Few-Shot Bank). LLMs **never** emit `.sysml` text.
- **100% Deterministic Layers 2–5:** YAML Architecture Decision Tables compiled into GoRules `zen-engine` JDM JSON + deterministic Python assembler & canonical `.sysml` emitter (**10/10 bit-for-bit identical SHA-256 output**).
- **Real OMG SysML v2 Parser Only (Zero Regex):** Open-MBEE `sysml-sdk 0.3.1` (`Model.from_toolkit(..., library_dir=standard_library())`) + 3-stage validation (`MH-01`..`MH-12`).

---

## Quick Start & Installation

```powershell
# Inside the project workspace with .venv active
.\.venv\Scripts\pip.exe install -e . --no-build-isolation --no-deps
.\.venv\Scripts\mh.exe --help
```

### Dual-Provider AI Setup (`.env`)
Copy `.env.example` to `.env` and choose local **Ollama** or your **Enterprise OpenAI-compatible API**:

```dotenv
# Option A: Local Ollama (default)
LLM_PROVIDER=ollama
LLM_BASE_URL=http://localhost:11434
LLM_API_KEY=
LLM_MODEL=qwen2.5-coder:14b
EMBEDDING_MODEL=

# Option B: Enterprise OpenAI-Compatible API
# LLM_PROVIDER=openai_compat
# LLM_BASE_URL=https://llm.your-company.internal/v1
# LLM_API_KEY=your-secret-token
# LLM_MODEL=your-enterprise-model
# EMBEDDING_MODEL=
```
> Leave `EMBEDDING_MODEL` empty to use zero-dependency pure `rank-bm25` retrieval. Configure an embedding model (e.g., `nomic-embed-text`) to automatically enable hybrid **BM25 + ChromaDB MMR (Reciprocal Rank Fusion)**.

---

## CLI Usage (`mh`)

```powershell
# 1. Read-Only Audit Mode on ANY CATIA Magic .sysml export (General or Strict)
.\.venv\Scripts\mh.exe check tests\golden\pilot2_arinc664.sysml --profile general
.\.venv\Scripts\mh.exe check tests\golden\pilot2_arinc664.sysml --profile strict --reqs tests\inputs\pilot2_reqs.csv

# 2. Scoped Plain-English AST Semantic Diff
.\.venv\Scripts\mh.exe diff tests\golden\pilot1_fmc_cas.sysml tests\broken_models\broken_mh03_backwards_conjugation.sysml

# 3. Deterministic Compilation (Layers 2–5) + Single-File Cameo Bundle + 4-Sheet Excel/HTML Reports
.\.venv\Scripts\mh.exe compile tests\inputs\pilot2_signed.json --out outputs --bundle --reqs tests\inputs\pilot2_reqs.csv --reports

# 4. Launch the 4-Tab Interactive Streamlit Workbench
.\.venv\Scripts\mh.exe demo
```

---

## CATIA Magic / MSOSA 2026x Community Edition Import
Community Edition (`MSOSA 2026x Refresh2`, 500-element limit) imports textual `.sysml` files directly:
1. Open **Magic Systems of Systems Architect 2026x Refresh2** (Community Edition, SysML v2 plugin active).
2. **File > New Project > SysML v2 Project**.
3. **File > Import From > SysML v2 Textual File...** and select `outputs/pilot1_bundled.sysml` **or** `outputs/pilot2_bundled.sysml` (each `--bundle` file embeds `AvionicsLibrary` and `TraceabilityLibrary` in a single file with `< 200` semantic elements — import **one `--bundle` file per fresh Cameo project**, or import `libraries/*.sysml` once and use modular `.sysml` exports when combining multiple models in a single project).

## Testing
```powershell
.\.venv\Scripts\pytest.exe -v
```
