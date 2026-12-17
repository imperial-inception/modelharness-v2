# ModelHarness Studio — Complete Beginner's Guide & Live Demo Script

> **Who this guide is for:** You have **zero background** in MBSE, SysML v2, aerospace engineering, or software architecture—and you need to understand this project deeply enough to give a **confident, impressive live demo** and handle tough questions from real engineers.

---

## Part 1: The Big Picture (Zero-Jargon Explanation)

### What problem does this project solve?
When engineers build complex safety-critical machines—like **aircraft flight computers, satellites, or medical devices**—they start with hundreds or thousands of written English rules called **Requirements** (usually stored in Excel spreadsheets or tools like IBM DOORS).

For example:
> *"When a sensor fails, the Flight Computer shall send an alert to the Cockpit Display within 200 milliseconds."*

Traditionally, engineers have to **manually** read every English sentence and draw dozens of complex technical diagrams inside heavyweight engineering software called **CATIA Magic / Cameo**—connecting every computer box, wire, timing budget, and safety test by hand.
- It takes **weeks of tedious manual labor**.
- Humans make tiny wiring or math mistakes (like plugging a male plug into another male plug, or forgetting that `40 ms + 60 ms + 120 ms = 220 ms`, which breaks the `200 ms` limit!).
- If someone later edits **one number** in the spreadsheet (`200 ms` → `150 ms`), nobody notices the engineering blueprint is now silently out of date.

### Why can't we just ask ChatGPT / an LLM to generate the engineering blueprint?
In aerospace and defense (**safety-critical engineering**), letting an AI directly write engineering code or diagrams is **unacceptable**:
1. **AI hallucinates** invalid syntax or invents fake hardware parts.
2. **AI is non-deterministic**—ask it twice and you get two slightly different designs (certification authorities forbid this!).
3. **Engineers will never trust an AI tool that overwrites their manual work** inside Cameo.

### What is ModelHarness in ONE sentence?
> **ModelHarness is a governed "Smart Compiler & Safety Auditor" for Systems Engineering: it uses AI *only* to read English requirements into a structured form, lets a human engineer review and cryptographically stamp it, and then uses 100% deterministic engineering rules (zero AI) to build, math-check, and audit valid SysML v2 models for CATIA Magic / Cameo.**

---

## Part 2: Plain-English Cheat Sheet (Every Scary Word Decoded)

Keep this table open during Q&A. You do **not** need to memorize engineering standards—just remember the simple analogy in column 2!

