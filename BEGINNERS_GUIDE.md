# ModelHarness — The Beginner's Visual Guide

> **Welcome!** This guide is written for someone opening this repository for the **very first time**.  
> You do **not** need any background in aerospace engineering, Systems Engineering (MBSE), SysML v2, compilers, AI pipelines, or CATIA Magic / Cameo. Everything is explained in plain English using everyday analogies, then mapped straight to the real files and screens in this repo.

---

## 1. The 2-Minute Story: What Problem Does This Repo Solve?

Imagine building a simple mobile app. One or two developers can hold the whole design in their heads. If a button breaks, they ship a fix ten minutes later.

Now imagine building the flight computers inside a commercial passenger jet:
- **Hundreds of engineers** across dozens of teams (sensors, flight controls, cockpit screens, wiring, power, cooling, testing).
- **Thousands of written English rules** called **Requirements** stored in Excel spreadsheets or tools like IBM DOORS. For example:
  > *"When the Flight Management Computer detects a sensor failure, it shall send a Failure Alert to the Cockpit Display within 200 milliseconds."*
- **Zero room for guessing:** Aviation regulators (FAA / EASA) require mathematical proof that every requirement was built, every wire plugs in the right way, every timing/weight/power budget adds up, and every rule has a formal test.

### The Old Way vs. MBSE ("Paper Maps vs. Google Maps")
- **The Old Way (Disconnected Files):** Requirements lived in Word, diagrams were drawn in PowerPoint (just dumb boxes and arrows), math lived in Excel, and tests lived in another Word file. If someone changed `200 ms` to `150 ms` in Word, PowerPoint and Excel had no idea—causing costly late-stage failures.
- **MBSE (Model-Based Systems Engineering):** Everything lives inside **one linked, computer-readable digital model** (like switching from paper roadmaps to Google Maps). Change one requirement and the computer instantly shows every affected box, wire, budget, and test.

### What Is ModelHarness in One Sentence?
> **ModelHarness is a governed "Smart Compiler & Safety Auditor" for engineering models: it uses AI *only* to read English requirements into a neat structured table for human sign-off, and then uses 100% deterministic (zero-AI) rules to build, math-check, and audit valid SysML v2 models for CATIA Magic / Cameo.**

### Two Modes on One Shared Engine
1. **Build Mode (Create Starter Models Faster):** Turns clean Excel / CSV / ReqIF requirement tables into validated, traceable `.sysml` starter models + 4-sheet Excel workbooks + HTML reports + clickable diagrams.
2. **Audit Mode (Day-2 Read-Only Safety Inspector):** Checks *any* existing `.sysml` model exported from CATIA Magic / Cameo against 14 formal rules—catching wiring bugs, math overruns, single points of failure, and outdated requirements **without ever overwriting engineers' diagrams**.

---

## 2. Two Worlds Decoded: Aerospace Words + Software Words

Beginners sometimes feel overwhelmed by this repo because it blends **two vocabularies** (Aerospace Engineering + Software Engineering). Here is every term you will see, translated into plain English:

### World 1: Aerospace & Systems Engineering Terms
| Term | Everyday Analogy | What It Means Here |
| :--- | :--- | :--- |
| **Requirement** | A legally binding rule | A sentence using **`shall`** stating what the system must do, with a measurable limit (like `<= 200 ms`). |
| **MBSE** | Google Maps vs. paper maps | Managing the entire system in one linked digital model instead of separate Word/PowerPoint/Excel files. |
| **SysML v2** | HTML for engineering blueprints | The modern OMG standard language describing system parts, plugs, wires, math, and tests in clean text (`.sysml`) + diagrams. |
| **CATIA Magic / Cameo** | AutoCAD / Photoshop for systems engineers | The industry-standard desktop modeling software where aerospace teams view and edit SysML models. |
| **SoI** *(System of Interest)* | The outer fence / front door | The main system you are building (e.g., `CommonCoreSystem`), separating inside parts from outside sensors. |
| **LRU** *(Line Replaceable Unit)* | A plug-in computer box | A physical aircraft avionics box a technician can swap out (`FMC`, `RDC`, `GPM`, `ACS`, `GDU`, `FCM`, `NMS`). |
| **Port Conjugation (`~`)** | Male plug -> Female socket | Sender ports send data **`out`** (`AlertPort`); receiver ports add a tilde **`~`** (`~AlertPort`) to flip it to **`in`**. |
| **DAL-A .. DAL-D** | Safety severity scale | **DAL-A** = catastrophic if it fails (needs 2 backup switches!). **DAL-D** = minor mechanic log (1 switch is fine). |
| **SPOF** | One cut wire kills everything | Single Point of Failure—when a critical `DAL-A` signal depends on just 1 network switch. |
| **TPM** | Engineering budgets | Tracked numbers with real units: Latency (`ms`), Mass (`kg`), Power (`W`), Temperature (`degC`), Availability (`%`). |
| **V-Model (`SRR -> SVR`)** | Plan -> Design -> Build -> Prove | Left side breaks specs into hardware; bottom builds the model; right side mathematically proves every left-side goal. |
| **RTM / ICD / N² Matrix** | 3 standard engineering spreadsheets | **RTM** = requirement checklist; **ICD** = wiring table; **N²** = who-talks-to-whom grid. |
| **Suspect Link** | "Hey, the spec changed!" alarm | Triggered when the English requirement text in Excel no longer matches the digital fingerprint saved in the model. |
| **Blast Radius** | Domino-effect map | Lists every downstream requirement, hardware box, wire, and test affected if one requirement changes. |

