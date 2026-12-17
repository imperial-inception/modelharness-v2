# ModelHarness v2.1+ — First-Principles Systems Engineering Re-Analysis, ModelHarness Studio & Cameo MCP Blueprint

> This architecture record documents the Systems Engineering re-analysis and implementation blueprint for **ModelHarness Studio** (React 19 + Vite + TypeScript 3-pane IDE), **SE Backend Upgrades** (DOORS/Polarion smart column alias mapper, What-If ECR & Switch SPOF simulator, interactive click-to-inspect SVGs), **`mh watch` Cameo CE folder sidecar**, and **`mh push-cameo` Open-Source Cameo MCP Push Bridge**.

---

## 1. First-Principles SE Re-Analysis

### Preserved Core Invariants (`AGENTS.md`)
1. **Strict AI Boundary:** LLMs run *only* in Layer 1 (`pipeline/extractor.py`) to propose structured Pydantic v2 JSON (`IntentBundle`), never raw `.sysml` text.
2. **100% Deterministic Synthesis & Verification:** YAML Governance Packs (`packs/`) -> GoRules `zen-engine` JDM -> canonical Python assembler/emitter -> real Open-MBEE `sysml-sdk 0.3.1` AST parser (`10/10` bit-for-bit SHA-256 repeatability, zero regex parsing).
3. **Read-Only Day-2 Sidecar & Lossless Merge:** `core/baseline_merger.py` preserves human-authored Cameo packages verbatim across Windows CRLF/LF round-trips while auditing `MH-01`..`MH-14`.
4. **Zero New Python Dependencies:** `pyproject.toml` remains unchanged; all new REST, watcher, and MCP JSON-RPC 2.0 logic uses Python stdlib.

### Systems Engineering Upgrades Addressed (`MH-SYS-13` & `MH-SYS-14`)
1. **Element-Centric 3-Pane ModelHarness Studio (`frontend/` + `service/studio_ops.py`):** Replaces form-centric Streamlit reruns with a persistent Left Model Explorer Dock (presets + searchable containment tree), Center 5-Tab Workspace (`Overview & TPMs`, `Specs & Quality`, `Allocate & SysML`, `Diagrams & Matrices`, `Day-2 Audit & ECR Lab`), and Right Live Element Inspector.
2. **Visual TPM Budget Dashboard:** Surfaces `MH-10`/`MH-14` margins with clickable progress bars (`PASS` green, `<10%` `TIGHT` amber, `FAIL` red) directly on the landing view.
3. **Interactive Click-to-Inspect SVGs (`validation/svg_views.py`):** Adds valid XML `data-element-kind` / `data-element-id` attributes, SoI boundary proxy ports + dashed `bind` delegation, corridor-routed de-overlapped flows, and expanded budget strips so clicking any hardware block inside the IBD immediately opens it in the Right Inspector.
4. **DOORS / Polarion / Excel Smart Column Auto-Mapper (`pipeline/quality_gate.py`):** Automatically recognizes real-world headers (`Object Identifier`, `Derived From`, `Requirement Text`, `Safety Level`, `Verification Method`, `Subsystem`) via `COLUMN_ALIASES` and `detect_column_mapping()`.
5. **Interactive What-If ECR & DAL-A Switch Outage Simulator (`POST /api/v1/what-if`):** Lets engineers test spec edits (`145 ms -> 40 ms`) or switch outages (`ACS_B`) in an isolated copy to preview word diffs, live budget margins, `MH-09` SPOF alerts, `MH-12` Suspect Links, and transitive V&V Blast Radius before touching Cameo.
6. **CATIA Magic / Cameo Integration Paths:**
   - **Community Edition (`MSOSA 2026x CE`):** `mh watch <dir>` live read-only folder sidecar + bundled `.sysml` (`< 500` elements).
   - **Open-Source Cameo MCP Bridge (`integrations/cameo_mcp_push.py` / `mh push-cameo`):** Pure-stdlib MCP JSON-RPC 2.0 Streamable HTTP client targeting `millserd/Cameo-mcp-full` and `ajhcs/cameo-mcp-bridge` (port `18740`) with mandatory pre-push Layer 4 `sysml-sdk` validation, `tools/list` auto-discovery, dual `sysml2`/`sysml1` modes, and safe dry-run default (`--execute` to write).

---

## 2. Verification & Traceability Closure
Tracked under **`MH-SYS-13`** and **`MH-SYS-14`** in `V2_1_VEE_VERIFICATION_MATRIX.md` and verified by:
- `tests/test_studio_api_and_se_upgrades.py`
- `tests/test_cameo_mcp_push.py`
- `frontend`: `tsc -b && vite build` (0 errors) + live headless browser audit across all 5 Studio views
- Full regression suite: `pytest -v -rs` (zero regressions across legacy v2.0 + v2.1 suites).