| Term / Acronym | Plain-English Analogy | What It Means in ModelHarness |
| :--- | :--- | :--- |
| **MBSE** *(Model-Based Systems Engineering)* | **Google Maps vs. Paper Maps** | Instead of disconnected Word docs and Visio pictures, everything lives in ONE linked digital model where changing a part automatically shows every affected requirement and test. |
| **SysML v2** | **HTML for Engineering Blueprints** | The newest international standard language (OMG) for describing systems in clean text + diagrams that both humans and computers can read and check mathematically. |
| **CATIA Magic / Cameo 2026x** | **AutoCAD / Photoshop for Systems Engineers** | The industry-standard desktop modeling tool made by Dassault Systèmes where aerospace engineers view and manage their SysML models. |
| **SoI** *(System of Interest)* | **The Outer Box** | The main system you are building (e.g., `CommonCoreSystem`), drawn as a dashed boundary separating what is *inside* your system from *external* sensors outside it. |
| **LRU** *(Line Replaceable Unit)* | **A Plug-in Avionics Box** | A physical aircraft computer/module you can swap out on the tarmac (e.g., `FMC` = Flight Computer, `RDC` = Sensor Data Box, `GPM` = Main Processor, `ACS` = Network Switch, `GDU` = Cockpit Screen). |
| **Port Conjugation (`Port` vs `~Port`)** | **Male Plug → Female Socket** | In SysML v2, the sender uses a normal port (`out`) and the receiver **must** flip/conjugate it with a tilde (`~Port` = `in`). Plugging `out` into `out` is a wiring fault (`MH-03`)! |
| **DAL-A .. DAL-D** *(Design Assurance Level)* | **How Bad Is It If This Fails?** | Aerospace safety levels. **DAL-A** = catastrophic (flight controls/alerts → MUST have 2 independent backup switches!). **DAL-D** = minor (maintenance log → 1 switch is fine, no false alarms!). |
| **SPOF** *(Single Point of Failure)* | **One Cut Wire Kills Everything** | If a safety-critical `DAL-A` signal relies on a single switch, losing that switch kills the function. Our rule **`MH-09`** automatically catches this! |
| **TPM** *(Technical Performance Measure)* | **Engineering Budgets** | Measurable limits with real units: Latency (`ms`), Mass (`kg`), Power (`W`), Cold Temperature (`degC` / `K`), Availability (`%`). Our rule **`MH-10`** adds them up automatically—even across mixed units! |
| **IADT** *(Verification Methods)* | **4 Ways to Prove It Works** | Every requirement must be proven by **I**nspection, **A**nalysis, **D**emonstration, or **T**est. |
| **RTM / ICD / N² Matrix** | **3 Mandatory Engineering Spreadsheets** | **RTM** = Checklist proving every requirement is built & tested. **ICD** = Wiring table of every signal between boxes. **N² Matrix** = Grid showing which boxes talk to which boxes. |
| **V-Model (`SRR → SFR/PDR → CDR → TRR/SVR`)** | **Plan → Design → Build → Test** | The standard aerospace lifecycle: **Left side** breaks requirements down into hardware; **Bottom** builds the model; **Right side** tests & proves everything works. |
| **Suspect Link (`MH-12`)** | **"Hey, The Spec Changed!" Alarm** | We store a digital fingerprint (`hash`) of every requirement inside the model. If someone edits the spreadsheet later, ModelHarness immediately flags a red **Suspect Link**. |
| **Blast Radius** | **Domino-Effect Map** | If 1 requirement changes, ModelHarness walks the dependency graph and lists every downstream box, wire, and V&V test case that must be re-tested. |
| **SHA-256 Seal** | **Tamper-Proof Wax Stamp** | When a human approves the draft in Gate 1, we compute a unique 64-character cryptographic hash. If a single letter is tampered with later, the compiler refuses to run. |
| **3-Store RAG** | **Open-Book Exam Cheat Sheet** | Before the AI reads a requirement, we hand it 3 small lookup sheets: (1) Approved Glossary, (2) Parts already in the model, (3) Approved examples—so the AI uses exact company names. |
| **Governance Pack (YAML)** | **Swappable Company Rulebook** | All rules, terminology, and safety policies live in human-readable YAML files (`packs/`). You can switch from Airplanes to Spacecraft with **zero Python code changes**! |

---

## Part 3: How ModelHarness Works (The 5-Station Factory Analogy)

Think of ModelHarness like a **certified aerospace factory assembly line**. Notice the golden rule: **AI is locked inside Station 1 only.**

```mermaid
flowchart LR
    S0["Station 0: Bouncer<br/>(Quality Gate - NO AI)<br/>Blocks vague words<br/>('quickly', 'safely')"] --> S1
    S1["Station 1: AI Reader<br/>(ONLY AI Step!)<br/>Reads English + Glossary<br/>Outputs structured JSON<br/>NEVER writes SysML!"] --> G1
    G1["Human Sign-Off Gate<br/>Engineer reviews tables<br/>& stamps SHA-256 seal"] --> S235
    S235["Stations 2, 3, 5: Factory<br/>(100% Deterministic - NO AI)<br/>Rule Tables -> SysML v2<br/>10/10 identical builds!"] --> S4
    S4["Station 4: Safety Inspector<br/>(Real SysML v2 Parser)<br/>Checks 14 rules: wiring,<br/>math, SPOF, Suspect Links"]
    CAMEO["Existing Cameo Model<br/>(.sysml Export)"] -.->|"Read-Only Audit Mode<br/>(Never overwrites diagrams!)"| S4
```

### Two Operating Modes on One Engine
1. **Build Mode (Creating New Models Faster):** Takes an Excel/CSV/ReqIF requirement table → screens out bad requirements → uses AI to propose allocations → human approves & seals → deterministically compiles a verified SysML v2 model + 4-sheet Excel workbook + HTML report ready to import into Cameo.
2. **Audit Mode (Day-2 Sidecar for Existing Cameo Models):** Runs **100% read-only** on any `.sysml` file exported from CATIA Magic / Cameo to check 14 engineering rules, detect Suspect Links, simulate "What-If" engineering changes, and show plain-English diffs between revisions—**without ever touching or corrupting Cameo diagrams**.

---

## Part 4: 60-Second Pre-Demo Setup Checklist

Run this single command from your project folder (`C:\Users\Admin\Desktop\Documents\Projects\sysmlv2`):

