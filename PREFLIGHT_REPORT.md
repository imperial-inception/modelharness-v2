# ModelHarness v2 — Preflight Environment & Toolchain Report

**Generated:** 2026-12-07  
**Workspace:** `C:\Users\Admin\Desktop\Documents\Projects\sysmlv2`  
**Isolated Virtual Environment:** `C:\Users\Admin\Desktop\Documents\Projects\sysmlv2\.venv` (Python `3.14.7`)

---

## Executive Summary Table

| Component | Status (PASS / FAIL / SKIPPED) | Version / Path | Notes / Risks / Required Workarounds |
| :--- | :--- | :--- | :--- |
| **OS & Host Hardware** | **PASS** | Windows 11 Pro 64-bit (`10.0.26200`) / AMD Ryzen 7 9800X3D (8C/16T) / 61.6 GiB RAM | `C:` 237.76 GB free; `D:` 530.46 GB free. Ample CPU, RAM, and NVMe storage. |
| **GPU & CUDA** | **PASS** | NVIDIA GeForce RTX 5080 (16,303 MiB VRAM) / Driver `617.42` (CUDA `13.4`) | Active WDDM acceleration available for local Ollama LLM & embedding inference. |
| **Python Runtime & `.venv`** | **PASS** | Python `3.14.7` (`C:\Python314\python.exe` -> `.venv\Scripts\python.exe`), `pip 26.3`, `uv 0.12.6` | All Core + UI/RAG wheels installed cleanly on Python `3.14.7` (`win_amd64`) with zero fallbacks required. Python `3.12.14` is also available via `uv` if ever needed. |
| **Git & Java (Host)** | **PASS** | Git `2.55.0.windows.3` / Eclipse Temurin OpenJDK `25.0.4.1+1-LTS` | Git ready for versioned model gates; Java 25 available on `PATH` if `sysml[pilot]` is ever needed (not required for native `Model.from_toolkit`). |
| **Open-MBEE `sysml-sdk` (`sysml`)** | **PASS** | `sysml==0.3.1` (`.venv`, native `sysmlv2_abi.dll` + bundled `stdlib`) | Smoke Test A **PASS**: `PartDefinition`, `PortUsage`, and `~AlertPort` conjugation (`ConjugatedPortTyping` / `ConjugatedPortDefinition`) verified. Syntax errors raise `ToolkitError` on load; unresolved types raise `UnresolvedReference` on typed traversal (see note below). Default Windows main-thread stack succeeded (`returncode=0`), though 16 MB worker thread also works cleanly. |
| **GoRules `zen-engine`** | **PASS** | `zen-engine==2.1.8` (`cp38-abi3-win_amd64`) | Smoke Test B **PASS**: 5/5 identical deterministic JDM evaluations (`~12.2 µs`/eval); unmapped `"unknown_verb"` returns empty result `{}` cleanly without exception. |
| **Pydantic v2 + SHA-256 Gate** | **PASS** | `pydantic==2.14.4` (`pydantic-core==2.50.5` `cp314`) | Smoke Test C **PASS**: Canonical `model_dump_json()` produces repeatable SHA-256 digests; `frozen=True`, `strict=True`, and `extra="forbid"` reject tampered/extra fields. |
| **Test & Excel Tooling** | **PASS** | `pytest==9.2.0`, `openpyxl==3.1.5` | `pytest` executed 8 preflight checks (`7 passed, 1 skipped`); `openpyxl` verified importable. |
| **UI & Hybrid RAG Stack** | **PASS** | `streamlit==1.68.0`, `chromadb==1.5.9`, `rank-bm25==0.2.2`, `ollama==0.6.5` | All optional UI & RAG wheels installed and imported cleanly on Python `3.14.7` (`onnxruntime==1.32.0`, `pyarrow==26.0.1`, `numpy==2.5.5`). |
| **Ollama Daemon & Chat Models** | **PASS** | `ollama 0.40.21` (12 local chat/coder models pulled) | Smoke Test D (JSON Extraction) **PASS** via `qwen2.5-coder:7b-instruct-q5_K_M` with Pydantic JSON schema enforcement (`temperature=0`). |
| **Ollama Embedding Model (`nomic-embed-text`)** | **SKIPPED** | *Not pulled yet* | Non-blocking for deterministic core. Run `ollama pull nomic-embed-text` before enabling dense ChromaDB/Ollama embeddings. |
| **CATIA Magic / Cameo 2026x** | **PASS (Action Needed for SysML v2 Plugin)** | **Magic Systems of Systems Architect 2026x Refresh2** (`2026.2.0-67-7b551552`) at `C:\Program Files\Magic Systems of Systems Architect` | Binary installed with Community Edition support (`com.nomagic.magicdraw.ce`), **but**: (1) only **SysML v1** plugin is currently installed (`com.nomagic.magicdraw.sysml`); **SysML v2 Plugin** must be installed via `Help > Resource/Plugin Manager`, (2) last launch exited on Floating License dialog (`1101@localhost`) instead of selecting Community Edition, and (3) no headless SysML v2 CLI exporter exists — handoff must strictly use `.sysml` textual file import/export. |