### World 2: Software & AI Terms Used in the Code
| Term | Everyday Analogy | What It Means Here |
| :--- | :--- | :--- |
| **Python & Rust** | Orchestra conductor + race car engine | Python glues everything together cleanly; Rust powers the two ultra-fast engines (`zen-engine` rules & `sysml-sdk` parser). |
| **React (`frontend/`)** | Interactive web dashboard | Builds the modern 3-pane **ModelHarness Studio** web app you click around in Chrome/Edge. |
| **JSON & YAML** | Structured forms & clean rulebooks | **JSON** stores strict data (`pilot1_signed.json`); **YAML** stores human-readable rulebooks (`packs/`). |
| **Real Parser / AST** | Reading grammar like a compiler | Instead of fragile search-and-replace ("regex"), `sysml-sdk` reads `.sysml` into a true tree of typed objects (an **AST**). |
| **3-Store RAG** | Open-book exam cheat sheet | Hands the AI 3 tiny reference sheets (Glossary, Existing Parts, Approved Examples) before reading English. |
| **SHA-256 Hash** | Tamper-proof wax seal / fingerprint | A 64-character unique fingerprint. Change even one comma and the fingerprint completely changes! |
| **CLI (`mh` / `cli.py`)** | Terminal remote control | Text commands you type in PowerShell (`screen`, `compile`, `check`, `diff`, `serve`, `watch`, `push-cameo`). |
| **REST API & MCP** | Waiter taking orders between apps | **REST** lets the React UI talk to Python (`localhost:8090`); **MCP** lets Python push models into an open Cameo app (`localhost:18740`). |

---

## 3. The Golden Rule: Why AI Is Kept Inside a Cage

If you ask ChatGPT directly to write a `.sysml` blueprint for an airplane, aerospace engineers immediately reject it for 4 reasons:
1. **Hallucinations:** AI invents fake keywords, forgets `~` receiver plugs, or mixes up milliseconds (`ms`) and seconds (`s`).
2. **Non-Determinism:** Ask twice and get two different designs—regulators demand repeatable, auditable tools.
3. **Dangerous Guessing:** Give an AI *"respond quickly"* and it happily invents `50 ms` out of thin air.
4. **Overwriting Human Work:** Engineers spend months perfecting Cameo diagrams and refuse tools that overwrite them.

**ModelHarness solves all four with one strict rule:**
- **AI is locked inside Layer 1 ONLY.** An explicit code firewall (`RAW_SYSML_LEAK_RE`) crashes immediately if the LLM ever tries to output SysML code.
- **Human Sign-Off sits in the middle (Gate 1).** Engineers review simple tables and lock them with a SHA-256 stamp.
- **Layers 2–5 use ZERO AI.** Run compilation 10 times on the same signed file and you get **10/10 bit-for-bit identical `.sysml` files**.

---

## 4. The 6-Station Factory (How Data Flows Start to Finish)