```powershell
.\.venv\Scripts\python.exe cli.py serve --host 127.0.0.1 --port 8090
```

Then open your browser (Chrome/Edge) to:
- **Primary Demo UI (ModelHarness Studio — React 3-Pane IDE):** `http://127.0.0.1:8090`

> **Safety Tip for Live Demos:** All 3 Reference Projects (**Common Core Avionics**, **ARINC 664 IMA**, **Flight Alert**) and the **Quarantine Demo** work **100% offline with zero waiting for AI**. Only click **`Extract Architecture`** if you explicitly want to show live local Ollama (`qwen2.5-coder:14b`) running in real time (~10–20 seconds). If you want to show RAG instantly without waiting on an LLM, click **`Preview 3-Store RAG`**!

---

## Part 5: Your Word-for-Word 7-Minute Live Demo Script

Follow these 5 short acts in order. Each act tells you **exactly what to click**, **what to point at**, and **what to say in plain English**.

---

### Opening Hook (30 seconds)
*(Have `http://127.0.0.1:8090` open on **Overview & TPMs** with **Common Core Avionics (8 LRUs)** already loaded.)*

> **Say:**
> *"Hi everyone. Today I'm showing **ModelHarness Studio**—a governed, deterministic Requirements-to-SysML v2 compiler and read-only validation sidecar for CATIA Magic / Cameo.*
> *The core design principle here is strict engineering governance: **AI never writes SysML code.** AI is restricted strictly to reading English requirements into structured tables for human review. Everything after human sign-off—mapping, math rollups, redundancy checks, and SysML v2 generation—is 100% deterministic and mathematically repeatable."*

---

### Act 1: Executive Overview, TPM Budgets & Click-to-Inspect (1.5 minutes)
*(You are on **Overview & TPMs** with **Common Core Avionics (8 LRUs)** loaded.)*

1. **Point to the top bar and 4 Gate cards (`SRR`, `SFR/PDR`, `CDR`, `TRR/SVR`):**
   > **Say:** *"Systems engineers think in review gates and technical budgets, not compiler scripts. Right away at the top, we see our 4 ISO 15288 lifecycle gates are green, we have **100% forward and 100% reverse traceability**—meaning zero missing requirements and zero unrequested 'gold-plated' hardware—and we're at **225 out of 500 elements**, safely inside Cameo's Community Edition budget."*
2. **Scroll slightly to `Technical Performance Measures (TPM) & Margin Rollups` and point to the amber `TIGHT` bars (`guidanceLoopLatencyBudget: 67 ms <= 70 ms`, `crewAlertDisplayLatencyBudget: 70 ms <= 75 ms`):**
   > **Say:** *"These are live unit-aware math rollups computed directly from the parsed SysML v2 model—not hardcoded spreadsheet numbers. It checks latency in milliseconds, cabinet weight in kilograms, power in watts, cold-soak temperature in Celsius converted to Kelvin, and dispatch availability percentages. Notice it automatically highlights tight margins in amber (`+3 ms` left!)."*
3. **Click `gpmFlight` in the Left Model Explorer (under `Physical`) — look at the Right Element Inspector:**
   > **Say:** *"Everything is click-to-inspect. Clicking `gpmFlight` opens its live properties (`30 ms`, `6 kg`, `55 W`), all 7 ports—clearly distinguishing sender `out` ports in blue from conjugated receiver `~in` ports in green—its traced requirements, and its exact SysML v2 source snippet."*

---

### Act 2: Interactive Diagrams & One-Click Engineering Reports (1 minute)
1. **Click the `Diagrams & Matrices` tab** *(defaults to `IBD Diagram`)*.
2. **Point to `airDataSensor` on the left connecting into the dashed `CommonCoreSystem` frame:**
   > **Say:** *"This Internal Block Diagram is generated straight from the validated SysML v2 AST. Notice the external `airDataSensor` enters cleanly through a boundary port on the system frame and delegates internally to `rdcAirData`, then flows through dual-redundant switches `acsA` and `acsB`."*
3. **Click directly on the `rdcAirData` box inside the diagram!** *(The Right Element Inspector immediately switches to `rdcAirData`.)*
   > **Say:** *"Even the diagram is interactive—clicking `rdcAirData` pulls up its exact cold-soak rating (`-60 degC`), ports, and `DAL-A` flows."*