---

## Detailed Preflight Findings

### 1. System, Ollama & CATIA Magic 2026x Discovery

#### Host Hardware & Tooling
- **OS:** Microsoft Windows 11 Pro 64-bit (`10.0.26200`)
- **CPU:** AMD Ryzen 7 9800X3D (8 physical cores, 16 logical processors)
- **RAM:** ~61.6 GiB visible (`35.4 GiB` free at check time)
- **Disk:** `C:\` (`237.76 GB` free / `930.39 GB`), `D:\` (`530.46 GB` free / `931.50 GB`)
- **GPU:** NVIDIA GeForce RTX 5080 (`16,303 MiB` VRAM, Driver `617.42`, CUDA UMD `13.4`)
- **Python Runtimes Detected:**
  - `C:\Python314\python.exe` — Python `3.14.7` (used for `.venv`)
  - `C:\Users\Admin\AppData\Roaming\uv\python\cpython-3.12.14-windows-x86_64-none\python.exe` — Python `3.12.14`
- **Ollama (`0.40.21`) Pulled Models:**
  - `nemotron-3.5-lightning:30b-a3b-q4_K_M` (25 GB)
  - `qwen3.6:35b-a3b` (23 GB)
  - `gemma4:31b` (19 GB), `gemma4:26b` (18 GB), `gemma4:12b` (7.6 GB)
  - `north-mini-code-1.0:q4_K_M` (18 GB)
  - `devstral-small-2:24b-instruct-2512-q4_K_M` (15 GB)
  - `gpt-oss:20b` (13 GB)
  - `localai-coder:latest` (10 GB), `qwen3.5:9b-q8_0` (10 GB)
  - `qwen2.5-coder:14b` (9.0 GB), `qwen2.5-coder:7b-instruct-q5_K_M` (5.4 GB)
  - *Missing for RAG embeddings:* `nomic-embed-text`

#### CATIA Magic / Cameo 2026x Inspection (Read-Only)
- **Exact Product & Build:** **Magic Systems of Systems Architect 2026x Refresh2**, Build `2026-11-10 (2026.2.0-67-7b551552)`, Publisher: `Dassault Systemes`
- **Install Directory:** `C:\Program Files\Magic Systems of Systems Architect` (Launcher: `bin\msosa.exe`, bundled JRE: Eclipse Temurin OpenJDK `25.0.5+8-LTS`, max heap `-Xmx6000M`)
- **User Config Directory:** `C:\Users\Admin\AppData\Local\.magic.systems.of.systems.architect\2026x`
- **Headless CLI / OpenAPI / SysML v2 Plugin Inspection:**
  1. **No Headless SysML v2 CLI or SysML v2 OpenAPI JARs:** The installation contains legacy UML/SysML v1 Java OpenAPI examples (`openapi\examples\commandlineplugin\commandlineplugin.exe`, `imagegenerator\imagegenerator.exe`), EMF UML2 XMI exporters (`plugins\com.nomagic.magicdraw.emfuml2xmi_v2..v5\exportEMFXMI.exe`), and ReqIF CLI tools (`reqifexport.exe`). Moreover, Community Edition licensing (`lib\com.nomagic.magicdraw.ce-2026.2.0-67-7b551552.jar`) disables headless batch/command-line plugin execution. **Interaction between ModelHarness v2 and Cameo must strictly happen via `.sysml` textual file import/export.**
  2. **SysML v2 Plugin Not Installed Yet:** Inspecting `plugins\` and `msosa.log` shows only the **SysML v1** plugin (`com.nomagic.magicdraw.plugins.impl.sysml` / `sysml-2026.2.0-67-7b551552.jar`) is currently installed. No `sysmlv2`/`kerml` plugin JARs are present yet in `plugins\` or `%LOCALAPPDATA%\.magic.systems.of.systems.architect\2026x`.
  3. **License Mode Note from `msosa.log`:** On `2026-12-06 19:32`, `msosa.exe` attempted to connect to a FlexNet Floating License server (`1101@localhost`), failed with `Connection refused`, and exited. When launching `msosa.exe`, select **Community Edition** in the License Manager dialog, then install the **SysML v2 Plugin** via **Help > Resource/Plugin Manager**.

---

### 2. Smoke Test Verification Details (`preflight_tests/`)

Executed via `.venv\Scripts\pytest.exe -v -rs -s preflight_tests/` -> **`7 passed, 1 skipped`**:

1. **Smoke Test A (`preflight_tests/test_sysml_sdk.py` & `preflight_tests/smoke_model.sysml`) — PASS**
   - Loaded `preflight_tests/smoke_model.sysml` with `Model.from_toolkit("preflight_tests/smoke_model.sysml", library_dir=standard_library())` (88 elements).
   - Verified discovery of `PartDefinition` (`FMC`, `CAS`, `AlertSystem`) and `PortUsage` (`alertOut`, `alertIn`).
   - **Port Conjugation (`~AlertPort`) Readability:** Confirmed 100% readable via the typed SDK object graph:
     - `alertIn.ownedTyping[0]` is a `ConjugatedPortTyping` (vs `FeatureTyping` on `alertOut`).
     - `alertIn.portDefinition[0]` is a `ConjugatedPortDefinition` with `declaredName == "~AlertPort"` and `originalPortDefinition` pointing directly to `<PortDefinition AvionicsAlertSmokeModel::AlertPort>`.
   - **Important Sprint 1 Architecture Note (Two-Stage Validation Required):**
     - **Syntax errors** fail immediately inside `Model.from_toolkit(...)` raising `sysml.toolkit.ToolkitError` (`SdkError`, status 5 `LOAD_FAILED`).
     - **Unresolved type references** (e.g., `port p : NonExistentPortDef;`) load into the session AST without raising during `Model.from_toolkit(...)`, and raise `sysml.UnresolvedReference` when dereferencing typed properties (e.g., `port.ownedTyping[0].type`). **Action for Sprint 1:** Our ModelHarness v2 validation gate must walk all model elements' `ownedRelationship` / `ownedTyping` targets after `Model.from_toolkit(...)` to catch unresolved references deterministically.
   - **Windows 16 MB Thread Stack Check:** On Windows 11 x64 + Python `3.14.7` + `sysml 0.3.1`, `Model.from_toolkit` with `standard_library()` **succeeded directly on the default main-thread stack** (`returncode=0`) as well as on a 16 MB `threading.stack_size(16 * 1024 * 1024)` worker thread. Wrapping large model loads in a 16 MB worker helper remains harmless defensive hygiene for deeply nested future models, but is **not** strictly required for baseline models + `stdlib`.

2. **Smoke Test B (`preflight_tests/test_zen_engine.py`) — PASS**
   - Evaluated 2-row GoRules JDM (`"transmit"` -> `"DATA_FLOW"`, `"contain"` -> `"DECOMPOSITION"`) 5 times via `zen.ZenEngine()` with 100% byte-identical output (`~12.2 µs` latency).
   - Unmapped input `{"verb": "unknown_verb"}` returned `{"result": {}, "performance": "..."}` cleanly (`result.get("pattern") is None`), making rule-miss quarantine trivial to implement.

3. **Smoke Test C (`preflight_tests/test_pydantic_gate.py`) — PASS**
   - Verified `IntentAtom` (`ConfigDict(extra="forbid", frozen=True, strict=True)`) serializes deterministically via `model_dump_json()`, yields repeatable 64-hex-char SHA-256 gate digests, blocks in-place attribute mutation, rejects invalid enums/extra fields with `ValidationError`, and alters the SHA-256 digest upon any valid field change.

4. **Smoke Test D (`preflight_tests/test_ollama.py`) — PASS (JSON) / SKIPPED (Embedding)**
   - **Structured JSON Extraction (`PASS`):** `qwen2.5-coder:7b-instruct-q5_K_M` extracted `{"source":"FMC","verb":"transmit","target":"CAS","payload":"FailureAlert"}` matching the Pydantic JSON schema at `temperature=0`.
   - **Embedding Check (`SKIPPED`):** `nomic-embed-text` is not pulled yet. To enable it later, run:
     ```powershell
     ollama pull nomic-embed-text
     .\.venv\Scripts\pytest.exe -v preflight_tests/test_ollama.py
     ```

---

### 3. CATIA Magic 2026x Community Edition Handoff Instructions

> **One-Time Prerequisite (if not completed yet):** Launch **Magic Systems of Systems Architect** (`C:\Program Files\Magic Systems of Systems Architect\bin\msosa.exe`), choose **Community Edition** in the License Manager dialog (instead of Floating License Server), open **Help > Resource/Plugin Manager**, install the **SysML v2** plugin, and restart the application.

Once the SysML v2 plugin is active in Community Edition, verify `preflight_tests/smoke_model.sysml` in **3 steps**:

1. **Create a SysML v2 Project:** In Magic Systems of Systems Architect, click **File > New Project**, select the **SysML v2** project template, name it `ModelHarness_SmokeCheck`, and click **OK**.
2. **Import `smoke_model.sysml`:** Click **File > Import From > SysML v2 Textual File...** (or right-click the root model in the Containment tree and choose **Import > SysML v2 Textual File**), browse to `C:\Users\Admin\Desktop\Documents\Projects\sysmlv2\preflight_tests\smoke_model.sysml`, and confirm import.
3. **Verify Containment & Conjugation Visually:** Expand `AvionicsAlertSmokeModel` in the Containment tree (or drag `AlertSystem`, `FMC`, and `CAS` onto a new **SysML v2 Interconnection / General View**) and confirm `FMC::alertOut : AlertPort`, `CAS::alertIn : ~AlertPort`, and the connection/flow of `FailureAlert` appear without red syntax/semantic markers.

---

## Recommendation Before Sprint 1: **GO** *(with 2 Non-Blocking Setup Actions)*

- **Verdict: GO for Sprint 1 Core Architecture & Deterministic Pipeline.**
  - Python `3.14.7` `.venv`, Open-MBEE `sysml-sdk 0.3.1` (`sysmlv2_abi.dll` + `stdlib`), GoRules `zen-engine 2.1.8`, `pydantic 2.14.4` SHA-256 gating, `pytest 9.2.0`, `openpyxl 3.1.5`, `streamlit 1.68.0`, `chromadb 1.5.9`, `rank-bm25 0.2.2`, and local GPU-accelerated `ollama 0.40.21` structured JSON extraction all **PASSED** on Windows 11 + RTX 5080.
- **Two Quick User Actions Before Sprint 2+ RAG / Cameo Round-Trip:**
  1. **Cameo GUI Setup:** Switch `Magic Systems of Systems Architect 2026x Refresh2` from Floating License prompt to **Community Edition** and install the **SysML v2 Plugin** via `Help > Resource/Plugin Manager`, then run the 3-step import test on `preflight_tests/smoke_model.sysml`.
  2. **RAG Embedding Weights (When Needed):** Run `ollama pull nomic-embed-text` before wiring dense vector search.