1. **Layer 0 — The Bouncer (`pipeline/quality_gate.py`, `reqif_loader.py`):** Pure Python, zero AI. Loads `.csv`, `.xlsx`, or OMG `.reqif`/`.reqifz`, maps real-world DOORS/Excel column headers automatically, and blocks vague words (*"quickly"*, *"safely"*, *"minimize"*) or missing metadata into the **Quarantine Queue** before AI ever sees them.
2. **Layer 1 — The Open-Book AI Reader (`pipeline/retriever.py`, `extractor.py`, `llm_adapter.py`):** **The ONLY AI step.** Uses **3-Store RAG** (Store 1: Approved Glossary, Store 2: Parts already in the model, Store 3: Approved Examples) + local Ollama or Enterprise API to turn English into a strict JSON card (`IntentBundle`), cached in SQLite and checked for ungrounded words.
3. **Gate 1 — The Human Inspector & Wax Seal (`pipeline/human_gate.py`):** Displays the AI's JSON as 4 clean editable tables. Any human edit requires a written rationale. Approving stamps the baseline with a tamper-proof **SHA-256** seal.
4. **Layer 2 — The YAML Rulebook (`pipeline/adt/`, `packs/*/rules/`):** Human-readable YAML decision tables compiled into GoRules Rust `zen-engine` JDM. Maps each claim to exact SysML v2 constructs. Unknown pattern? Never guesses—sends to Quarantine!
5. **Layer 3 — The Puzzle Assembler (`core/assembler.py`, `baseline_merger.py`):** Merges aliases (`"Flight Management Computer"` -> `FMC`), deduplicates shared hardware across multiple requirements, auto-wires unilateral boundary ports, and optionally merges into an existing Cameo `.sysml` file while preserving human-authored packages verbatim.
6. **Layer 5 — The Blueprint Printer (`core/emitter.py`):** Prints clean, canonical UTF-8 `.sysml` text in your choice of 3 notation styles (`vanilla`, `@metadata_tags`, `#semantic_dsl`)—as a single bundled file, modular package, or per-team owner shards.
7. **Layer 4 — The Strict Safety Inspector (`core/parser_adapter.py`, `validation/rules.py`):** Runs a mandatory **3-Stage Check** using the real Open-MBEE `sysml-sdk` parser:
   - *Stage 1:* Official OMG SysML v2 syntax parse (`MH-01`)
   - *Stage 2:* Deep Reference Walker catching silent broken pointers (`MH-02`)
   - *Stage 3:* 12 more engineering, wiring, redundancy, math, and provenance rules (`MH-03`..`MH-14`)

---

## 5. Follow ONE Real Requirement End-to-End (`REQ-FMC-001`)

From `tests/inputs/pilot1_reqs.csv`:
> **`REQ-FMC-001` (`DAL-A`, `Test`, Parent: `SYS-ALERT-001`):**  
> *"When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms."*

1. **Layer 0 (Bouncer):** Sees `shall`, measurable limit `200 ms`, valid `DAL-A` & `Test`, zero vague words -> **PASS** (tagged Event-Driven Compound).
2. **Layer 1 (AI Reader):** Grounded by Glossary (`FMC`, `CAS`, `LRU`), outputs clean JSON containing 4 linked claims: hardware entities (`FMC` 40 ms, `CAS` 60 ms), logical state (`SensorFailure`), directed `DAL-A` flow (`FailureAlert` via switches `ACS_A` & `ACS_B`), and latency budget (`<= 200 ms`). *Zero SysML syntax.*
3. **Gate 1 (Human Sign-Off):** Chief Systems Engineer checks the tables and seals `pilot1_signed.json` with SHA-256.
4. **Layers 2, 3, 5 (Deterministic Factory):** Rule `ADT-IF-003` maps the `DAL-A` flow to dual-channel ARINC 664 switches with base sender port (`AlertPort`) and conjugated receiver port (`~AlertPort`), then prints `Pilot1_FMC_CAS.sysml`.
5. **Layer 4 (Safety Inspector):** Parses with `sysml-sdk`, verifies `out -> ~in` plugs, verifies 2 disjoint switches (`ACS_A` & `ACS_B`), checks unit-aware math (`40 + 50 + 60 = 150 ms <= 200 ms`, **+50 ms margin**), checks full 4-chain traceability (`derive`, `allocate`, `satisfy`, `verify`), and stamps **12/12 PASS**!

---

## 6. Reading SysML v2 in 3 Minutes (4 Core Concepts)