4. **Briefly click `SE Vee Closure`, then `RTM (9)` and point to `Export 4-Sheet Excel`:**
   > **Say:** *"From the exact same model, engineers also get a live V-Model closure diagram, searchable RTM, ICD, and N² Matrix, and one-click export to a 4-sheet Excel workbook or standalone HTML report."*

---

### Act 3: Stopping Bad Requirements *Before* AI Ever Sees Them (1.5 minutes)
1. **In the left sidebar under `Reference Projects`, click `Incoming Draft Specs (Quarantine Demo)`.**
   *(The app automatically switches to **Specs & Quality** and flags `2` red Quarantine items.)*
2. **Point to the red `Quarantine Hold Queue (2 Blocked Before AI)` cards (`REQ-BAD-001` and `REQ-BAD-002`):**
   > **Say:** *"Before AI ever sees a single requirement, our deterministic Quality Gate screens every row. Here, 5 requirements passed and 2 were blocked in Quarantine. `REQ-BAD-001` uses vague, untestable words like **'quickly'** and **'safely'**. `REQ-BAD-002` is missing its safety level, uses an invalid verification method (`Review`), and says 'minimize' with no number. Instead of letting AI guess, ModelHarness blocks them and gives the engineer guided dropdowns to fix them inline."*
3. **Click `Preview 3-Store RAG` (top-right button):**
   > **Say:** *"And when clean requirements *do* go to Layer 1 AI, we ground them with our offline **3-Store RAG**—pulling canonical names from the approved glossary, existing model elements, and few-shot examples—so the AI uses exact company terminology and logs every citation."*

---

### Act 4: Human Governance, Editable Allocations & 5/5 Determinism Proof (1 minute)
1. **In the left sidebar, click `Common Core Avionics (8 LRUs)` again, then click the `Allocate & SysML` tab.**
2. **Point to the green `SHA-256 Locked` badge, the Requirement Context Card, the editable allocation tables, and the dark syntax-highlighted SysML v2 code pane:**
   > **Say:** *"Here is the human sign-off gate. Engineers never have to edit raw JSON or wrestle with SysML syntax—they review and edit clean tables for Blocks, Ports, Redundancy Switches, and Budgets. Any human override requires a written rationale for Configuration Management, and approving locks the baseline with a cryptographic SHA-256 hash."*
3. **Click `5x Determinism Proof`:** *(Wait ~1 second -> green banner appears: `Determinism Verified: 5/5 bit-for-bit identical builds`.)*
   > **Say:** *"We just compiled the entire model five times in a row—and got 5 out of 5 bit-for-bit identical SHA-256 hashes. Zero AI randomness. From here, clicking **Cameo (.sysml)** exports a single self-contained file ready for `File > Import From > SysML v2 Textual File` in CATIA Magic."*

---

### Act 5: The Showstopper — Read-Only Cameo Auditor & Live "What-If" ECR Lab (2 minutes)
1. **Click the `Day-2 Audit & ECR Lab` tab.**
2. **First (30 sec) — Catch a Real Wiring Bug (`Read-Only 14-Rule Audit`):**
   - Keep `Fault Sample: broken_mh03_backwards_conjugation.sysml` selected and click **`Run Validation`**.
   - **Point to the Top Bar turning red (`FAIL (2)`) and the `MH-03` finding:**
   > **Say:** *"On Day 2, engineers work inside Cameo. ModelHarness acts as a 100% read-only sidecar. Here we audited a model where someone forgot the tilde `~` on a receiver port—plugging an output into an output. Using the real Open-MBEE SysML v2 parser—zero regex—our engine immediately catches `MH-03` Port Conjugation failure."*
3. **Second (1 min) — Live "What-If" Requirement Change (`What-If ECR & SPOF Simulator`):**
   - Click **`Common Core Avionics (8 LRUs)`** in the left sidebar to reload the clean model, click **`Day-2 Audit & ECR Lab`**, and click **`What-If ECR & SPOF Simulator`**.
   - In **`Select Requirement to Modify`**, pick **`L2-CCS-005`**.
   - In the text box, change **`145 ms`** to **`40 ms`**, and click **`Simulate ECR Impact`**.
   - **Point to all 4 results lighting up at once:**
   > **Say:** *"Suppose a customer sends an Engineering Change Request tightening `L2-CCS-005` latency from `145 ms` to `40 ms`. Before anyone touches Cameo, we simulate it live and instantly see four things:*
   > *1. Exact **red/green word diff** (`145 → 40`),*
   > *2. Red **`BUDGET EXCEEDED`**—actual path latency is `55 ms`, so margin drops to `-15 ms`,*
   > *3. Our **Transitive Blast Radius**: 43 impacted model elements and the exact **3 V&V Test Cases** that must be re-run (`VerifyL2Ccs005`, `VerifyL3Ccs006`, `VerifyL3Ccs007`), and*
   > *4. An automatic **`MH-12` Suspect Link** alert catching the requirement drift."*
