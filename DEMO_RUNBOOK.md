# ModelHarness v2 — 5-Minute 3-Act Live Demo Runbook

**Launch Command:**
```powershell
.\.venv\Scripts\mh.exe demo
```
*(Opens `http://localhost:8501` — keep `outputs/pilot1_bundled.sysml`, `outputs/pilot2_bundled.sysml`, and `outputs/ModelHarness_Report.xlsx` ready.)*

---

## Act 1 — Governed Build Mode, Quarantine & 10/10 Determinism (~2 min)
1. **Tab 1 — Build & Quarantine:**
   - Keep **Input Source = `Built-in Preset CSV`** and select **`Mixed Demo (Quarantine Showcase)`**.
   - Point to the metrics: **7 Total -> 5 PASS, 2 Quarantined**.
   - Highlight the red **Quarantine Queue**: `REQ-BAD-001` (*"quickly and safely"*) and `REQ-BAD-002` (missing `DAL`, invalid verification method, missing `shall`, unbounded `minimize`) are deterministically **blocked before AI ever sees them**.
   - Click **`Preview 3-Store RAG Citations (Offline BM25)`** (or **`Run Layer 1 3-Store RAG Extraction (Live LLM)`** if demonstrating live local Ollama) to show grounded citations (`glossary:FMC`, `model:AlertPort`, `example:EX-01`).
2. **Sidebar Quick Load & Tab 2 — Gate 1 Sign-Off & Compile:**
   - In the left sidebar, click **`Load Pilot 1 Baseline (FMC -> CAS)`** (or **`Load Pilot 2 Baseline (ARINC 664 IMA)`**).
   - Switch to **Tab 2 (`2. Gate 1 Sign-Off & Compile`)**.
   - Show side-by-side raw English requirement + RAG citations on the left vs. editable structured Pydantic JSON on the right (note that modifying JSON requires a mandatory **Override Rationale**).
   - Click **`Approve & Lock SHA-256`** — point out the cryptographic 64-char `bundle_sha256`.
   - Click **`Compile Deterministic .sysml`** — point out **PASS (12/12 Rules)** and `< 200 / 500` Cameo Community element count.
   - Click **`Re-Compile Determinism Check (5x)`** — highlight **5/5 Bit-for-Bit Identical SHA-256**.

---

## Act 2 — Day-2 CATIA Magic Audit Sidecar, Math, Redundancy & Suspect Links (~2 min)
1. Switch to **Tab 3 (`3. Audit Mode, Semantic Diff & Suspect Links`)**.
2. **Backwards Port Conjugation (`MH-03`, AeroSEC Slide 7):**
   - Select **`Fault Injection: broken_mh03_backwards_conjugation.sysml`**, Profile = **`general`**, click **`Run Read-Only Audit`**.
   - Show **`MH-03 FAIL`** catching the missing `~AlertPort` conjugation on receiver `CAS` via real `sysml-sdk` `ConjugatedPortTyping` (zero regex).
3. **Quantitative Math Rollup (`MH-10`):**
   - Select **`Fault Injection: broken_mh10_latency_budget_exceeded.sysml`**, click **`Run Read-Only Audit`**.
   - Show **`MH-10 FAIL`**: `40 ms + 60 ms + 120 ms = 220 ms > 200 ms (margin: -20 ms)`.
4. **DAL-Gated Redundancy (`MH-09`):**
   - Select **`Fault Injection: broken_mh09_dala_single_switch_spof.sysml`**, click **`Run Read-Only Audit`** -> catches DAL-A single-switch SPOF (`ACS_A` shared by ChannelA & ChannelB).
   - Contrast with **`Golden Pilot 2 (pilot2_arinc664.sysml)`** (Profile = `strict`) -> **PASS 12/12**, proving `DAL-D` `MaintenanceLog` over single switch `ACS_A` does NOT false-positive.
5. **Suspect Links (`MH-12`) & Semantic Diff:**
   - Select **`Golden Pilot 1 (pilot1_fmc_cas.sysml)`**, Profile = **`strict`**, check **`Simulate Edited CSV (Suspect Link)`**, click **`Run Read-Only Audit`** -> red **SUSPECT LINK** alert on `REQ-FMC-001` (`200 ms -> 150 ms` hash mismatch).
   - Scroll to **Plain-English Scoped Semantic Diff**, pick **Baseline = `Golden Pilot 1`** vs **Updated = `broken_mh03_backwards_conjugation.sysml`**, click **`Compare Revisions`** -> instant plain-English impact summary.

---

## Act 3 — AST-Driven 4-Sheet Excel Deliverables & 1-Click Cameo Import (~1 min)
1. Switch to **Tab 4 (`4. RTM, ICD & N² Viewer`)**.
2. Scroll through the live AST-derived **RTM**, **ICD**, **N² Matrix**, and **Audit Log**.
3. Click **`Download 4-Sheet Excel Workbook (ModelHarness_Report.xlsx)`** and **`Download Standalone HTML Report`**.
4. Mention 1-click import of **`outputs/pilot1_bundled.sysml`** or **`outputs/pilot2_bundled.sysml`** into **CATIA Magic MSOSA 2026x Refresh2 Community Edition** (`File > Import From > SysML v2 Textual File...`).