Every `.sysml` file generated by ModelHarness has 4 tidy folders (`package`): `Requirements`, `Logical`, `Physical`, and `Verification`.
1. **Cookie Cutter vs. Cookie (`def` vs. usage):** `part def FMC :> LRU;` is the blueprint ("An FMC is a kind of LRU"); `part fmc : FMC;` is the real physical box installed in the jet.
2. **Plug vs. Socket (`Port` vs. `~Port`):** `FMC` has `port alertOutA : AlertPort;` (sends `out`). `CAS` has `port alertInA : ~AlertPort;` (the tilde `~` flips `out` into `in`). Plugging `out` into `out` triggers `MH-03`.
3. **Knock on the Front Door (`bind`):** External sensors outside the system boundary connect to a boundary port on the outer `SystemOfInterest`, which then delegates (`bind`) inside to the internal box. Bypassing the boundary triggers `MH-08`.
4. **The 4-Link Proof Loop:** `#derivation` (child -> parent spec) + `allocate` (logical function -> physical box) + `satisfy` (physical box -> requirement) + `verify` (formal test -> requirement).

---

## 7. All 14 Safety Rules Grouped Into 4 Easy Checklists

1. **Grammar & Links:** `MH-01` (valid SysML v2 syntax) · `MH-02` (every pointer resolves to a real element).
2. **Wiring & Plugs:** `MH-03` (correct `out -> ~in` conjugation) · `MH-04` (compatible message payload on both ends) · `MH-08` (external sensors enter through the system boundary).
3. **Safety, Math & Size:** `MH-07` (no unbound "paper math" constraints) · `MH-09` (`DAL-A`/`DAL-B` flows must have 2 independent switches; `DAL-D` single-switch allowed!) · `MH-10` (unit-aware math for `ms/s`, `kg/lb`, `W/kW`, `-55 degC <-> K`, and `%` availability) · `MH-11` (no orphan derived specs + stays under Cameo CE's 500-element cap).
4. **Traceability, Drift & Packs:** `MH-05` (100% forward satisfaction + backward anti-gold-plating) · `MH-06` (formal IADT `verify` case for every spec) · `MH-12` (`strict` mode: `@Provenance` & **Suspect Link** drift detection) · `MH-13` (pack slots & multi-edge closure) · `MH-14` (tier ordering & parent-child budget conservation).

> Every single rule has a real broken example file inside `tests/broken_models/` so you can test the auditor live!

---

## 8. The 4 Built-In Projects (Click & Explore 100% Offline)

1. **Flight Alert (`FMC -> CAS`):** 2 requirements, 12/12 PASS. Easiest project to understand first (`150 ms <= 200 ms`).
2. **ARINC 664 IMA Platform:** 7 interconnected requirements, 12/12 PASS. Proves multi-requirement deduplication and smart `DAL-D` single-switch exemption.
3. **Common Core Avionics (8 LRUs):** 9 tiered requirements (`L1 -> L2 -> L3`), 14/14 PASS, 225 semantic elements (`< 500` Cameo limit), 100% forward & reverse traceability. Checks latency (`ms`), mass (`22 <= 28 kg`), power (`130 <= 180 W`), cold soak (`-60 <= -55 degC`), and availability (`99.70% >= 99.5%`).
4. **Incoming Draft Specs (Quarantine Demo):** 7 rows (5 pass, 2 quarantined). Shows vague requirements (`"quickly and safely"`, `"minimize"`) caught and fixed inline before AI runs.

---

## 9. Visual Tour of the Repository Folders

| Folder / File | Plain-English Role |
| :--- | :--- |
| **`core/`** | Deterministic compiler heart: data schemas (`schemas.py`), YAML pack loader (`pack_loader.py`), puzzle assembler (`assembler.py`), Day-2 safe merger (`baseline_merger.py`), `.sysml` emitter (`emitter.py`), and real `sysml-sdk` parser (`parser_adapter.py`). |
| **`pipeline/`** | Left-side workflow: Layer 0 bouncer (`quality_gate.py`, `reqif_loader.py`), Layer 1 3-Store RAG + SQLite cache + AI adapter (`retriever.py`, `extraction_cache.py`, `llm_adapter.py`, `extractor.py`), Gate 1 tables (`human_gate.py`), and Layer 2 Rust `zen-engine` rule tables (`adt/`). |
| **`validation/`** | Right-side inspector: 14 rules (`rules.py`), 10-bucket smart diff (`semantic_diff.py`), domino-effect blast radius (`blast_radius.py`), 4-sheet Excel & HTML reports (`reports.py`), and 3 interactive SVGs (`svg_views.py`). |
| **`service/`** | Local Python HTTP web server (`api.py`) + Studio operations & What-If ECR simulator (`studio_ops.py`). |
| **`frontend/`** | Modern **ModelHarness Studio** 3-pane web app (React 19 + TypeScript + Vite), pre-built into `frontend/dist/` so Python serves it with zero Node needed at runtime. |
| **`ui/`** | Earlier 4-tab Streamlit Python workbench kept intact for `cli.py demo` and regression tests. |
| **`packs/` & `libraries/`** | Swappable YAML Governance Packs (`ears_incose_default/`, `structured_slot_profile/`) and reusable SysML v2 avionics libraries. |
| **`integrations/`** | `cameo_mcp_push.py` — validates and pushes `.sysml` models into an open Cameo project over MCP (port `18740`). |
| **`tests/` & `preflight_tests/`** | Automated test suites (83 verified tests), golden models, sample CSVs/JSONs, and 14 broken fault-injection `.sysml` files. |
| **`cli.py`** | Unified `mh` command-line entrypoint (`serve`, `screen`, `compile`, `check`, `diff`, `watch`, `push-cameo`, `demo`). |
| **`outputs/` & `scripts/`** | Generated Cameo `.sysml` bundles, Excel/HTML reports, plus presentation/video builder scripts. |
| **`docs/` & `*.md`** | Handbooks, PDFs (`ModelHarness_Beginners_Guide.pdf`, `ModelHarness_Demo_Presenter_Guide.pdf`, `ModelHarness_Complete_Guide.pdf`), architecture blueprints, and engineering guardrails (`AGENTS.md`). |

---

## 10. Your 5-Minute Hands-On Quickstart (Safe & 100% Offline)

Open a PowerShell terminal in the project folder and run **one command**:

```powershell
.\.venv\Scripts\python.exe cli.py serve --host 127.0.0.1 --port 8090
```

Then open **`http://127.0.0.1:8090`** in Chrome or Edge and try these 5 clicks (no LLM required!):
1. **Inspect a real avionics box:** On **Overview & TPMs**, look at the green/amber budget bars, then click **`gpmFlight`** in the left Explorer Tree to see its specs, ports, and code on the right.
2. **Click inside a live diagram:** Open **Diagrams & Matrices** -> click the **`rdcAirData`** box right inside the IBD diagram!
3. **See bad specs get blocked:** In the left sidebar, click **Incoming Draft Specs (Quarantine Demo)** to see vague sentences stopped before AI.
4. **Prove 0% AI randomness:** Reload **Common Core Avionics (8 LRUs)** -> open **Allocate & SysML** -> click **`5x Determinism Proof`** to see 5 identical SHA-256 hashes.
5. **Run the What-If Lab:** Open **Day-2 Audit & ECR Lab** -> run **Read-Only Audit** on `broken_mh03_backwards_conjugation.sysml` to catch the reversed plug bug, then switch to **What-If ECR & SPOF Simulator**, pick **`L2-CCS-005`**, change `145 ms` to `40 ms`, and click **`Simulate ECR Impact`**!

### Three Handy Terminal Commands to Try Next
```powershell
# Audit a model read-only
.\.venv\Scripts\python.exe cli.py check tests\golden\pilot1_fmc_cas.sysml --profile general

# Compare a clean model vs. a broken wiring model in plain English
.\.venv\Scripts\python.exe cli.py diff tests\golden\pilot1_fmc_cas.sysml tests\broken_models\broken_mh03_backwards_conjugation.sysml

# Run the automated test suite
.\.venv\Scripts\pytest.exe -v
```

### Which PDF Should I Read Next?
1. **`docs/ModelHarness_Beginners_Guide.pdf`** *(This guide)* — Start here to understand everything cleanly from zero.
2. **`docs/ModelHarness_Demo_Presenter_Guide.pdf`** *(9 pages)* — Use when preparing a confident 7-minute live demo + executive Q&A.
3. **`docs/ModelHarness_Complete_Guide.pdf`** *(38 pages)* — Deep technical reference handbook covering every schema, rule, CLI flag, and Cameo integration detail.