4. **Third (20 sec, Optional Bonus) — Live Switch Failure Drill:**
   - On the right card (`DAL-A Redundancy / Switch Outage Drill`), leave `ACS_B` selected and click **`Simulate Switch Outage`**.
   > **Say:** *"And if we simulate losing backup switch `ACS_B`, rule **`MH-09`** immediately flags a Single Point of Failure on every safety-critical `DAL-A` flow—while ignoring non-critical `DAL-D` maintenance traffic so engineers get zero false alarms."*

### Closing Line (15 seconds)
> **Say:** *"Everything you saw runs locally with zero cloud lock-in, plugs into either local Ollama or an enterprise LLM gateway via `.env`, preserves human Cameo packages during Day-2 merges, and supports open-source Cameo MCP integration (`mh push-cameo`) and folder-watch auditing (`mh watch`). Happy to take any questions!"*

---

## Part 6: Tough Audience Q&A Cheat Sheet

If an engineer or executive asks one of these, here is your exact, rock-solid answer:

1. **"Doesn't AI hallucinate SysML syntax or invent fake components?"**
   > *"No—by architectural rule, the LLM **never writes a single line of SysML**. It only proposes structured JSON grounded by our approved company glossary (3-Store RAG), and a deterministic grounding checker flags any ungrounded token as an ambiguity warning for the human reviewer at Gate 1. All SysML code is emitted deterministically in Python/Rust."*

2. **"Will this overwrite my team's diagrams and manual edits inside CATIA Magic / Cameo?"**
   > *"Never. Audit Mode is 100% read-only. And when updating an existing baseline with `--baseline` incremental merge, ModelHarness slices out and preserves human-authored Cameo packages verbatim—verified to be idempotent across both Windows CRLF and Linux LF line endings."*

3. **"Are you just parsing SysML with fragile regexes?"**
   > *"Zero regex parsing. Every single audit, math rollup, semantic diff, diagram, and Excel report runs on the real **Open-MBEE `sysml-sdk 0.3.1`** parser loaded with the official OMG SysML v2 Standard Library—plus a deep reference walker that catches unresolved type links."*

4. **"What if we build spacecraft, robotics, or automotive systems instead of avionics?"**
   > *"All domain rules, terminology, safety levels, and math conservation laws live in declarative YAML **Governance Packs** (`packs/`), not hardcoded Python. We actually have an automated qualification test that compiles and validates a Spacecraft Thermal & Power pack (`-135 degC` cryogenic survival + bus Watts) with **zero Python code changes**."*

5. **"Can we run this inside an air-gapped / confidential company network?"**
   > *"Yes, 100%. It works completely offline with local Ollama models and zero-dependency BM25 retrieval—or you can point `.env` at your company's internal OpenAI-compatible LLM gateway. The web workbench and REST server bind to `127.0.0.1` by default."*

6. **"Does this replace Systems Engineers?"**
   > *"Not at all—it removes the tedious manual transcription and catches wiring/math/drift errors early. Systems Engineers still own architectural decisions, resolve quarantined requirements, review and sign off on allocations at Gate 1, and govern the YAML decision tables."*

7. **"How does it connect to CATIA Magic / Cameo?"**
   > *"Three ways depending on your Cameo license: (1) On Community Edition, 1-click `.sysml` textual import/export plus `mh watch` live folder sidecar auditing; (2) With open-source Cameo MCP plugins (`millserd/Cameo-mcp-full` or `ajhcs/cameo-mcp-bridge`), direct validated push into an open Cameo project via `mh push-cameo`; and (3) On enterprise Teamwork Cloud, our stateless REST API (`mh serve`) can run as a CI quality gate."*

8. **"Can it import our real messy DOORS / Polarion / Excel spreadsheets?"**
   > *"Yes—it ingests `.csv`, `.xlsx`, and standard **OMG ReqIF (`.reqif` / `.reqifz`)** with Billion Laughs XML security protection, and includes a smart column mapper that automatically recognizes headers like `Object Identifier`, `Derived From`, `Requirement Text`, `Safety Level`, and `Subsystem`."*
