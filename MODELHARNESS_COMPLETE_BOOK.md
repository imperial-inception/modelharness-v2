# The Complete Beginner-to-Mastery Guide to ModelHarness v2.1
## Plain-English Systems Engineering, Upgraded 3-Tier Cameo Studio Walkthrough, SysML v2, Aerospace Avionics, Governed Deterministic AI Pipeline & Live Demos

> **Welcome — How to Read This Handbook**
> This handbook is written so that **anyone**—a first-time student, a software engineer new to aerospace, a project manager, or a senior systems architect—can understand **ModelHarness v2.1** from absolute zero without drowning in jargon.
>
> Every chapter starts with a **plain-English everyday analogy**, walks you visually through **real screenshots of the upgraded 3-Tier Framed ModelHarness Studio UI**, and then connects straight to the **exact files, rules, SysML v2 models, and tests** inside the repository.
>
> **Choose Your Reading Path:**
> - **Brand-new beginner (15 minutes)?** Start with **Chapters 1–4** — everyday analogies, live UI tour with screenshots, aerospace basics, and reading SysML v2 like plain English.
> - **Systems / Safety Engineer evaluating governance?** Focus on **Chapters 5–8** — the strict AI boundary, 6-layer pipeline, all 14 formal rules (`MH-01`–`MH-14`), YAML Packs, Day-2 Cameo merge, and all 4 pilots.
> - **Developer or Tool Integrator?** Check **Chapters 9–10** — codebase map, CLI commands, CATIA Magic / Cameo 2026x import, and open-source MCP push.
> - **Presenting a Live Demo?** Jump straight to **Chapters 11–12** — updated click-by-click scripts for the new Studio UI, 20 tough audience Q&A, and a complete A–Z glossary.

---

## Table of Contents

- **Chapter 1:** What Is ModelHarness? *(Starting From Absolute Zero)*
- **Chapter 2:** Visual Guided Tour of the Upgraded ModelHarness Studio UI *(With Live Screenshots)*
- **Chapter 3:** Aerospace Avionics 101 *(Understanding the Systems Your Models Represent)*
- **Chapter 4:** Reading SysML v2 Like Plain English *(Line-by-Line Using a Real File)*
- **Chapter 5:** Why AI Must Be Caged — The 5 Guardrails & 6-Layer Pipeline *(Layer 0 → Layer 5)*
- **Chapter 6:** All 14 Formal Verification Rules Explained (`MH-01` Through `MH-14`)
- **Chapter 7:** Feature-by-Feature Engineering Deep Dive *(Why We Built Each Feature, Technical Internals & Worked Examples)*
- **Chapter 8:** Complete Walkthrough of All 4 Built-In Projects *(Pilots 1, 2, 3 & Quarantine Demo)*
- **Chapter 9:** Full Software Architecture, Codebase Map & CLI Reference
- **Chapter 10:** End-to-End SE Process, Private Requirements Prompts & Cameo MCP Automation
- **Chapter 11:** The Master Live Demo Playbook *(Updated for the New 3-Tier Framed UI)*
- **Chapter 12:** 20 Tough Questions Engineers Ask & Complete Plain-English A–Z Glossary

---

# Chapter 1: What Is ModelHarness? (Starting From Absolute Zero)

> **What You'll Learn in This Chapter**
> Why building safety-critical systems like airplanes requires formal engineering models (MBSE), what the famous "V-Model" actually means in plain English, how requirements are written so computers and humans agree on them, and what exact problem ModelHarness solves.

## 1.1 The Big Idea in One Sentence
**ModelHarness** turns structured engineering requirements (Excel spreadsheets, CSVs, or DOORS/ReqIF files) into **formally verified, traceable OMG SysML v2 architecture models**—and also acts as a **100% read-only safety auditor** for models exported from **CATIA Magic / Cameo 2026x**.

> **Everyday Analogy — Paper Roadmaps vs. Google Maps**
> Imagine planning a cross-country road trip using four disconnected items: a printed road map (PowerPoint diagram), handwritten driving rules (Word document), fuel calculations on a sticky note (Excel spreadsheet), and a separate checklist (test plan). If a bridge closes on Tuesday, **none of the other papers automatically update**.
>
> **MBSE (Model-Based Systems Engineering)** replaces those disconnected papers with **one live, computer-readable digital model**—just like Google Maps. Every requirement, function, hardware box, connector plug, wire, timing budget, and verification test is a **linked object** in one blueprint. Diagrams and reports are generated live from that model, and a computer can automatically check the wiring, verify the math, and compute the exact domino effect whenever a requirement changes.

## 1.2 Our Mission: What We Are Trying to Achieve (Before vs. After)
Before looking at any code or UI screens, understand **the exact real-world goal ModelHarness was built to achieve**.

In modern aerospace, defense, automotive, and robotics engineering, there is a painful **"Text-to-Formal-Model Chasm"**:
- Systems engineers spend **weeks** reading hundreds of derived requirement rows in IBM DOORS, Polarion, or Excel and manually re-typing every block, port, `~` conjugation, wire, math constraint, and verification test into CATIA Magic / Cameo—and then manually building Excel RTM, ICD, and N² spreadsheets on the side.
- Conversely, teams who try to shortcut this with raw ChatGPT / LLM prompts hit a brick wall: **hallucinated SysML syntax, broken wiring, silent guessing on vague requirements, zero repeatability, and overwritten Cameo diagrams.**

**What ModelHarness Achieves:** It bridges that chasm safely—accelerating formal SysML v2 modeling and continuous verification from **weeks down to seconds**, while remaining **100% deterministic, mathematically auditable for ARP4754A / DO-178C, and 100% non-destructive to CATIA Magic / Cameo.**

| Engineering Task | Before ModelHarness (Manual / Raw AI) | With ModelHarness v2.1 (Governed Deterministic Pipeline) |
| :--- | :--- | :--- |
| **Vague / Incomplete Specs** | Slip into modeling; raw AI silently invents numbers (`"quickly" → 50 ms`). | **Layer 0 Quarantine Gate** blocks defects *before* AI with exact remediation hints. |
| **Building SysML v2 Models** | 2–3 weeks of manual typing/drawing, or non-deterministic LLM guesswork. | **Bounded Layer 1 JSON + Gate 1 SHA-256 + Deterministic Layers 2–5** produce **10/10 bit-for-bit identical** `.sysml` in seconds. |
| **Catching Wiring & Unit Bugs** | Discovered months later in hardware lab testing (`out → out` pins, `s` vs `ms`, SPOFs). | **Layer 4 Open-MBEE `sysml-sdk` Auditor (`MH-01`–`MH-14`)** proves syntax, deep refs, `~` conjugation, parallel redundancy, and SI/affine math instantly. |
| **RTM, ICD & N² Deliverables** | Hand-maintained Excel tabs that go stale the moment a diagram changes. | **AST-Generated 4-Sheet Excel, HTML & Cameo SVGs** derived live from the parsed model. |
| **Day-2 Spec Changes (ECRs)** | Hours of manual impact meetings guessing which lab tests must re-run. | **What-If ECR Lab + BFS Blast Radius + `MH-12` Suspect Links** compute exact budget margins and V&V re-test scope in 1 click. |
| **Working With CATIA Magic** | Scripts overwrite manual diagrams; CE's 500-element cap gets blown silently. | **100% Read-Only Audit Sidecar**, **Lossless `--baseline` Merge**, live `<500` element tracking, and **Cameo MCP Push**. |

> **Honest Engineering Boundary — What ModelHarness Intentionally Does NOT Do**
> ModelHarness accelerates formal modeling **after** engineers derive architectural and interface requirements. It **never** invents hardware boxes out of vague business wishes, **never** lets an LLM write `.sysml` text, and **never** silently auto-fixes validation failures behind an engineer's back.

## 1.3 Why Building an Airplane Is Harder Than Building a Mobile App
When a mobile app has a bug, a developer ships a hotfix ten minutes later. Inside a commercial passenger jet:
- **500+ engineers** across 20 teams design sensors, flight computers, cockpit displays, power racks, cooling systems, and safety tests simultaneously.
- **10,000+ formal rules** (called **Requirements**) specify what every subsystem must do, how fast it must react (`<= 70 ms`), how heavy it can be (`<= 28 kg`), how cold it must survive at 40,000 feet (`-55°C`), and how it survives hardware failures mid-flight.
- **Regulators (FAA / EASA) demand mathematical proof** before an aircraft carries passengers:
  1. **Forward Traceability:** Every written requirement is actually satisfied by real designed hardware/software.
  2. **Backward Traceability (Anti-Gold-Plating):** No unrequested, mystery hardware or code was snuck into the design.
  3. **Interface Correctness:** Every wire connects matching signals and compatible plug directions (`out` → `~in`).
  4. **Quantitative Math Closure:** Every latency, mass, power, temperature, and availability budget adds up safely with explicit margins.
  5. **Formal V&V Closure:** Every requirement has a named verification test proving it works.

## 1.4 The Systems Engineering "V-Model" Made Simple
Every systems engineer works along a lifecycle shaped like the letter **V** (standardized in **ISO/IEC/IEEE 15288** and aerospace standard **ARP4754A**). You can view this live inside ModelHarness under **Diagrams → SE Vee**.

```mermaid
flowchart TB
    L1["LEFT WING (Top-Down Design)\nV-L1/L2: System & Subsystem Requirements\nGate: SRR - System Requirements Review"] --> L2
    L2["V-L3: Logical Functions & Modes\nWhat the system DOES, not which box does it\nGate: SFR - System Functional Review"] --> L3
    L3["V-L4: Physical Architecture & ICDs\nReal boxes (LRUs), plugs (Ports), wires (Flows)\nGate: PDR - Preliminary Design Review"] --> APEX
    APEX["BOTTOM APEX (Implementation)\nVerified SysML v2 Baseline Model\nGate: CDR - Critical Design Review"] --> R3
    R3["RIGHT WING (Bottom-Up Proof)\nV-R3: ICD, Redundancy & Budget Math\nDo plugs match? Do ms/kg/W add up?"] --> R2
    R2["V-R2: Traceability Closure\n100% Forward & 100% Reverse Trace"] --> R1
    R1["V-R1: Formal V&V & Provenance\nEvery requirement verified by IADT Test!\nGate: TRR/SVR - Test & System Verification"]
```

**How to Read the V-Model in 10 Seconds:**
- **Down the Left Wing (Design):** Start high-level (**What** the system must do) → define Logical Functions & Modes → assign them to Physical Boxes & Wires (**Which** computer runs it).
- **At the Bottom Apex (Build):** Synthesize the deterministic, SHA-256-sealed **SysML v2** model.
- **Up the Right Wing (Verify):** Each step on the Right mathematically proves the matching step across from it on the Left (`V-R3` proves wiring & budgets, `V-R2` proves 100% traceability, `V-R1` proves testing & provenance).

## 1.5 Two Modes on One Shared Core
ModelHarness is intentionally honest about what it does and never invents hardware out of vague wishes. It provides **two clean modes** built on one deterministic engine:
1. **Build Mode (Greenfield & Delta Acceleration):** Takes *already-derived* architectural/interface requirements (`.csv`, `.xlsx`, `.reqif`, `.reqifz`), screens out vague/incomplete specs, uses **bounded AI strictly to extract structured JSON**, lets a human engineer review & cryptographically sign off, and then **deterministically compiles** connected, validated `.sysml` models + Excel/HTML reports.
2. **Audit Mode (Day-2 CATIA Magic Sidecar):** Runs **100% read-only** on *any* `.sysml` file exported from CATIA Magic / Cameo 2026x to verify grammar, deep references, port conjugation, unit-aware math, redundancy, V-model closure, plain-English diffs, and Suspect Links—**never overwriting Cameo diagrams**.

## 1.6 Requirements Engineering 101: `shall`, EARS, Hierarchy & IADT
Before requirements enter any model, they follow four simple, universal rules:

1. **The Mandatory Word — `shall`:** In engineering contracts, **`shall`** means *mandatory*. Soft words like *"should"*, *"may"*, or *"will"* are not testable obligations.
2. **EARS Patterns (*Easy Approach to Requirements Syntax*):** Standard sentence templates remove ambiguity:
   - **Ubiquitous:** *"The `<System>` shall `<action>`."*
   - **State-Driven:** *"**While** operating in `<Mode>`, the `<System>` shall `<action>`."*
   - **Event-Driven:** *"**When** `<trigger occurs>`, the `<System>` shall `<action>` within `<limit>`."*
   - **Unwanted Behavior:** *"**If** `<fault occurs>`, then the `<System>` shall `<mitigation>`."*
   - **Complex (Compound):** *"**While** in `FlightMode`, **when** `FMC` detects a sensor failure, the `FMC` shall transmit `FailureAlert` to `CAS` within `200 ms`."*
3. **Banned Vague Words:** Words like *"quickly"*, *"safely"*, *"fast"*, *"efficiently"*, *"adequate"*, or *"robust"* without numbers are **rejected automatically** because no test engineer can write a pass/fail test for "quickly."
4. **Tiered Hierarchy (`L1 → L2 → L3`) & IADT Verification:**
   - **L1 (System):** Whole system as a black box (`<= 150 ms` end-to-end).
   - **L2 (Prime Item):** Major equipment slices derived from L1 (`<= 20 ms` acquire, `<= 145 ms` transport).
   - **L3 (Subsystem):** Detailed subsystem budgets derived from L2 (`<= 70 ms` guidance, `<= 75 ms` display).
   - **IADT — The 4 Official Ways to Prove a Requirement:** **I**nspection (visual/blueprint check), **A**nalysis (math/simulation), **D**emonstration (operate and observe), and **T**est (instrumented lab/flight measurements).

---

# Chapter 2: Visual Guided Tour of the Upgraded ModelHarness Studio UI

> **What You'll Learn in This Chapter**
> How to start ModelHarness Studio in 10 seconds, what every single window and toolbar button does in the upgraded **3-Tier Framed Cameo Workbench**, how to switch effortlessly between **Architectural Light** and **Obsidian Dark** modes, and a hands-on 2-minute exercise to master navigation immediately.

## 2.1 Launching Studio in 2 Simple Steps
From the `modelharness-v2/` project folder in PowerShell:

```powershell
# Start ModelHarness Studio (serves both the React UI and the REST API)
.\.venv\Scripts\python.exe cli.py serve --host 127.0.0.1 --port 8091
```
Then open **`http://127.0.0.1:8091`** in Chrome, Edge, or Firefox. *(Tip: `cli.py serve` defaults to port `8080`, or pass any free port such as `--port 8091` if `8080` is already used by another local tool.)*

## 2.2 Understanding the 3-Tier Framed Workbench Layout
ModelHarness Studio is designed like a precision desktop MBSE engineering workbench (inspired by **CATIA Magic / Cameo Enterprise Architecture** and modern engineering IDEs) using **3 clear visual depth tiers** so you always know *where you are* and *where each tool lives*:

- **Tier 0 — Structural Frame (Recessed Gutter):** Cool architectural steel-blue (Light) or deep obsidian (Dark) `7px` gutters visually separate every panel.
- **Tier 1 — Docked Tool Windows (`MODEL EXPLORER` & `PROPERTIES INSPECTOR`):** Clearly titled left/right side windows with aligned `34px` headers.
- **Tier 2 — Elevated Main Document Window:** Your wide primary workspace occupying ~78% of the screen, opening directly onto the live **Cameo-styled IBD Diagram**.

![ModelHarness Studio Upgraded 3-Tier Framed Workbench — Architectural Light IBD View](docs/images/ui_light_ibd.png)

### Every Region on Your Screen — Decoded in Plain English

| Screen Region | What You See | What It Does (Beginner Explanation) |
| :--- | :--- | :--- |
| **Row 1: Global Mode Bar** *(Top)* | `MH ModelHarness Studio v2.1` · **`Diagrams`** · **`Overview`** · **`Specs`** · **`Allocate`** · **`Audit & ECR`** · `Quick Jump Ctrl+K` · `Dark/Light` · `?` | Switches between the **5 major stages of engineering** (keys `1`–`5`), opens instant search (`Ctrl+K`), toggles Light/Dark theme, and opens the keyboard cheat sheet (`?`). |
| **Row 2: Model Context Strip** *(Below Row 1)* | `Model:` dropdown · `PASS 14/14` badge · `Pack:` · `Notation:` · `.sysml` / `Excel` / `HTML` · `Explorer` · `Inspector: Left` | Switches between the 4 built-in projects, shows the live validation verdict, changes Governance Pack or SysML v2 notation live, downloads deliverables, and toggles or moves panels. |
| **Left Top: `MODEL EXPLORER`** | `Containment` \| `Spec Tree` \| `Projects` + filter box + expandable folders (`01 Physical Architecture`, `02 Requirements`, `03 Logical Behavior`, `04 Verification Cases`) | Your model's folder tree—just like Cameo's Containment Tree. Filter anything instantly or click any box/requirement to inspect it. |
| **Left Bottom: `PROPERTIES INSPECTOR`** | `Properties` \| `Trace (N)` \| `SysML v2` + dock-right & close buttons | Live specification sheet for whatever you clicked! Shows the **2-column `Property / Value` grid**, conjugated ports (`out` vs `~in`), clickable trace chips, and syntax-highlighted **SysML v2 source** with `Wrap` and `Copy`. *(Press `]` to cycle: Bottom-Left → Right Side → Off!)* |
| **Center: Main Document Window** | Aligned `34px` header (`IBD Diagram`, `Req Trace`, `SE Vee`, `RTM`, `ICD`, `N² Matrix` + Scope & Zoom controls) over a subtle dot-grid drafting board | Your main engineering canvas—no clutter, no duplicate sidebars. Click **directly on any hardware block or TPM constraint** inside the SVG to inspect it! |
| **Bottom: Status Bar** | Live status message on left · `Elements: 225/500 \| Trace: 100%/100% \| TPM: 9/9 \| 14/14 Rules PASS` on right | Always-visible health summary showing progress, Cameo Community Edition 500-element budget, traceability coverage, TPM budget health, and rule count. |

## 2.3 Inside the Upgraded Cameo-Styled Diagrams & Obsidian Dark `N² Matrix`
When you click **`N² Matrix`** (or `RTM` / `ICD`) in the Main Document Window header—and optionally switch to **Obsidian Dark** mode via the top-right `Dark` button—every table sits inside a framed, padded engineering card with crisp cell borders, a **sticky `Source \ Target` left column**, high-contrast diagonal component pills, and clickable blue signal cells:

![ModelHarness Studio Obsidian Dark Mode — N² Component Interaction Matrix](docs/images/ui_dark_n2.png)

**How a Beginner Reads the `N² Matrix` in 5 Seconds:**
- **Diagonal boxes (`acsA`, `gpm`, `rdc`, `cas`):** The physical hardware components in the system. Click any diagonal box to inspect it in `PROPERTIES INSPECTOR`.
- **Shaded off-diagonal cells (e.g., row `gpm`, column `acsA` → `FlightAlert, MaintenanceLog`):** Means *Row (`gpm`) sends those signals TO Column (`acsA`)*! If a cell has `—`, no direct signal travels in that direction.
- **Look at `IBD Diagram` again (Figure 2.1):** Notice each block now displays its **live AST attribute compartment** right inside the box (`latency = 30 ms`, `mass = 6 kg`, `power = 55 W`), square white **Base Ports (`out`)** vs blue **Conjugated Ports (`~in`)**, and a chamfered OMG SysML pentagon header frame!

## 2.4 Exploring `Overview & TPMs` (Project Health at a Glance)
Click **`Overview`** (or press `2`) to see your system's executive readiness dashboard:

![ModelHarness Studio — Lifecycle Overview & Technical Performance Measures](docs/images/ui_overview_tpm.png)

- **Top Gate Strip (`GATE 1 · SRR` → `GATE 4 · TRR / SVR`):** Click any gate to jump directly to its engineering view.
- **4 KPI Cards:** Instant verdict (`PASS`), Forward/Reverse Traceability (`100% / 100%`), TPM Budgets (`9 / 9`), and Cameo 2026x 500-Element Budget (`225 / 500` semantic, `338` bundled).
- **Interactive TPM Budget Bars:** Green (`PASS`), amber (`TIGHT`—e.g. `67 ms <= 70 ms`, only `3 ms` margin!), and red (`OVER`). Clicking **any bar** immediately loads that exact `assert constraint` formula and traced requirement into `PROPERTIES INSPECTOR`!

## 2.5 Exploring `Specs & Quality` (The Quarantine Firewall in Action)
Switch `Model:` in Row 2 to **`Incoming Draft Specs (Quarantine Demo)`** (or click **`Specs`** / press `3`) to watch Layer 0 block vague or incomplete requirements **before AI ever touches them**:

![ModelHarness Studio — Specs & Quality Gate (Quarantine Hold Queue)](docs/images/ui_specs_quarantine.png)

- **Red Quarantine Cards (`REQ-BAD-001`, `REQ-BAD-002`):** Clearly highlight every banned vague word (`"quickly"`, `"safely"`, `"adequate"`, `"efficiently"`) and missing field (`dal`, `verification_method`, `owner`, `shall`) alongside plain-English fix instructions.
- **Beginner-Friendly Inline Repair:** Fix fields right inside the dropdowns, click **`Fill Valid Example`** to test a clean EARS sentence, and click **`Apply Fixes & Re-Screen`** to watch blocked rows clear to `0`!
- **`Preview 3-Store RAG` & `Extract Architecture`:** Inspect offline glossary/AST/example grounding citations before running Layer 1 bounded AI extraction.

## 2.6 The Other Two Primary Modes (`Allocate` & `Audit & ECR`)
- **Mode 4 — `Allocate` (Press `4`):** Gate 1 human review spreadsheets (`Blocks, Functions & Modes`, `Ports & Redundancy Fabric`, `Parametric Budgets`, `Anatomy Slots`), mandatory override rationale input, **`Approve & Build SysML v2`**, **`5x Determinism Proof`** (proves 5/5 identical SHA-256 hashes live!), and a full syntax-highlighted SysML v2 code viewer on the right.
- **Mode 5 — `Audit & ECR` (Press `5`):** Four engineering verification labs in one place:
  1. **Read-Only 14-Rule Audit:** Upload any Cameo `.sysml` file or test all **14 built-in fault-injection samples** (`broken_mh03_backwards_conjugation.sysml`, etc.).
  2. **What-If ECR & SPOF Lab:** Safely tighten a requirement threshold (`145 ms → 40 ms`) to preview red/green Word Diff, proposed budget margin, `MH-12` Suspect Link, and V&V Blast Radius—or simulate failing a switch (`ACS_B`) to prove `MH-09` SPOF detection!
  3. **10-Bucket AST Diff:** Plain-English comparison between any two `.sysml` models.
  4. **Cameo Folder Watch:** Point at your Cameo export folder and auto-audit every newly saved `.sysml` file read-only every 4 seconds.

## 2.7 Beginner's Keyboard & Navigation Cheat Sheet

| Shortcut | Action |
| :---: | :--- |
| **`Ctrl + K`** | Open **Quick Jump Command Palette** — type any block, requirement, TPM budget, project, or tab name and press `Enter` |
| **`1` – `5`** | Switch instantly between `Diagrams` (`1`), `Overview` (`2`), `Specs` (`3`), `Allocate` (`4`), and `Audit & ECR` (`5`) |
| **`[`** | Show or hide the **Model Explorer** panel |
| **`]`** | Cycle **Properties Inspector** position: `Bottom-Left` → `Right Side` → `Off` |
| **`?`** | Show / hide the Keyboard Shortcuts popup |
| **`Esc`** | Close any open modal or Quick Jump palette |

> **Try It Yourself (Your First 2-Minute Exercise!)**
> 1. Open **`http://127.0.0.1:8091`** — Pilot 3 (`Common Core Avionics`) loads directly onto the **IBD Diagram**.
> 2. Click directly on the yellow **`gpmFlight : GpmFlight`** box inside the diagram → watch `PROPERTIES INSPECTOR` update with `30 ms`, `6 kg`, `55 W`. Click its **`Trace (15)`** tab, then **`SysML v2`** tab to read the exact SysML v2 code!
> 3. Click **`N² Matrix`** in the canvas header, then click **`Dark`** in the top-right corner to inspect the Obsidian Dark matrix.
> 4. Press **`Ctrl + K`**, type `guidance`, and press `Enter` to jump straight to the tight `67 <= 70 ms` budget constraint!

---

# Chapter 3: Aerospace Avionics 101 (Understanding What Your Models Represent)

> **What You'll Learn in This Chapter**
> Plain-English explanations of the avionics hardware boxes (`CCR`, `GPM`, `RDC`, `ACS`, `FMC`, `CAS`), what safety levels (`DAL-A` through `DAL-D`) mean, why dual-channel switches prevent catastrophic failures, and how physical budgets with units work.

Your project's built-in pilots model **modern aircraft avionics**—the onboard computer network inside jets like the Boeing 787 or Airbus A350.

## 3.1 What Is IMA (Integrated Modular Avionics)?
In 1980s aircraft, every job had its own heavy metal box and miles of dedicated copper wiring. Modern jets use **IMA (Integrated Modular Avionics)**: modular computer blades mounted in shared cabinets, connected over a deterministic aerospace Ethernet fabric called **ARINC 664 Part 7 (AFDX)**.

| Acronym | Full Name | Everyday Analogy / Role Inside the Aircraft |
| :--- | :--- | :--- |
| **`CCR`** | **Common Computing Resource** | The rugged server rack/cabinet holding computing blades and managing rack weight (`kg`) and power (`W`). |
| **`GPM`** | **General Processing Module** | The "CPU brain" blade inside the cabinet that runs flight guidance and alert logic. |
| **`FMC`** | **Flight Management Computer** | The main flight navigation & sensor monitoring computer (used in Pilot 1). |
| **`RDC`** | **Remote Data Concentrator** | A rugged field translator near nose/wing sensors that converts raw probes (`AirDataSample`) into network packets (`AirDataFrame`). |
| **`ACS`** | **Avionics Core Switch** | A high-reliability aerospace network router (`ACS_A` and `ACS_B`) inside the network core. |
| **`ARS`** | **Avionics Remote Switch** | A physically separated switch (`ARS_Fwd`) in another aircraft bay for extra fault isolation. |
| **`CAS` / `GDU`** | **Crew Alerting System / Graphics Display Unit** | The cockpit screens that flash red/amber warnings (`FailureAlert`, `CrewAlertSymbology`) to pilots. |
| **`FCM`** | **Flight Control Module** | The computer receiving `GuidanceCommand` signals to steer flight surfaces (ailerons, elevator, rudder). |
| **`NMS` / `MaintenanceTerminal`** | **Network Management Server** | The ground mechanic's non-flight-critical health logger (`DiagnosticHealthLog`, `MaintenanceLog`). |
| **`AirDataSensor`** | **External Air Data Sensor** | Pitot/static probes mounted **outside** the avionics system boundary (`ExternalActor`) measuring airspeed and altitude. |

## 3.2 Safety Criticality: `DAL-A` Through `DAL-E` & `QM`
Aerospace certification standards (**ARP4754A / DO-178C**) grade every function by its **DAL (Design Assurance Level)**—how severe a failure would be mid-flight:

| Level | Failure Impact | Real Example in ModelHarness | Redundancy Rule (`MH-09`) |
| :---: | :--- | :--- | :--- |
| **`DAL-A`** | **Catastrophic** (loss of aircraft) | Flight Control (`GuidanceCommand`), Air Data (`AirDataFrame`), Crew Warnings (`FailureAlert`, `CrewAlertSymbology`) | **MUST have Dual-Redundant Disjoint Switches** (`ACS_A` + `ACS_B` or `ARS_Fwd`). Zero Single Point of Failure! |
| **`DAL-B`** | **Hazardous** (serious injury / severe workload) | Cold-soak survival (`RDC_AirData` at `-55°C`), critical backup functions | **Dual-Redundant Switches Required** on critical flows. |
| **`DAL-C`** | **Major** | Secondary navigation/utility links | Single channel allowed. |
| **`DAL-D`** | **Minor** | Mechanic health logs (`MaintenanceLog`, `DiagnosticHealthLog`) | **Single channel (`ACS_A` only) ALLOWED!** Zero false alarms. |
| **`DAL-E` / `QM`** | **No Safety Effect** | Cabin entertainment, quality-managed utilities | Single channel allowed. |

## 3.3 Why Dual-Channel Disjoint Switches Matter (SPOF Prevention)
> **Everyday Analogy — Two Bridges Across a River**
> If an ambulance must cross a river in an emergency (`DAL-A`), having **two lanes on the same bridge** (or crossing Bridge A and then Bridge B in series) still leaves you trapped if Bridge A collapses (**Single Point of Failure / SPOF**). You need **two completely separate bridges in parallel**!

- **BAD (SPOF):** `RDC → ACS_A → GPM` only, OR series chain `RDC → ACS_A → ACS_B → GPM`. Losing `ACS_A` kills 100% of air data.
- **GOOD (True Parallel Redundancy):** Path A (`RDC → ACS_A → GPM`) **AND** Path B (`RDC → ACS_B → GPM`). Even if `ACS_A` loses power completely, `ACS_B` keeps delivering `AirDataFrame` uninterrupted.
- ModelHarness rule **`MH-09`** mathematically verifies graph path-disjointness across every switch in the model!

## 3.4 Unit-Aware Quantitative Budgets (TPMs)
ModelHarness evaluates **Technical Performance Measures (TPMs)** using genuine scientific unit math—never naïve string comparison:
1. **Additive Rollups (`Latency`, `Mass`, `Power`):**
   - Pilot 1 latency: `FMC (40 ms) + ACS_A (50 ms) + CAS (60 ms) = 150 ms <= 200 ms` (**Margin `+50 ms`**).
   - Mixed units (`0.05 s + 40 ms`) convert automatically to SI base units (`90 ms`).
   - Pilot 3 cabinet: Mass `16 kg + 6 kg = 22 kg <= 28 kg` (`+6 kg`), Power `75 W + 55 W = 130 W <= 180 W` (`+50 W`).
2. **Worst-Case Envelope (`Temperature`):**
   - Temperatures do not add—`-60 degC <= -55 degC` passes with `+5 degC` margin, using proper **affine Kelvin conversion** (`K = °C + 273.15`)!
3. **Probabilistic Products (`Availability`):**
   - Series availability multiplies: `99.85% × 99.85% = 99.700225% >= 99.5%` (**Margin `+0.200225 pct`**).

---

# Chapter 4: Reading SysML v2 Like Plain English

> **What You'll Learn in This Chapter**
> The difference between SysML v1 and SysML v2, the 4 clean packages inside every ModelHarness file, the "Cookie Cutter" rule (`def` vs usage), how Port Conjugation (`~`) works like a wall plug and socket, and a plain-English walkthrough of real `.sysml` code.

## 4.1 SysML v1 vs. SysML v2
- **SysML v1 (Legacy):** Stored inside proprietary binary/XML `.mdzip` archives; hard to version-control in Git or validate outside expensive GUI tools.
- **SysML v2 (Modern OMG Standard, 2025/2026x):** Provides **both** clean human-readable **Textual Notation (`.sysml` files)** and **Graphical Diagrams** backed by the exact same formal metamodel (**KerML**). Because `.sysml` is plain text, Git, CI/CD, Open-MBEE `sysml-sdk`, and **CATIA Magic 2026x** all read the exact same source of truth!

## 4.2 The 4 Clean Packages & The "Cookie Cutter" Rule
Every compiled ModelHarness file is neatly partitioned into **4 sub-packages**:
1. **`package Requirements`** — What the system must do (`requirement`, `#derivation`, `@Provenance`).
2. **`package Logical`** — Genuine functions, operating modes/states, and signal payloads (`item def`, `state def`, `action def`). *(Architectural Hygiene: we never emit fake dummy "LogicalFMC" mirror boxes for every physical box!)*
3. **`package Physical`** — Hardware boxes, plugs/ports, wires, flows, budgets, allocations, and satisfaction links (`part`, `port`, `connect`, `bind`, `flow`, `assert constraint`, `allocate`, `satisfy`).
4. **`package Verification`** — Formal IADT test cases proving every requirement (`verification`, `verify`, `@VerificationSpec`).

> **Everyday Analogy — The Cookie Cutter (`def`) vs. Real Cookies (Usages)**
> - **`part def AlertCoreSwitch :> ACS;`** is a **cookie cutter (blueprint)**. The `:>` symbol means *"inherits from `ACS`"* (so it automatically inherits attributes like `processingLatency`).
> - **`part acsA : AlertCoreSwitch;`** and **`part acsB : AlertCoreSwitch;`** are **two real physical cookies (switches)** stamped from that blueprint!
> - **`:>>`** sets a specific value on one box: `attribute :>> processingLatency = 40 [ms];`.

## 4.3 Line-by-Line Walkthrough of Real `pilot1_fmc_cas.sysml`

### Excerpt 1: Requirements & Tamper-Evident `@Provenance`
```sysml
package Pilot1_FMC_CAS {
    private import ScalarValues::*;
    private import RequirementDerivation::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def FmcFailureAlertReq {
            doc /* When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms. */
        }

        requirement <'REQ-FMC-001'> fmcFailureAlertReq : FmcFailureAlertReq {
            @Provenance {
                req_id = "REQ-FMC-001";
                source_text_hash = "4ff4c0a7be3e...";
                approver_id = "chief_systems_eng";
                rationale = "Approved Pilot 1 compound trigger, directed flow, and 200 ms latency budget.";
            }
        }

        #derivation connection {
            end #original ::> sysAlertReq;
            end #derive ::> fmcFailureAlertReq;
        }
    }
```
- `<'REQ-FMC-001'>` stamps the official short requirement ID.
- `@Provenance` records who signed off, why, and the **SHA-256 fingerprint (`source_text_hash`)** of the exact English sentence—allowing **`MH-12`** to flag **Suspect Links** if the requirement text ever drifts later!
- `#derivation connection` formally links child `REQ-FMC-001` to parent `SYS-ALERT-001`.

### Excerpt 2: Port Conjugation (`Port` vs `~Port`) — Plug Into Socket!
> **Everyday Analogy — Power Plugs & Wall Outlets**
> You cannot plug a male power plug into another male power plug! In SysML v2, a `port def` defines a plug sending data **`out`**. Putting a tilde **`~`** (`~AlertPort`, called **Conjugation**) on the receiver flips **`out` → `in`**, turning it into the matching socket!

```sysml
    package Physical {
        port def AlertPort :> ARINC664Port {
            out item alert : FailureAlert;
        }

        part def FMC :> LRU {
            port alertOutA : AlertPort;      // SENDER: sends FailureAlert OUT
            port alertOutB : AlertPort;
        }

        part def CAS :> LRU {
            port alertInA : ~AlertPort;      // RECEIVER: tilde ~ flips out -> IN!
            port alertInB : ~AlertPort;
        }
```
If anyone forgets `~` on `CAS`, they wired an output to an output—and rule **`MH-03`** catches it instantly via the real `sysml-sdk` `ConjugatedPortTyping` AST node!

### Excerpt 3: System Boundary (`bind`), Flows, Math Budgets & 4-Chain Closure
```sysml
        part def AlertSystem :> SystemOfInterest {
            port sensorBoundaryIn : ~SensorFaultPort;
            part fmc : FMC { attribute :>> processingLatency = 40 [ms]; }
            part acsA : AlertCoreSwitch { attribute :>> processingLatency = 50 [ms]; }
            part cas : CAS { attribute :>> processingLatency = 60 [ms]; }

            bind sensorBoundaryIn = fmc.faultIn;
            connect fmc.alertOutA to acsA.alertIn;
            flow alertFlowChA of FailureAlert from fmc.alertOutA.alert to acsA.alertIn.alert {
                @FlowAssurance { dal = "DAL-A"; ChannelA = true; ChannelB = true; switchA = "ACS_A"; switchB = "ACS_B"; }
            }

            assert constraint alertLatencyCheck : AlertLatencyBudget {
                in actualLatency = fmc.processingLatency + acsA.processingLatency + cas.processingLatency;
                in maxLatency = 200 [ms];
            }
        }

        allocate logicalBehavior.detectSensorFailure to alertSystem.fmc;
        satisfy Requirements::fmcFailureAlertReq by alertSystem.fmc;

    package Verification {
        verification def VerifyFmcFailureAlert {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::fmcFailureAlertReq; }
        }
        verification verifyFmcFailureAlert : VerifyFmcFailureAlert;
    }
```
**The Complete 4-Chain Traceability Loop:**
1. **`derive`** links `REQ-FMC-001` → parent `SYS-ALERT-001`.
2. **`allocate`** assigns Logical action `detectSensorFailure` → Physical box `fmc`.
3. **`satisfy`** proves Physical box `fmc` fulfills `REQ-FMC-001`.
4. **`verify`** attaches Formal Test Case `VerifyFmcFailureAlert` (`Test`, `DAL-A`) → `REQ-FMC-001`.

---

# Chapter 5: Why AI Must Be Caged — The 5 Guardrails & 6-Layer Pipeline

> **What You'll Learn in This Chapter**
> Why letting an LLM write `.sysml` directly fails in real engineering, the 5 non-negotiable guardrails that make ModelHarness certifiable, and a step-by-step trace of a requirement flowing from Layer 0 through Layer 5.

## 5.1 Why Prompting an LLM to Write `.sysml` Directly Fails
When teams ask GPT/Claude/Llama to output `.sysml` code directly, four fatal problems appear immediately:
1. **Hallucinated Syntax & Broken Wiring:** LLMs invent invalid keywords, omit `~` conjugations, reference ports that don't exist, or confuse `s` with `ms`.
2. **Non-Determinism:** Running the same prompt twice produces slightly different files—unacceptable under aerospace certification (**DO-178C / ARP4754A**).
3. **Silent Guessing on Vague Specs:** Feed an LLM *"react quickly"* and it happily invents `50 ms` out of thin air.
4. **Destructive Overwrites:** Regenerating files wipes out months of hand-crafted CATIA Magic diagrams.

> **Everyday Analogy — The Certified Aerospace Factory**
> Think of ModelHarness as a **5-station certified factory**:
> - **Layer 0 (The Bouncer — No AI):** Rejects vague or incomplete orders at the front door into Quarantine.
> - **Layer 1 (The AI Intake Clerk — ONLY AI in the Factory):** Reads clean English and fills out a strict structured clipboard form (JSON). **Strictly forbidden from touching blueprints!**
> - **Gate 1 (The Chief Engineer's Signature):** A human reviews friendly spreadsheets, documents any changes, and stamps a tamper-evident **SHA-256 seal**.
> - **Layers 2, 3 & 5 (Precision CNC Machines — Zero AI):** Deterministic YAML rule tables + Rust `zen-engine` + Python compiler produce **10/10 bit-for-bit identical** `.sysml` blueprints.
> - **Layer 4 (The Independent Inspector — Real Rust Parser):** Parses the emitted `.sysml` with Open-MBEE `sysml-sdk` and audits all 14 safety & math rules.

### The 5 Non-Negotiable Architectural Guardrails (`AGENTS.md`)
1. **Strict AI Boundary:** LLMs run **only in Layer 1** to output strict Pydantic v2 JSON (`IntentBundle`). A hard regex firewall (`RAW_SYSML_LEAK_RE`) throws `SysMLBoundaryViolationError` if an LLM ever leaks SysML syntax!
2. **Zero AI in Layers 2–5:** Everything downstream of human sign-off is 100% deterministic Python + Rust (`zen-engine`, `sysml-sdk`), proven **10/10 bit-for-bit identical** via SHA-256.
3. **Quarantine Over Guessing:** Vague specs (Layer 0) or unknown patterns (Layer 2) go to the **Quarantine Queue**—never guessed.
4. **Real Parser Only (Zero Regex):** Every audit, diff, diagram, and Excel/HTML report reads the typed **Open-MBEE `sysml-sdk 0.3.1`** AST.
5. **Cryptographic Human Governance:** Every build requires Gate 1 review + SHA-256 baseline sealing (`SignedBaseline`).

```mermaid
flowchart TD
    IN["Input: CSV / Excel / OMG ReqIF (.reqif, .reqifz)"] --> L0
    L0["LAYER 0: Quality Screening Gate (Pure Python, No AI)\npipeline/quality_gate.py + reqif_loader.py\nSmart Column Mapper, EARS, Vagueness, Slots, SE-6 Rigor"]
    L0 -->|"Defective"| Q0["QUARANTINE QUEUE\nBlocked before AI! Guided dropdown fixes in UI"]
    L0 -->|"PASS"| L1
    subgraph AI["STRICT AI BOUNDARY (ONLY LLM IN SYSTEM)"]
        RAG["3-Store Purpose-Built RAG (pipeline/retriever.py)\nStore 1: Approved Glossary & Libraries\nStore 2: Live Active Model AST (sysml-sdk)\nStore 3: Approved Few-Shot Examples\n(BM25 offline default / Hybrid ChromaDB RRF)"]
        CACHE["Composite-Key SQLite WAL Cache\nSHA-256 of req + pack + store1_2"]
        L1["LAYER 1: Structured Intent Extractor\npipeline/extractor.py + llm_adapter.py\nOllama or Enterprise OpenAI-Compat -> Strict Pydantic JSON\n+ Deterministic Slot Grounding Verifier"]
        RAG --> L1
        CACHE <--> L1
    end
    L1 --> G1["GATE 1: Human Review & SHA-256 Sign-Off (pipeline/human_gate.py)\nEditable SE Tables, Mandatory Rationale on Override, SignedBaseline SHA-256"]
    G1 --> L2
    subgraph DET["100% DETERMINISTIC CORE (ZERO AI - 10/10 BIT-FOR-BIT IDENTICAL)"]
        L2["LAYER 2: Architecture Decision Tables (ADT)\npacks/*/rules/*.yaml -> compile_jdm.py -> Rust zen-engine JDM"]
        L2 -->|"Unmatched {}"| Q2["UNMAPPED_PATTERN Quarantine"]
        L2 -->|"ConstructDirectives"| L3["LAYER 3: Canonical Assembler (core/assembler.py)\nCanonicalize aliases, Deduplicate, Auto-wire ports, Math rollups"]
        L3 --> L5["LAYER 5: Multi-Projection Emitter (core/emitter.py)\nvanilla / @metadata_tags / #semantic_dsl, LF UTF-8 SHA-256, --baseline merge"]
        L5 --> L4["LAYER 4: 3-Stage Formal Validator (core/parser_adapter.py + validation/rules.py)\nStage 1: sysml-sdk Parse, Stage 2: Deep Ref Walker, Stage 3: MH-01..MH-14"]
    end
    L4 --> OUT["Deliverables: Cameo .sysml, 4-Sheet Excel, HTML, 3 SVGs, Diff, Blast Radius"]
```

## 5.2 Layer 0 — Deterministic Quality Screening (`pipeline/quality_gate.py`, `pipeline/reqif_loader.py`)
- Reads `.csv`, `.xlsx`, and **OMG ReqIF 1.2 (`.reqif` / `.reqifz`)** with built-in XML entity-bomb DoS protection (`SA-3`) and smart DOORS/Polarion column alias mapping (`Object Identifier` → `req_id`, `Safety Level` → `dal`, `Subsystem` → `owner`).
- Screens mandatory metadata, EARS pattern classification, compound multi-claim structure, banned vague words, strict pack anatomy triads (`[event_trigger, input_interface, response_timing]`), and `SE-6` DAL-A/B verification rigor advisories.

## 5.3 Layer 1 — Purpose-Built 3-Store RAG, SQLite Cache & Bounded AI (`pipeline/retriever.py`, `extractor.py`, `llm_adapter.py`)
Instead of dumping giant SysML grammar PDFs into a vector store, Layer 1 retrieves strictly from **3 curated precision stores**:
1. **Store 1 — Canonical Glossary & Libraries:** Maps human aliases (`"Flight Management Computer" → FMC`, `"Crew Alerting System" → CAS`) and boundary roles (`soi`, `internal`, `external`).
2. **Store 2 — Dynamic Active Model Index (`sysml-sdk`):** Indexes components, ports, and signals already defined in earlier requirements or an existing Cameo baseline so names stay 100% consistent across the whole batch.
3. **Store 3 — Approved Few-Shot Bank (`examples.yaml`):** Engineer-approved `(English → JSON)` examples preserving compound requirements.

- Runs offline with zero-dependency **`rank-bm25`** by default, or upgrades automatically to **Hybrid BM25 + ChromaDB MMR (RRF)** when `EMBEDDING_MODEL` is set in `.env`.
- **Composite-Key SQLite WAL Cache:** Keyed by `SHA-256(requirement || pack_sha256 || store1_2_digest || schema_version)`—instant cache hits on unchanged rows, automatic invalidation on any edit!
- **Dual-Provider AI Adapter:** Supports local **Ollama** (`qwen2.5-coder:14b` / `gemma4:12b`) OR any **Enterprise OpenAI-compatible API** via `.env`.
- **Post-Decode Grounding Check (`verify_slot_grounding`):** Flags any ungrounded invented token with `UNGROUNDED_SLOT` so human reviewers spot it immediately.

### Real Example: What Layer 1 Outputs (Pure Structured JSON — Zero SysML!)
Excerpt from [`tests/inputs/pilot1_signed.json`](tests/inputs/pilot1_signed.json):
```json
{
  "req_id": "REQ-FMC-001",
  "parent_req_id": "SYS-ALERT-001",
  "dal": "DAL-A",
  "verification_method": "Test",
  "source_text_hash": "4ff4c0a7be3e1e59a4562311a63931c96fb0e98e76dd12164a6c6f1883a01110",
  "claims": [
    {
      "claim_type": "entity",
      "name": "Flight Management Computer",
      "role": "internal",
      "library_type": "LRU",
      "processing_latency_ms": 40.0
    },
    {
      "claim_type": "interface_flow",
      "flow_id": "alertFlow",
      "source_entity": "Flight Management Computer",
      "target_entity": "Crew Alerting System",
      "payload": "FailureAlert",
      "verb": "transmit",
      "dal": "DAL-A",
      "port_type_name": "AlertPort",
      "channel_a_switch": "ACS_A",
      "channel_b_switch": "ACS_B",
      "is_boundary_crossing": false,
      "trigger_state": "SensorFailure"
    }
  ]
}
```

## 5.4 Gate 1 — Human Review Tables & SHA-256 Sealing (`pipeline/human_gate.py`)
Engineers never edit raw JSON. Gate 1 projects every bundle into 4 clean spreadsheets in the **Allocate** tab (`Blocks, Functions & Modes`, `Ports & Redundancy Fabric`, `Parametric Budgets`, `Anatomy Slots`). Editing any cell requires a non-empty **engineering override rationale**, and approving seals the immutable `SignedBaseline` with a **64-character SHA-256 hash**. Any tampering after sign-off immediately halts compilation (`BaselineSignatureError`).

## 5.5 Layers 2, 3, 5 & 4 — The 100% Deterministic Core
- **Layer 2 (`pipeline/adt/`):** Clean PR-reviewable YAML Decision Tables compiled via `compile_jdm.py` into **GoRules Rust `zen-engine` JDM** (~12 microseconds/rule). Supports `hit_policy: first` and `collect` (multi-edge rules). Unmatched patterns return `{}` and quarantine safely.

```yaml
table_id: dt_interfaces
claim_type: interface_flow
hit_policy: first

rules:
  - id: ADT-IF-003
    when:
      verb: '"transmit", "send", "forward", "publish", "distribute", "transport", "relay", "deliver"'
      dal: '"DAL-A"'
      is_boundary_crossing: 'false'
      has_dual_switches: 'true'
    then:
      rule_id: '"ADT-IF-003"'
      sysml_construct: '"arinc664_dual_channel_flow"'
      target_package: '"Physical"'
      conjugation_policy: '"sender_base_receiver_conjugated"'
      redundancy_policy: '"dual_channel_distinct_switches"'
      validation_tags: '"MH-03,MH-04,MH-09"'
```

- **Layer 3 (`core/assembler.py`):** Merges all requirements into one deduplicated `SemanticModelGraph`: resolves aliases (`"Flight Management Computer" → FMC`), keeps Logical/Physical hygiene clean, supports Black-Box SoI allocation (`SE-1`), auto-wires unilateral boundary ports across requirements (`SE-2`), and detects cross-requirement conflicts.
- **Layer 5 (`core/emitter.py`):** Emits canonical UTF-8 LF `.sysml` across 3 notation styles (`vanilla`, `metadata_tags`, `semantic_dsl`) and 3 export formats (Single-File Cameo Bundle, Modular + Shared Libraries `.zip`, or Federated Owner Shards).
- **Layer 4 (`core/parser_adapter.py`, `validation/rules.py`):** Runs **3 mandatory validation stages** inside a 16 MB Windows stack-safe worker thread with deterministic C-heap cleanup (`LoadedModel.close()`):
  1. **Stage 1:** Parse with Open-MBEE `sysml-sdk` + OMG Standard Library (`MH-01`).
  2. **Stage 2:** Deep Reference Walker inspecting every AST pointer (`MH-02`—catches silent `UnresolvedReference` defects that the raw parser doesn't raise until traversed!).
  3. **Stage 3:** Execute all semantic, wiring, math, redundancy, hierarchy, and provenance rules (`MH-03`–`MH-14`).

---

# Chapter 6: All 14 Formal Verification Rules Explained (`MH-01` Through `MH-14`)

> **What You'll Learn in This Chapter**
> Every single engineering check ModelHarness performs—translated into plain English—plus the real broken test models you can audit live in Studio to watch each rule catch defects red-handed.

| Rule ID | Official Name | What Bug It Catches (Plain English) | Real-World Risk If Missed | Profile |
| :---: | :--- | :--- | :--- | :---: |
| **`MH-01`** | **OMG SysML v2 Syntax** | Missing semicolons, mismatched braces, invalid SysML v2 grammar (`ToolkitError`). | CATIA Magic refuses to import the file. | General & Strict |
| **`MH-02`** | **Deep Reference Integrity** | Typing a part, port, or requirement to a name that doesn't exist (`UnresolvedReference`). | Silent red broken proxies inside Cameo. | General & Strict |
| **`MH-03`** | **Port Conjugation & Direction** | Wiring `out` to `out` (missing `~` on receiver) OR `~in` to `~in` (sender accidentally conjugated). | Two boxes transmitting into each other on the same pin! | General & Strict |
| **`MH-04`** | **Flow Endpoint & Payload Match** | Sending `MaintenanceLog` through a port typed for `FailureAlert`, or mismatched port defs. | Data corruption or bus runtime crash. | General & Strict |
| **`MH-05`** | **Requirement Satisfaction & Reverse Trace** | Requirement with zero `satisfy` links—plus **Reverse Trace (`SE-4`)** flagging untraced "gold-plated" hardware. | Missed customer capability or unapproved mystery hardware. | General & Strict |
| **`MH-06`** | **V-Model Verification Closure** | Requirement missing a `verify` case or using an invalid method outside IADT. | Regulators reject certification (no proof of test). | General & Strict |
| **`MH-07`** | **Bound Constraint Discipline** | Floating math constraints not wired to actual hardware attributes. | "Paper math" disconnected from real component numbers. | General & Strict |
| **`MH-08`** | **System Boundary Discipline** | External actor bypassing the `SystemOfInterest` boundary to wire directly to an internal LRU without `bind`. | Broken external ICD ownership and connector pinout. | General & Strict |
| **`MH-09`** | **DAL-Gated Redundancy (No SPOF)** | `DAL-A`/`DAL-B` flow routed through 0 switches, 1 switch, or series switches. *(Smartly exempts `DAL-C`/`D`/`E`/`QM`!)* | Single switch outage wipes out flight controls! | General & Strict |
| **`MH-10`** | **Unit-Aware Quantitative Budgets** | Evaluates every `assert constraint` with SI + affine units (`ms/s`, `kg/lb`, `W/kW`, `degC/K`, `pct*pct`) and exact margin. | Missed deadline (`220 > 200 ms`), overweight or overheating rack. | General & Strict |
| **`MH-11`** | **Derivation & Scale Hygiene** | Orphan derived requirements missing parent `#derivation`, OR element count exceeding Cameo CE's 500-element cap. | Untraceable scope creep or Cameo CE refusal to load. | General & Strict |
| **`MH-12`** | **Provenance & Suspect Links** | Missing `@Provenance` metadata OR `source_text_hash` no longer matching the requirement CSV/ReqIF text. | Silent requirement drift—blueprint no longer matches contract! | **Strict Only** |
| **`MH-13`** | **Pack Anatomy & Multi-Edge Closure** | Missing mandatory pack anatomy slots/triads or missing multi-edge traceability (`allocate`, `satisfy`, `refine`, `verify`). | Incomplete event-triggered specs slipping into design. | Pack-Active |
| **`MH-14`** | **Hierarchy Ordering & Conservation** | Child claiming higher tier than parent (`L1` under `L3`) OR child relaxing a parent budget envelope. | Subsystem silently violates parent system guarantee. | Pack-Active |

### `general` vs. `strict` Profiles Made Simple
- **`general` profile:** Use on **any hand-authored Cameo `.sysml` export** created outside ModelHarness (skips `@Provenance` `MH-12` cleanly while enforcing `MH-01`–`MH-11`).
- **`strict` profile:** Use on **governed ModelHarness baselines** and **Suspect Link audits** (enforces all rules including cryptographic `source_text_hash` verification).

### Live Broken Models You Can Test in `Audit & ECR` (`tests/broken_models/`)
For example, [`broken_mh03_backwards_conjugation.sysml`](tests/broken_models/broken_mh03_backwards_conjugation.sysml) compiles with **zero syntax errors**, yet wires `out → out`:
```sysml
part def FMC :> LRU { port alertOut : AlertPort; }    // out item alert : FailureAlert
part def CAS :> LRU { port alertIn : AlertPort; }     // BUG: missing ~ conjugation!
```
ModelHarness's AST validator catches `MH-03 ERROR (direction_mismatch)` immediately and marks the Excel ICD row `[MISMATCH] out -> out`. All 14 fault models are pre-loaded in Studio's **Audit & ECR → Read-Only 14-Rule Audit** dropdown (`broken_mh01` through `broken_mh12`, including mixed-unit overflow and single-switch SPOF)!

---

# Chapter 7: Feature-by-Feature Engineering Deep Dive (Why We Built It, Technical Internals & Worked Examples)

> **What You'll Learn in This Chapter**
> The engineering rationale behind **every major capability** inside ModelHarness v2.1. For each of the 9 core features, you will see: (1) **Why we built it** (the real industry failure it prevents), (2) **How it works technically under the hood** (exact modules, algorithms, AST structures, and formulas), and (3) **A concrete worked technical example** showing exact inputs, step-by-step execution, and outputs.

---

## 7.1 Feature 1 — Layer 0 Quality Gate, Smart Column Mapper, Anatomy Triads & ReqIF Security
*Modules: [`pipeline/quality_gate.py`](pipeline/quality_gate.py), [`pipeline/reqif_loader.py`](pipeline/reqif_loader.py)*

> **Why We Built This Feature**
> In real aerospace and defense programs, requirement exports from IBM DOORS, Polarion, or Excel never share identical column headers, often contain untestable buzzwords (*"quickly"*, *"safely"*, *"robust"*), and frequently omit mandatory fields like DAL or verification method. Passing defective text straight to an LLM guarantees silent hallucinations. Additionally, raw OMG ReqIF XML files from external suppliers can harbor XML Entity Expansion ("Billion Laughs") denial-of-service payloads.

> **Technical Mechanism Under the Hood**
> - **Smart Alias Mapping (`detect_column_mapping`):** Normalizes arbitrary header labels (`Object Identifier` → `req_id`, `Derived From` → `parent_req_id`, `Requirement Text` → `text`, `Safety Level` → `dal`, `Subsystem` → `owner`) deterministically before screening.
> - **Pure-Python Screening (Zero AI):** Checks mandatory metadata, active `shall` imperative, EARS clause classification, pack-defined vague-word blacklists, `SE-6` assurance rigor advisories (flagging `DAL-A`/`B` quantitative specs mistakenly assigned `Inspection`), and `strict`-mode **co-required anatomy triads** (e.g., an event-triggered functional requirement must provide `[event_trigger, input_interface, response_timing]`).
> - **ReqIF XXE Firewall (`SA-3`):** Inspects raw `.reqif`/`.reqifz` byte streams for `<!DOCTYPE` or `<!ENTITY` declarations and aborts with `ReqIFSecurityError` *before* handing XML to `xml.etree.ElementTree`.

> **Worked Technical Example (Catching & Repairing Bad Specs Before AI)**
> - **Input Row (`REQ-BAD-002` from `demo_mixed_reqs.csv`):**
>   `text = "The flight system should minimize latency efficiently and adequately."` | `dal = ""` | `verification_method = "Review"` | `owner = ""`
> - **Layer 0 Computation:** Missing `shall` (`shall_imperative`), 3 blacklisted vague terms (`minimize (unbounded)`, `efficiently`, `adequately`), invalid IADT method (`Review` not in `{Inspection, Analysis, Demonstration, Test}`), missing `dal` and `owner`.
> - **Output:** Routed to **Quarantine Hold Queue** (`passed = False`, blocked from reaching Layer 1 AI) with exact remediation hints. Once repaired in Studio (`"When FMC detects SensorFailure through FaultPort, the FMC shall transmit FailureAlert to CAS within 100 ms."`, `DAL-A`, `Test`, `Avionics_SE`), re-screening yields `passed = True` and unlocks Layer 1!

---

## 7.2 Feature 2 — Purpose-Built 3-Store RAG, SQLite WAL Cache & AI Boundary Firewall
*Modules: [`pipeline/retriever.py`](pipeline/retriever.py), [`pipeline/extraction_cache.py`](pipeline/extraction_cache.py), [`pipeline/llm_adapter.py`](pipeline/llm_adapter.py), [`pipeline/extractor.py`](pipeline/extractor.py)*

> **Why We Built This Feature**
> Teams that dump a 1,000-page SysML v2 PDF into a generic vector database still get syntax hallucinations and inconsistent component names across requirements (`"Flight Management Computer"` in Req 1 vs. `"FMC"` in Req 4). Furthermore, calling an LLM repeatedly on unchanged requirements wastes minutes and risks output drift—and without an explicit firewall, LLMs occasionally try to output raw SysML code snippets inside JSON fields.

> **Technical Mechanism Under the Hood**
> - **3 Curated Stores (Zero Grammar PDFs):**
>   1. **Store 1 (Glossary & Libraries):** Canonical IDs, human aliases, boundary roles (`soi | internal | external`), and library base types.
>   2. **Store 2 (Dynamic Active Model AST):** Live symbols parsed via `sysml-sdk` from earlier requirements in the batch or an existing Cameo baseline.
>   3. **Store 3 (Approved Few-Shot Bank):** Curated `(English → IntentBundle JSON)` compound examples.
> - **Retrieval Engine:** Zero-dependency offline **`rank-bm25`** by default; automatically upgrades to **Hybrid BM25 + ChromaDB MMR** fused via **Reciprocal Rank Fusion** (`score(d) = Σ 1 / (60 + rank(d))`) whenever `EMBEDDING_MODEL` is configured.
> - **Composite-Key SQLite WAL Cache:** Computes `cache_key = SHA-256(req_row || pack_sha256 || store1_2_digest || schema_version)`. Editing a single requirement word or YAML pack rule automatically invalidates only the affected cache keys.
> - **Dual Defenses Against Hallucination:** `RAW_SYSML_LEAK_RE` immediately raises `SysMLBoundaryViolationError` if SysML syntax leaks into LLM output, and `verify_slot_grounding()` verifies every extracted slot token against the raw requirement text + Store 1/2 glossary, tagging ungrounded guesses as `UNGROUNDED_SLOT`.

> **Worked Technical Example (Grounding + Cache Hit + Hallucination Catch)**
> - **Input:** `REQ-FMC-001` referencing `"Flight Management Computer"` and `"Crew Alerting System"`.
> - **Step 1 (RAG):** Store 1 retrieves `FMC` (`aliases: ["Flight Management Computer"]`, `role: internal`, `type: LRU`) and `CAS` (`role: internal`, `type: LRU`); Store 3 retrieves a compound event-trigger example. Citations are logged directly in `IntentBundle.rag_citations` for Gate 1 visibility.
> - **Step 2 (Cache & Firewall):** Run #1 calls Ollama (`temperature=0`, strict JSON Schema) and writes the validated `IntentBundle` to `.cache/extractions.sqlite3`. Run #2 hits the exact composite SHA-256 key in `< 1 ms` (`cache_hits_delta = 1`).
> - **Step 3 (Grounding Catch):** If an LLM hypothetically hallucinates `"port_type_name": "QuantumHyperBus"` when `"QuantumHyperBus"` appears neither in the requirement text nor in Store 1/2, `verify_slot_grounding()` automatically appends `UNGROUNDED_SLOT:input_interface` to `ambiguity_flags` so the human reviewer sees an amber alert in Gate 1!

---

## 7.3 Feature 3 — Gate 1 Bidirectional SE Tables & Cryptographic SHA-256 Baseline Sealing
*Modules: [`pipeline/human_gate.py`](pipeline/human_gate.py), [`core/schemas.py`](core/schemas.py)*

> **Why We Built This Feature**
> No aerospace chief engineer will sign off on a 400-line nested JSON file during a Preliminary Design Review (PDR), and safety regulators require tamper-evident proof of *who* approved an architectural allocation, *when*, and *why* any AI extraction was overridden.

> **Technical Mechanism Under the Hood**
> - **Bidirectional Projection:** `Gate1Session.bundle_to_se_tables()` flattens every `IntentBundle` into 4 clean engineering spreadsheets (`Blocks/Functions/Modes`, `Ports/Flows/Switches`, `Parametric Budgets`, `Anatomy Slots`); `apply_se_tables_edit()` reconstructs strictly validated Pydantic objects and **rejects any edit lacking a non-empty `override_rationale`** (`BaselineSignatureError`).
> - **Tamper-Evident Sealing (`SignedBaseline.seal()`):** Serializes all approved bundles (`frozen=True`, `strict=True`, `extra="forbid"`) into canonical key-sorted JSON and stamps a 64-character `bundle_sha256` alongside `pack_id`, `pack_sha256`, `reviewer_id`, `timestamp`, and `rationale`. Before Layer 2 starts, `assert_valid_signature()` recomputes the hash and halts immediately on any mismatch.

> **Worked Technical Example (Override Governance & Tamper Detection)**
> - **Scenario:** In Studio's **Allocate** tab, the reviewer edits `FMC` processing latency from `40` → `45` ms.
> - **Result 1 (Audit Trail):** UI badge immediately switches from green `SHA-256 Locked` to amber `1 Unsaved Edit — Re-Seal`, requiring a rationale (e.g., *"Updated from vendor Rev C datasheet"*). Clicking **Approve & Build SysML v2** generates a new 64-char `bundle_sha256`.
> - **Result 2 (Tamper Proof):** If someone later opens `pilot1_signed.json` in Notepad and secretly changes `45` back to `40` without re-sealing, `cli.py compile` recomputes the SHA-256, detects the mismatch, and immediately aborts with `BaselineSignatureError`!

---

## 7.4 Feature 4 — Declarative YAML Governance Packs & Rust `zen-engine` Decision Tables
*Modules: [`core/pack_loader.py`](core/pack_loader.py), [`pipeline/adt/compile_jdm.py`](pipeline/adt/compile_jdm.py), [`pipeline/adt/engine.py`](pipeline/adt/engine.py), `packs/`*

> **Why We Built This Feature**
> Hardcoding avionics mapping rules inside Python `if/elif` chains makes rules impossible for non-coding systems engineers to audit in pull requests—and forces a full software rewrite whenever a company applies the tool to a new domain (satellites, EVs, robotics, or medical devices).

> **Technical Mechanism Under the Hood**
> - **Mechanism vs. Policy Separation:** Every domain's safety levels, vague words, hierarchy tiers, conservation laws, glossary aliases, and SysML mapping rules live declaratively in `packs/<pack_id>/` (protected against path traversal `SA-2` and SHA-256 fingerprinted).
> - **YAML → GoRules Rust `zen-engine`:** `compile_jdm.py` compiles human-readable YAML tables (`01_entities.yaml` .. `05_relationships.yaml`) into JDM JSON evaluated natively in Rust (~12 µs/rule), supporting both `hit_policy: first` (single best construct) and `hit_policy: collect` (multiple traceability edges firing together). Unmatched patterns return `{}` and raise `UnmappedPatternError` (Quarantine)—zero guessing.

> **Worked Technical Example (DAL-Gated Routing + Zero-Code Spacecraft Portability)**
> - **Avionics Example (`02_interfaces.yaml`):**
>   - Input 1: `{verb: "transmit", dal: "DAL-A", is_boundary_crossing: false, has_dual_switches: true}` → fires **`ADT-IF-003`** → emits `arinc664_dual_channel_flow` (`ChannelA` + `ChannelB`, `MH-09` enforced).
>   - Input 2: `{verb: "publish", dal: "DAL-D", is_boundary_crossing: false, has_dual_switches: false}` → fires **`ADT-IF-007`** → emits `arinc664_single_channel_flow` (`single_channel_exempt`).
> - **Zero-Code Third-Domain Proof (`test_vr2_zero_code_third_domain_spacecraft_thermal_and_power_pack_portability`):** Creating a brand-new YAML folder for a **Spacecraft Thermal & Electrical Power** domain (`Mission → Spacecraft → Payload`, `-135 degC` cryogenic survival + bus `W` power conservation) compiles and passes all 14 validation rules with **zero Python edits**!

---

## 7.5 Feature 5 — Canonical Multi-Requirement Assembler, Hygiene & Unilateral Port Auto-Wiring (`SE-2`)
*Modules: [`core/assembler.py`](core/assembler.py)*

> **Why We Built This Feature**
> Compiling requirements one-by-one produces fragmented mini-models with duplicate `part def` declarations (`FMC`, `FMC_1`, `FlightManagementComputer`) and fails when real-world interface specifications split sender and receiver statements across two different requirement documents. Additionally, creating a fake "Logical" duplicate box for every physical hardware unit clutters diagrams and burns through CATIA Magic Community Edition's 500-element cap.

> **Technical Mechanism Under the Hood**
> - **Canonical Graph Merging (`SemanticModelGraph`):** Resolves every alias via Store 1 into one canonical `EntityNode`, deduplicates ports/flows, keeps `Logical` strictly to genuine behaviors/states/items (`allocate`d onto `Physical` blocks), and supports `SE-1` black-box SoI satisfaction.
> - **Unilateral Boundary Auto-Wiring (`SE-2`):** Tracks open unilateral `transmit`/`output` ports (sender known, receiver unspecified) and unilateral `receive`/`input` ports (receiver known, sender unspecified). When both match on `port_type_name` or `payload`, Layer 3 deterministically pairs them into a complete conjugated connection + directed flow across requirements!

> **Worked Technical Example (Cross-Requirement Auto-Wiring)**
> - **Requirement A (Sensor Spec):** *"The `RDC` shall transmit `NavStateFrame` via `NavStatePort`."* *(No receiver named!)*
> - **Requirement B (Compute Spec):** *"The `GPM` shall receive `NavStateFrame` via `NavStatePort`."* *(No sender named!)*
> - **Assembler Result:** Layer 3 detects the matching unilateral `NavStatePort` / `NavStateFrame` pair across Requirements A & B, emits base `NavStatePort` on `RDC`, conjugated `~NavStatePort` on `GPM`, and automatically wires `connect rdc.navStateOut to gpm.navStateIn` + `flow of NavStateFrame`—producing one cohesive architecture!

---

## 7.6 Feature 6 — Multi-Projection Canonical Emitter & Lossless Day-2 Cameo Merge
*Modules: [`core/emitter.py`](core/emitter.py), [`core/baseline_merger.py`](core/baseline_merger.py)*

> **Why We Built This Feature**
> Three painful operational problems stop MBSE tools from surviving past Day 1: (1) different programs mandate different SysML v2 notation profiles (`vanilla` vs. `@metadata` vs. `#semantic_dsl`), (2) Windows CRLF (`\r\n`) vs. Linux LF (`\n`) breaks deterministic SHA-256 hashes, and (3) re-compiling after a Day-2 requirement update normally overwrites custom packages engineers built inside CATIA Magic.

> **Technical Mechanism Under the Hood**
> - **3 Projections from 1 Graph:** `core/emitter.py` renders the exact same neutral `SemanticModelGraph` into `vanilla`, `metadata_tags`, or `semantic_dsl`, normalized to canonical UTF-8 LF (`write_canonical_utf8_lf`), guaranteeing **10/10 bit-for-bit identical SHA-256** hashes across OSes. Also supports `--bundle` (1-click Cameo CE import) and `--partition-by owner` (team-sharded Git files).
> - **Byte-Accurate Lossless Merger (`SA-5`):** `extract_unmanaged_slices()` locates all human-authored packages outside ModelHarness's managed sections (`Requirements`, `Logical`, `Physical`, `Verification`) using exact byte-offset slicing across both CRLF and LF, merges only delta requirement changes, and re-injects human packages verbatim with mathematical **idempotency**: `SHA256(merge(merge(B, D), D)) == SHA256(merge(B, D))`.

> **Worked Technical Example (3 Live Projections + Preserving Custom Cameo Work)**
> - **Same `gpmFlight` part emitted across all 3 notations (toggle live in Row 2 `Notation:` dropdown):**
>   - `vanilla`: `part gpmFlight : GpmFlight { attribute :>> processingLatency = 30 [ms]; }`
>   - `metadata_tags`: `part gpmFlight : GpmFlight { @ResourceArtifact; attribute :>> processingLatency = 30 [ms]; }`
>   - `semantic_dsl`: `#resourceArtifact part gpmFlight : GpmFlight { attribute :>> processingLatency = 30 [ms]; }`
> - **Day-2 Lossless Merge:** Suppose a thermal engineer adds `package UserExtensions { part thermalBracket; }` inside Cameo and exports `cameo_rev2.sysml`. Running `cli.py compile delta_signed.json --baseline cameo_rev2.sysml` updates the changed requirement while keeping `package UserExtensions { part thermalBracket; }` **100% untouched, byte-for-byte**!

---

## 7.7 Feature 7 — 3-Stage Open-MBEE `sysml-sdk` Auditor (Deep Refs, Conjugation, Graph SPOF & Affine Unit Math)
*Modules: [`core/parser_adapter.py`](core/parser_adapter.py), [`validation/rules.py`](validation/rules.py)*

> **Why We Built This Feature**
> Regex linters fail on nested SysML v2 syntax. Even more subtly, during preflight testing we discovered that Open-MBEE `sysml-sdk 0.3.1` catches grammar errors on load **but loads unresolved type references silently until traversed**. Meanwhile, naive switch-count rules can be fooled by two switches wired in *series* (which is still a Single Point of Failure!), and naive unit multipliers compute completely wrong temperatures when comparing Celsius (`degC`) to Kelvin (`K`).

> **Technical Mechanism Under the Hood**
> - **Stage 1 & 2 AST Hygiene:** Wraps every Rust `sysml-sdk` parse inside a **16 MB Windows thread stack** (`threading.stack_size(16 * 1024 * 1024)`) with deterministic C-heap session cleanup (`LoadedModel.close()`), followed by a recursive **Deep Reference Walker** checking every `ownedTyping`, port, flow, connection, allocation, and requirement target for `UnresolvedReference` (`MH-02`).
> - **AST Port Conjugation (`MH-03`):** Inspects real `ConjugatedPortTyping` nodes—never text search—to guarantee base `out` connects only to conjugated `~in`.
> - **Graph Cut-Vertex SPOF Proof (`MH-09`):** Builds a directed connectivity graph per `DAL-A`/`DAL-B` flow and tests whether removing **any single switch node** disconnects source from destination! Smartly exempts `DAL-C`/`D`/`E`/`QM` flows so maintenance links never trigger false alarms.
> - **SI + Affine Unit Math Engine (`MH-10`):** Evaluates `assert constraint` expressions using `UnitSpec(scale, offset)` where `v_base = v × scale + offset`—handling linear conversions (`ms ↔ s`, `kg ↔ lb`, `W ↔ kW`, `MBps ↔ Mbps`), affine temperature offsets (`K = °C + 273.15`), bilateral ranges (`100 +/- 5 ms`), and probabilistic series products (`pct × pct`).

> **Worked Technical Examples (4 Real Bugs & Proofs Caught Mathematically)**
> 1. **Stage 2 Deep Reference (`MH-02`):** `port badPort : GhostPort;` loads with 0 syntax errors in Stage 1, but Stage 2 dereferences `badPort.ownedTyping` → catches `UnresolvedReference("GhostPort")` → **FAIL (`MH-02`)**.
> 2. **Graph SPOF (`MH-09`):**
>    - Series chain `FMC → ACS_A → ACS_B → CAS` has 2 switches, yet removing `ACS_A` leaves **0 paths** → **FAIL (`MH-09` SPOF!)**.
>    - Parallel paths `RDC → ACS_A → GPM` AND `RDC → ACS_B → GPM` survive removing either switch → **PASS (`MH-09`)**.
>    - `DAL-D` flow `GPM → ACS_A → NMS_Server` uses 1 switch → **PASS (DAL-D exempt!)**.
> 3. **Mixed SI + Affine + Product Math (`MH-10`):**
>    - Mixed timing: `0.05 [s] + 40 [ms] + 60 [ms]` → `50 + 40 + 60 = 150 ms <= 200 ms` (**Margin `+50 ms`, PASS**).
>    - Affine cold-soak: `-60 [degC] <= -55 [degC]` → `213.15 K <= 218.15 K` (**Margin `+5 K / +5 degC`, PASS**).
>    - Availability product: `99.85 [pct] * 99.85 [pct]` → `0.9985 × 0.9985 = 99.7002% >= 99.5%` (**Margin `+0.2002%`, PASS**).

---

## 7.8 Feature 8 — Day-2 Change Intelligence: 10-Bucket AST Diff, BFS Blast Radius & What-If ECR Lab
*Modules: [`validation/semantic_diff.py`](validation/semantic_diff.py), [`validation/blast_radius.py`](validation/blast_radius.py), [`service/studio_ops.py`](service/studio_ops.py)*

> **Why We Built This Feature**
> When a requirement changes six months into a program, `git diff` floods reviewers with harmless whitespace or ordering noise, and teams spend days in meetings guessing which hardware boxes and certification lab tests are impacted. Engineers need a safe sandbox to test an Engineering Change Request (ECR) *before* touching their Cameo baseline.

> **Technical Mechanism Under the Hood**
> - **10-Bucket AST Comparator:** Parses both `.sysml` revisions into `sysml-sdk` ASTs and diffs semantic engineering objects across 10 categories (Parts, Ports/Conjugation, Connections, Flows, Constraints, Requirements, Satisfy, Verify, States/Actions, Allocations/Derivations).
> - **Transitive BFS Blast Radius:** Constructs an adjacency graph from parsed AST relationships (`derive`, `trace`, `satisfy`, `allocate`, `refine`, `flow`, `verify`) and runs Breadth-First Search from changed/suspect requirement IDs to compute the exact closure of downstream requirements, LRUs, interfaces, and V&V test cases to re-execute.
> - **Isolated What-If ECR & Switch Outage Simulator:** Mutates an in-memory copy of the model/CSV (never modifying disk or Cameo), runs `difflib` word-level diff, recomputes `MH-10` margins and `MH-12` Suspect Link hashes, or deletes a selected switch (`ACS_B`) and re-runs `MH-09` live!

> **Worked Technical Example (Tightening Pilot 3 `L2-CCS-005` From `145 ms` to `40 ms`)**
> - **Action:** In Studio **Audit & ECR → What-If ECR & SPOF Lab**, select `L2-CCS-005`, click **Preset: Tighten to 40 ms**, and run **Simulate ECR Impact**.
> - **Live Output Computed in < 1 Second:**
>   1. **Word Diff:** `...transport latency <= ` ~~`145 ms`~~ **`40 ms`**
>   2. **Proposed Budget Impact (`MH-10`):** `airDataTransportLatencyBudget` Actual `55 ms` vs. Proposed `40 ms` → **`-15 ms (BUDGET EXCEEDED)`**!
>   3. **Suspect Link (`MH-12`):** Stored `source_text_hash` no longer matches revised SHA-256 → flags **`SUSPECT LINK`** on `L2-CCS-005`.
>   4. **BFS Blast Radius:** Traverses `L2-CCS-005 → L3-CCS-006, L3-CCS-007` → **6 impacted LRUs** (`rdcAirData`, `gpmFlight`, `acsA`, `acsB`, `fcmPrimary`, `gduPrimary`) → **3 exact V&V test cases to re-run** (`VerifyL2Ccs005`, `VerifyL3Ccs006`, `VerifyL3Ccs007`) — **43 total impacted elements**!

---

## 7.9 Feature 9 — Framed 3-Tier Cameo Studio UI, AST-Driven SVGs & Cameo MCP Push
*Modules: `frontend/src/`, [`validation/svg_views.py`](validation/svg_views.py), [`validation/reports.py`](validation/reports.py), [`integrations/cameo_mcp_push.py`](integrations/cameo_mcp_push.py)*

> **Why We Built This Feature**
> CLI logs and raw JSON don't work for cross-disciplinary design reviews, and generic SaaS card dashboards hide engineering diagrams behind bulky KPI boxes. Teams need an authentic, zero-install desktop-grade workbench (Light & Dark), diagrams generated directly from the real AST so visuals never drift from code, and a safe path to push validated models into CATIA Magic / Cameo without overwriting existing work.

> **Technical Mechanism Under the Hood**
> - **3-Tier Framed Desktop Architecture:** React 19 + TypeScript SPA served locally by stdlib `ThreadingHTTPServer` (`service/api.py`, `10 MB` DoS cap). Uses a recessed structural well (`7px` gutters) separating `MODEL EXPLORER`, dockable `PROPERTIES INSPECTOR`, and the elevated Main Document Window—plus `Ctrl+K` Quick Jump and single-pass SysML syntax highlighting with automatic dedenting.
> - **Zero-Dependency Cameo-Styled SVGs (`svg_views.py`):** Renders valid XML SVGs straight from the parsed `LoadedModel` with chamfered OMG pentagon frames, live AST attribute compartments inside blocks, de-overlapped orthogonal Manhattan connectors, `>20`-part neighborhood scoping (`SA-6`), and `data-element-id` DOM hooks for instant click-to-inspect.
> - **Cameo MCP Bridge (`cameo_mcp_push.py`):** Stdlib JSON-RPC 2.0 Streamable HTTP client discovering live Cameo MCP tools (`tools/list`), enforcing Layer 4 validation before push, generating dry-run plans, and supporting both `sysml2` textual import and `sysml1` element-by-element insertion (`run_cameo_mcp_workflow.ps1`).

> **Worked Technical Example (End-to-End Click-to-Inspect & Dry-Run MCP Plan)**
> - **Studio Interaction:** Clicking the yellow `gpmFlight : GpmFlight` block (`latency = 30 ms`, `mass = 6 kg`, `power = 55 W`) inside the IBD SVG triggers `closest("[data-element-id]")`, resolves `snapshot.elements["gpmFlight"]`, highlights `gpmFlight` in `MODEL EXPLORER`, populates the 2-column `Property / Value` sheet, lists all 7 conjugated/base ports in `Trace (15)`, and displays dedented SysML v2 code in `SysML v2`.
> - **Cameo MCP Push:** Running `.\integrations\run_cameo_mcp_workflow.ps1 -SysmlFile Pilot3_ModularAvionics_CCS_bundled.sysml -OfflinePlan` passes `14/14` strict rules and emits a structured JSON plan (`sysml2_import_text` for `9` reqs, `13` parts, `15` flows, `9` V&V cases into an isolated target package) ready for `--execute`!

---

# Chapter 8: Complete Walkthrough of All 4 Built-In Projects

Switch between all 4 ready-to-explore projects at any time using the **`Model:`** dropdown in Row 2 (or **`MODEL EXPLORER → Projects`**).

## Project 1: Flight Alert (`FMC → CAS`) — *Best Starter Project*
- **Pack:** `ears_incose_default` | **Verdict:** `PASS 12/12` | **Requirements:** 2 (`SYS-ALERT-001`, `REQ-FMC-001`)
- **What It Demonstrates:** Compound requirement preservation (`SensorFailure` state + `FailureAlert` flow + `200 ms` budget stay linked), exact `AlertPort → ~AlertPort` conjugation, dual `DAL-A` switches (`ACS_A` & `ACS_B`), and latency rollup `40 + 50 + 60 = 150 ms <= 200 ms` (**Margin `+50 ms`**).

## Project 2: ARINC 664 IMA Platform — *Multi-Requirement Merging & Smart DAL-D Exemption*
- **Pack:** `ears_incose_default` | **Verdict:** `PASS 12/12` | **Requirements:** 7 (`SYS-IMA-001` + `REQ-IMA-001`..`006`)
- **What It Demonstrates:** Cleanly merges 7 requirements sharing `RDC`, `GPM`, `ACS_A`, and `ACS_B` with zero duplicate `part def`s, enforces SoI boundary entry for external `AirDataSensor`, and proves **`REQ-IMA-006` (`DAL-D` single-switch `MaintenanceLog`) passes `MH-09` with zero false alarms** while `DAL-A` flows strictly require dual switches.

## Project 3: Common Core Avionics (8 LRUs) ★ — *Flagship Enterprise Benchmark*
- **Pack:** `structured_slot_profile` | **Verdict:** `PASS 14/14` | **Elements:** `225` semantic (`338` bundled) `< 500` Cameo CE cap | **Traceability:** `100% / 100%`

| Req ID | Tier | Parent | Category | DAL | Summary | Live TPM Math Result |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- |
| **`L1-CCS-001`** | L1 System | *(Root)* | Functional/Perf | DAL-A | Black-box `CommonCoreSystem` distributes critical telemetry `<= 150 ms` | Parent envelope (`150 ms`) |
| **`L1-CCS-002`** | L1 System | *(Root)* | Suitability | DAL-A | Dispatch availability `>= 99.5%` | `99.85% × 99.85% = 99.70% >= 99.5%` (**+0.20% PASS**) |
| **`L2-CCS-003`** | L2 Prime | `L1-CCS-001` | Design | DAL-A | `CCR_Cabinet` houses `GPM_Flight`, `<= 28 kg`, `<= 180 W` | `22 <= 28 kg` (**+6 kg**); `130 <= 180 W` (**+50 W**) |
| **`L2-CCS-004`** | L2 Prime | `L1-CCS-001` | Functional/Perf | DAL-A | External `AirDataSensor` → `RDC_AirData` boundary acquire `<= 20 ms` | `15 <= 20 ms` (**+5 ms PASS**) |
| **`L2-CCS-005`** | L2 Prime | `L1-CCS-001` | Functional/Perf | DAL-A | `RDC_AirData` → `GPM_Flight` dual-channel (`ACS_A`/`ACS_B`) `<= 145 ms` | `55 <= 145 ms` (**+90 ms PASS**) |
| **`L3-CCS-006`** | L3 Subsys | `L2-CCS-005` | Functional/Perf | DAL-A | `GPM_Flight` → `FCM_Primary` via `ACS_A` & `ARS_Fwd` `<= 70 ms` | `67 <= 70 ms` (**+3 ms TIGHT!**) |
| **`L3-CCS-007`** | L3 Subsys | `L2-CCS-005` | Functional/Perf | DAL-A | `GPM_Flight` → `GDU_Primary` crew alert via `ACS_A` & `ACS_B` `<= 75 ms` | `70 <= 75 ms` (**+5 ms TIGHT!**) |
| **`L3-CCS-008`** | L3 Subsys | `L2-CCS-003` | Environmental | DAL-B | `RDC_AirData` cold-soak `<= -55 degC` for `>= 2 h` | `-60 <= -55 degC` (**+5 degC PASS**, affine `K`) |
| **`L3-CCS-009`** | L3 Subsys | `L1-CCS-002` | Functional/Perf | DAL-D | `GPM_Flight` → `NMS_Server` health log via single `ACS_A` `<= 500 ms` | `80 <= 500 ms` (**+420 ms PASS**, DAL-D exempt) |

## Project 4: Incoming Draft Specs (Quarantine Demo)
- **File:** `tests/inputs/demo_mixed_reqs.csv` (7 rows: **5 Cleared, 2 Blocked at SRR Gate**)
- **`REQ-BAD-001`:** *"respond **quickly** and **safely**"* → Blocked for subjective vague words & missing thresholds.
- **`REQ-BAD-002`:** *"should **minimize** latency **efficiently** and **adequately**"* (missing `DAL`, invalid `Review` method, missing `Owner`, missing `shall`) → Blocked with guided inline dropdown repairs!

---

# Chapter 9: Full Software Architecture, Codebase Map & CLI Reference

> **What You'll Learn in This Chapter**
> How the entire codebase fits together from the React Studio frontend down to the Rust Open-MBEE `sysml-sdk` parser, where every key file lives, and every single `cli.py` command you need.

```mermaid
flowchart TB
    subgraph UI["User Interfaces"]
        REACT["frontend/ (React 19 + Vite + TypeScript)\n3-Tier Framed ModelHarness Studio SPA\nArchitectural Light & Obsidian Dark"]
        STREAMLIT["ui/app.py + ui/view_helpers.py\nLegacy 4-Tab Streamlit Workbench\nServed at http://127.0.0.1:8501"]
        CLI["cli.py (mh command)\nscreen, check, diff, compile, serve, demo, watch, push-cameo"]
        MCP["integrations/cameo_mcp_push.py\nJSON-RPC 2.0 Streamable HTTP Bridge\nto Cameo MCP Plugin (Port 18740)"]
    end

    subgraph SVC["Service & HTTP Layer"]
        API["service/api.py (Stdlib ThreadingHTTPServer)\n10 MB DoS guard, CORS, SPA Static Hosting"]
        OPS["service/studio_ops.py\nModel Snapshots, What-If ECR, Reports, Watch Scan"]
    end

    subgraph PIPE["AI & Governance Pipeline (Layers 0-2)"]
        L0["pipeline/quality_gate.py + reqif_loader.py"]
        L1["pipeline/retriever.py + extraction_cache.py + llm_adapter.py + extractor.py"]
        G1["pipeline/human_gate.py"]
        L2["pipeline/adt/compile_jdm.py + engine.py (Rust zen-engine)"]
    end

    subgraph CORE["Deterministic Compiler & AST Core (Layers 3-5)"]
        PACK["core/pack_loader.py + packs/*"]
        SCHEMA["core/schemas.py (Frozen Pydantic v2)"]
        ASM["core/assembler.py + baseline_merger.py"]
        EMIT["core/emitter.py"]
        PARSE["core/parser_adapter.py (Rust Open-MBEE sysml-sdk 0.3.1)"]
    end

    subgraph VAL["Verification, Diff, Blast Radius & Reports"]
        RULES["validation/rules.py (MH-01..MH-14)"]
        DIFF["validation/semantic_diff.py + blast_radius.py"]
        RPT["validation/reports.py (Excel/HTML) + svg_views.py (3 Cameo SVGs)"]
    end

    REACT --> API
    API --> OPS
    OPS & STREAMLIT & CLI & MCP --> PIPE & CORE & VAL
```

## Directory-by-Directory Map

| Folder / File | Plain-English Purpose & Key Modules |
| :--- | :--- |
| **`frontend/`** | **Upgraded ModelHarness Studio** (React 19 + Vite 6 + TypeScript + `lucide-react`):<br>• `src/App.tsx`, `src/styles.css`, `src/api.ts`, `src/types.ts` — 3-tier framed Cameo workbench shell, 2-bar header, Light/Obsidian Dark themes.<br>• `src/components/` — `ExplorerDock`, `ElementInspector` (bottom-left/right/off dockable grid), `DiagramsTab` (unified view header + drafting board + framed sticky-column `N² Matrix`), `OverviewTab`, `SpecsTab`, `AllocateTab`, `AuditLabTab`, `SysmlCodeViewer` (dedented + Wrap/Copy), `CommandPalette` (`Ctrl+K`).<br>• `dist/` — Built production bundle served directly by `cli.py serve` (zero Node needed at runtime!). |
| **`service/`** | Stateless backend:<br>• `api.py` — Hardened stdlib `ThreadingHTTPServer` (`10 MB` DoS cap, REST `/api/v1/*`, SPA static hosting).<br>• `studio_ops.py` — AST snapshot builder, dedented SysML snippet extractor, What-If ECR & Switch SPOF lab, report streamer, folder-watch scanner. |
| **`core/`** | 100% deterministic compiler & AST engine:<br>• `schemas.py` — Immutable Pydantic v2 contracts (`IntentBundle`, `SignedBaseline`, `SemanticModelGraph`).<br>• `pack_loader.py` — Loads & SHA-256 hashes YAML packs under `packs/`.<br>• `assembler.py` & `baseline_merger.py` — Alias canonicalizer, unilateral port wiring, lossless CRLF/LF Day-2 merge.<br>• `emitter.py` — Canonical UTF-8 LF emitter (`vanilla`, `metadata_tags`, `semantic_dsl`, `--bundle`, `--partition-by owner`).<br>• `parser_adapter.py` — Open-MBEE `sysml-sdk 0.3.1` loader (16 MB Windows stack guard, Stage 2 Deep Ref Walker, SI/affine unit math). |
| **`pipeline/`** | Left-Vee screening, bounded AI, Gate 1 & ADT:<br>• `quality_gate.py` + `reqif_loader.py` — Layer 0 EARS, vagueness, slots, `SE-6` rigor, DOORS/ReqIF loader.<br>• `retriever.py` + `extraction_cache.py` + `llm_adapter.py` + `extractor.py` — 3-Store RAG, SQLite WAL cache, Ollama/OpenAI adapter + `RAW_SYSML_LEAK_RE` firewall + grounding verifier.<br>• `human_gate.py` — Gate 1 bidirectional SE tables & SHA-256 sealing.<br>• `adt/` — YAML → GoRules Rust `zen-engine` JDM compiler & evaluator. |
| **`validation/`** | Right-Vee auditing & deliverables:<br>• `rules.py` — All 14 deterministic rules (`MH-01`..`MH-14`).<br>• `semantic_diff.py` & `blast_radius.py` — 10-bucket AST diff & transitive BFS V&V re-test scoping.<br>• `reports.py` & `svg_views.py` — 4-sheet Excel, standalone HTML, and Cameo-styled interactive XML SVGs (with live AST block attribute compartments). |
| **`packs/` & `libraries/`** | YAML Governance Packs (`ears_incose_default/`, `structured_slot_profile/`) and reusable SysML v2 libraries (`AvionicsLibrary.sysml`, `TraceabilityLibrary.sysml`, `ConceptProfileLibrary.sysml`). |
| **`integrations/` & `ui/`** | Open-source Cameo MCP push bridge (`cameo_mcp_push.py`) and legacy Streamlit Workbench (`ui/app.py`). |
| **`tests/` & `preflight_tests/`** | Automated verification suites covering toolchain preflight, all 14 broken models, 10/10 determinism, security guards, Spacecraft third-domain portability, Studio REST APIs, and MCP push. |

## All CLI Commands at a Glance
```powershell
# 1. Start Upgraded ModelHarness Studio (Web App + REST API)
.\.venv\Scripts\python.exe cli.py serve --host 127.0.0.1 --port 8091

# 2. Screen a requirement table (.csv, .xlsx, .reqif, .reqifz) at SRR Gate
.\.venv\Scripts\python.exe cli.py screen tests\inputs\pilot3_ccs_reqs.csv --pack structured_slot_profile --slot-profile strict

# 3. Compile a signed baseline into Cameo bundled .sysml + 4-sheet Excel + HTML + owner shards
.\.venv\Scripts\python.exe cli.py compile tests\inputs\pilot3_ccs_signed.json --out outputs\pilot3_ccs --pack structured_slot_profile --projection metadata_tags --partition-by owner --bundle --reqs tests\inputs\pilot3_ccs_reqs.csv --reports

# 4. Read-only Day-2 audit + Blast Radius on any Cameo .sysml export
.\.venv\Scripts\python.exe cli.py check outputs\pilot3_ccs\Pilot3_ModularAvionics_CCS_bundled.sysml --profile strict --pack structured_slot_profile --reqs tests\inputs\pilot3_ccs_reqs.csv --blast-radius L2-CCS-005

# 5. Plain-English 10-bucket AST semantic diff between two revisions
.\.venv\Scripts\python.exe cli.py diff tests\golden\pilot1_fmc_cas.sysml tests\broken_models\broken_mh03_backwards_conjugation.sysml

# 6. Live folder-watch sidecar for CATIA Magic / Cameo exports
.\.venv\Scripts\python.exe cli.py watch outputs --profile general

# 7. Push a validated model directly into an open DESE Cameo project via open-source MCP
.\.venv\Scripts\python.exe cli.py push-cameo outputs\pilot3_ccs\Pilot3_ModularAvionics_CCS_bundled.sysml --pack structured_slot_profile --target-package DESE_TestCases --execute

# 8. Launch legacy Streamlit Workbench
.\.venv\Scripts\python.exe cli.py demo --port 8501

# 9. Run the full automated qualification test suite
.\.venv\Scripts\pytest.exe -v -rs
```

---

# Chapter 10: End-to-End SE Process, Private Requirements Prompts & Cameo MCP Automation

> **What You'll Learn in This Chapter**
> The complete 9-stage Systems Engineering (SE) lifecycle from private/confidential requirements to a verified CATIA Magic / Cameo model, how to convert your own private requirements offline using **Prompt #1**, how to run our turnkey Cameo MCP script (`integrations/run_cameo_mcp_workflow.ps1`), and copy-paste prompts (**Prompts #2 & #3**) so an AI model can safely orchestrate compilation, 14-rule auditing, and Cameo MCP insertion.

## 10.1 The Complete 9-Stage Systems Engineering Lifecycle Process
ModelHarness is **100% generic and domain-portable**—it works identically on aerospace, defense, spacecraft, automotive, robotics, or private proprietary projects without ever leaving your machine:

| Stage | SE Gate | What Happens | Input | Tool / Action | Exit Criteria |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **0** | **Allocation** | Engineers derive subsystem & interface specs from stakeholder wishes. *(ModelHarness never invents hardware from vague wishes.)* | Private Word / Excel / DOORS / ReqIF | Human SE Review | Derived requirements with owners & limits. |
| **1** | **Spec Prep** | Normalize private specs into ModelHarness CSV + optional local `glossary.yaml` using your approved local/private LLM. | Raw private docs | **Prompt #1** *(Section 10.3)* | Every `[NEEDS_SME_INPUT]` resolved by SME. |
| **2** | **SRR (L0)** | Pure-Python quality screening (`shall`, EARS, vague-word blocklist, IADT, slots). **Zero AI.** | `private_reqs.csv` / `.xlsx` / `.reqif` | `cli.py screen` or Studio **Specs** | **0 Quarantined rows.** |
| **3** | **L1 AI** | Bounded extraction via **3-Store RAG** (Glossary + Active AST + Few-Shot) → strict Pydantic JSON. **AI never writes `.sysml`.** | Cleared rows + Pack | Studio **Specs → Extract Architecture** | Grounded JSON bundles + `verify_slot_grounding`. |
| **4** | **SFR/PDR (Gate 1)** | Human reviews 4 tables (`Blocks`, `Ports/Flows`, `Budgets`, `Slots`), writes override rationale, and seals **SHA-256**. | Draft bundles | Studio **Allocate → Approve & Build** | Immutable `SignedBaseline` (`bundle_sha256`). |
| **5** | **CDR (L2–L5)** | Deterministic YAML/Rust `zen-engine` ADT → Assembler → UTF-8 LF `.sysml` (`vanilla` / `@metadata_tags` / `#semantic_dsl`). | `SignedBaseline` | `cli.py compile --bundle --reports` | **10/10 identical** `.sysml` + Excel + HTML. |
| **6** | **TRR/SVR (L4)** | Open-MBEE `sysml-sdk` parse + Deep Ref Walker + Rules `MH-01`..`MH-14`. | Compiled `.sysml` | `cli.py check --profile strict` | **0 Blocking Errors (`PASS`).** |
| **7** | **Cameo Push** | Insert into an isolated Cameo package via **MCP script** (`run_cameo_mcp_workflow.ps1`) or `.sysml` import. | Validated `.sysml` | Script / **Prompt #2** / File Import | Dry-run verified → pushed into `--target-package`. |
| **8** | **Day-2 Ops** | Track requirement drift, What-If ECR, SPOF outage drills, 10-bucket AST diffs, and lossless `--baseline` merges. | Cameo `.sysml` + CSV | Studio **Audit & ECR** / `cli.py watch` | Suspect Links caught; Cameo work preserved. |

## 10.2 Three Ways to Connect to CATIA Magic / Cameo
- **Path A — CATIA Magic Community Edition (`MSOSA 2026x Refresh2 CE`, 500-element cap):**
  1. Launch MSOSA → **Community Edition** → install the **SysML v2 Plugin** (`Help > Resource/Plugin Manager`).
  2. Create **`File > New Project > SysML v2 Project`** → choose **`File > Import From > SysML v2 Textual File...`** and select your bundled `*_bundled.sysml` file (Pilot 3 = 338 elements `< 500`).
  3. Export edits from Cameo into a folder monitored by `cli.py watch <folder>` or Studio's **`Audit & ECR → Cameo Folder Watch`**.
- **Path B — Open-Source Cameo MCP Plugin Push (Standard / Academic / DESE Cameo 2024x–2026x):**
  Compatible with **`millserd/Cameo-mcp-full`** (SysML v2 + SysML v1) and **`ajhcs/cameo-mcp-bridge`** (SysML v1) listening on **`http://127.0.0.1:18740/mcp`** (check `MCP > MCP Server Status...` inside Cameo).
- **Path C — Enterprise Teamwork Cloud / CI Gate:**
  Run `cli.py serve` on an internal CI runner to execute read-only `/api/v1/audit` checks on every branch without overwriting diagrams.

### Turnkey One-Command PowerShell Runner (`integrations/run_cameo_mcp_workflow.ps1`)
Keep confidential files inside `private_work/` (automatically git-ignored!) and run the entire governed SE workflow in one command:
```powershell
# 1. Safe DRY-RUN (Screens CSV -> Audits .sysml via sysml-sdk -> Discovers Cameo MCP -> Saves Plan JSON)
.\integrations\run_cameo_mcp_workflow.ps1 `
    -ReqsFile .\private_work\my_private_reqs.csv `
    -SysmlFile .\private_work\MySystem_bundled.sysml `
    -Pack ears_incose_default `
    -TargetPackage "PrivateDemo_Imported" `
    -McpUrl "http://127.0.0.1:18740/mcp" -Mode auto

# 2. LIVE PUSH into your open Cameo project (add -Execute after reviewing the dry-run plan)
.\integrations\run_cameo_mcp_workflow.ps1 `
    -ReqsFile .\private_work\my_private_reqs.csv `
    -SysmlFile .\private_work\MySystem_bundled.sysml `
    -Pack ears_incose_default `
    -TargetPackage "PrivateDemo_Imported" `
    -McpUrl "http://127.0.0.1:18740/mcp" -Mode auto -Execute
```
*(Want custom domain terms/safety levels? Copy `packs/ears_incose_default/` to `packs/private_mydomain/`—also git-ignored!—drop in your `glossary.yaml` from Prompt #1, and refresh Studio to see it appear automatically in Row 2's `Pack:` dropdown!)*

## 10.3 Prompt #1 — Convert Private Requirements to ModelHarness Format (Offline / Private AI)
Paste this into your local Ollama or company-approved private AI alongside your confidential requirements. It outputs a ModelHarness-ready CSV and matching custom `glossary.yaml` while strictly refusing to hallucinate missing thresholds:

```text
You are a Senior Systems Engineer converting derived system/interface requirements for ModelHarness v2.1.
RULES:
1. NEVER invent numbers, hardware, thresholds, or signal names not in the source. If a metric or field is vague/missing, insert `[NEEDS_SME_INPUT: <detail>]` and list it under "SME Clarifications Required".
2. NEVER output SysML v2 code. Output ONLY:
   - Part A: RFC-4180 CSV with exact header:
     req_id,parent_req_id,text,dal,verification_method,owner,category,spec_level,doc_section,rationale_note
   - Part B: Matching `glossary.yaml` defining every `soi`, `internal`, and `external` entity (with `canonical_id`, `full_name`, `aliases`, `library_type`, `role`, `default_dal`, `description`).
   - Part C: "SME Clarifications Required" list.
3. Rewrite `text` in strict EARS syntax using mandatory `"shall"` (`While operating in <Mode>, when <Actor> detects/receives <Trigger> through <Port>, the <Actor> shall transmit <Payload> to <Target> within <N> <unit>.`), explicit units (`ms, s, kg, W, degC, K, h, pct, Mbps`), `dal` (`DAL-A..E, QM`), and `verification_method` (`Inspection, Analysis, Demonstration, Test`).

Convert these private requirements:
[PASTE YOUR PRIVATE REQUIREMENTS HERE]
```

## 10.4 Prompt #2 — Governed AI Agent Prompt for ModelHarness + Cameo MCP Push
Give this prompt to an MCP-enabled AI model (Claude Desktop, Cursor, Antigravity, or local agent) when your Cameo project is open with MCP active on `http://127.0.0.1:18740/mcp`:

```text
You are an SE Automation Agent operating ModelHarness v2.1 with an open CATIA Magic / Cameo project via MCP (`http://127.0.0.1:18740/mcp`).
GUARDRAILS:
1. NEVER write raw `.sysml` text yourself—compile deterministically via `cli.py`.
2. NEVER modify or overwrite existing Cameo packages/diagrams—insert ONLY into `<TARGET_PACKAGE>`.
3. STOP immediately if `cli.py screen` quarantines rows or `cli.py check` reports any `MH-01..MH-14` error.

STEPS:
1. Run `.\.venv\Scripts\python.exe cli.py screen "<REQS_CSV>" --pack <PACK>` (must have 0 quarantined rows).
2. If using a Gate-1 signed JSON, run `.\.venv\Scripts\python.exe cli.py compile "<SIGNED_JSON>" --out "<OUT_DIR>" --pack <PACK> --projection metadata_tags --bundle --reqs "<REQS_CSV>" --reports`.
3. Run `.\.venv\Scripts\python.exe cli.py check "<BUNDLED_SYSML>" --profile strict --reqs "<REQS_CSV>"` and confirm PASS (0 errors).
4. Discover live Cameo MCP tools: `.\.venv\Scripts\python.exe cli.py push-cameo --discover --mcp-url http://127.0.0.1:18740/mcp`.
5. Run SAFE DRY-RUN first: `.\.venv\Scripts\python.exe cli.py push-cameo "<BUNDLED_SYSML>" --mcp-url http://127.0.0.1:18740/mcp --target-package "<TARGET_PACKAGE>" --mode auto --profile strict --reqs "<REQS_CSV>" --out-plan "<OUT_DIR>\cameo_mcp_plan.json"`. Show me the planned steps.
6. After my approval, re-run with `--execute` and summarize inserted Requirements, Blocks, ~Conjugated Ports, TestCases, Traceability links, and receipt JSON path.
```

## 10.5 Prompt #3 — Cameo MCP Read-Only Post-Push Verification Prompt
After pushing into Cameo, paste this prompt into an AI model connected to Cameo MCP to verify the live Containment Tree read-only:

```text
Inspect `<TARGET_PACKAGE>` inside my open CATIA Magic / Cameo project using read-only MCP query tools ONLY (modify nothing):
1. Verify sub-packages `Requirements`, `Logical`, `Physical`, and `Verification` exist.
2. List counts of inserted `Requirement`, `Block`, `ProxyPort` (flagging `isConjugated = true`), and `testCase` elements.
3. Verify traceability closure (`DeriveReqt`, `Satisfy`, `Verify`) and confirm zero packages outside `<TARGET_PACKAGE>` were altered.
```
*(Full, unabridged copy-paste versions of Prompts #1, #2, and #3 live in [`docs/PRIVATE_SE_AND_CAMEO_MCP_PROMPTS.md`](docs/PRIVATE_SE_AND_CAMEO_MCP_PROMPTS.md).)*

---

# Chapter 11: The Master Live Demo Playbook (Updated for the Upgraded UI)

> **What You'll Learn in This Chapter**
> Ready-to-run **5-Minute Executive** and **15-Minute Deep-Dive** live demo scripts matched click-for-click to every button, panel, and shortcut in the upgraded 3-Tier Framed ModelHarness Studio UI.

## Version A: The 5-Minute Executive Demo (Zero Waiting, Maximum Impact)
*Pre-open `http://127.0.0.1:8091` in **Light** mode with **Common Core Avionics (8 LRUs) ★** loaded on **Diagrams → IBD Diagram**.*

1. **0:00–0:50 — Instant Visual Hook (`Diagrams → IBD Diagram`):**
   - State the core rule: *"AI only reads English into structured tables; AI never writes SysML. Everything after human sign-off is 100% deterministic."*
   - Point out the clean 3-tier Cameo workbench: **`MODEL EXPLORER`** top-left, **`PROPERTIES INSPECTOR`** bottom-left, live **Cameo IBD Diagram** filling the center with live AST attribute compartments (`latency`, `mass`, `power`) right inside every block, and `PASS 14/14` in Row 2.
   - **Click directly on `gpmFlight : GpmFlight` inside the IBD SVG** → show `PROPERTIES INSPECTOR` update (`30 ms`, `6 kg`, `55 W`), then click its **`Trace (15)`** and **`SysML v2`** tabs!
   - Click **`N² Matrix`** in the canvas header (and optionally toggle **`Dark`** in the top-right for 5 seconds!) to show the framed Obsidian Dark interaction grid.
2. **0:50–1:35 — Lifecycle Gates & TPM Budgets (`Overview`, press `2`):**
   - Point to the 4 green ISO 15288 gates (`SRR → TRR/SVR`), `100% / 100%` bidirectional trace, `225 / 500` Cameo CE cap, and click the amber **`TIGHT`** `guidanceLoopLatencyBudget` bar (`67 <= 70 ms`, `+3 ms` margin!).
   - Point to `.sysml`, `Excel`, and `HTML` right in the Row 2 context bar.
3. **1:35–2:30 — Quarantine Firewall (`Specs`, select `Incoming Draft Specs`):**
   - Switch **`Model:`** in Row 2 to **`Incoming Draft Specs (Quarantine Demo)`**.
   - Show `REQ-BAD-001` (*"quickly and safely"*) and `REQ-BAD-002` blocked in red **before AI ever touches them**, with guided dropdown fixes and **`Fill Valid Example`**.
   - Click **`Preview 3-Store RAG`** to show instant offline glossary/AST/example grounding citations.
4. **2:30–3:20 — Human Sign-Off & 5/5 Determinism (`Allocate`, press `4`):**
   - Switch **`Model:`** back to **`Common Core Avionics (8 LRUs) ★`** → press **`4`** (`Allocate`).
   - Show **`SHA-256 Locked`**, editable allocation spreadsheets, dark syntax-highlighted SysML v2, and click **`5x Determinism Proof`** → highlight **5/5 identical SHA-256 hashes**!
5. **3:20–5:00 — The Showstopper (`Audit & ECR`, press `5`):**
   - Under **`Read-Only 14-Rule Audit`**, run validation on **`Fault Sample: broken_mh03_backwards_conjugation.sysml`** → Row 2 badge turns red (`FAIL (2)`), catching plug-to-plug `out → out` conjugation with zero regex!
   - Reload **`Common Core Avionics (8 LRUs) ★`**, switch to **`What-If ECR & SPOF Lab`**, pick **`L2-CCS-005`**, click **`Preset: Tighten to 40 ms`**, and click **`Simulate ECR Impact`** → point to: (1) Red/Green Word Diff, (2) **`BUDGET EXCEEDED (-15 ms)`**, (3) **`43` Impacted Elements & `3` V&V Tests to Re-Run**, and (4) **`MH-12` Suspect Link**!
   - *(Optional 15-second grand finale)*: Click **`Simulate Switch Outage`** on `ACS_B` → watch **`MH-09`** flag DAL-A SPOF while leaving DAL-D telemetry exempt!

## Version B: Extended 15-Minute Deep-Dive Demo (For Architects & Review Boards)
Run Version A above, plus these 4 live deep-dives:
1. **Live Notation Projection Switch (1 min):** In Row 2, switch **`Notation:`** from `@metadata_tags` → **`#semantic_dsl`** → press `4` (`Allocate`) to show `#resourceArtifact part ...` emitted from the exact same model and still passing `14/14` rules!
2. **Live Quarantine Repair (2 min):** On `Incoming Draft Specs`, click **`Fill Valid Example`** on both blocked rows (or repair manually with dropdowns) → click **`Apply Fixes & Re-Screen`** → watch Quarantine drop from **`2` → `0`**!
3. **Quick Jump & Inspector Docking (1 min):** Press **`Ctrl+K`**, type `rdcAirData`, press `Enter` → press **`]`** to dock `PROPERTIES INSPECTOR` onto the right side, showing `-60 degC` affine cold-soak thermal budget!
4. **Live Local Ollama Extraction & 10-Bucket Diff (3 min):** Switch to `Flight Alert (FMC → CAS)` → `Specs` → click **`Extract Architecture`** to show local `qwen2.5-coder:14b` extracting structured JSON + SQLite WAL caching, then run **`Audit & ECR → 10-Bucket AST Diff`** comparing `Pilot 1` vs `broken_mh03`.

---

# Chapter 12: 20 Tough Questions & Complete Plain-English A–Z Glossary

## 12.1 The 20 Toughest Questions Engineers, Managers & Professors Will Ask

1. **Q: Why not just prompt GPT-4 / Claude / Llama to write `.sysml` directly?**
   *A:* LLMs hallucinate syntax, drop `~` conjugations, invent broken references, and are non-deterministic—making them uncertifiable under DO-178C/ARP4754A. Caging AI strictly to JSON extraction in Layer 1 while keeping Layers 2–5 100% deterministic guarantees repeatability and formal validity.
2. **Q: How do you stop the LLM from outputting SysML anyway or hallucinating component names?**
   *A:* Three defenses: (1) JSON Schema structured decoding at `temperature=0`, (2) hard regex firewall `RAW_SYSML_LEAK_RE` raising `SysMLBoundaryViolationError`, and (3) deterministic post-decode `verify_slot_grounding()` flagging any ungrounded word as `UNGROUNDED_SLOT` for human review.
3. **Q: What proves Layers 2–5 are truly deterministic?**
   *A:* Automated tests (`test_10_of_10_bit_for_bit_determinism_sha256`) plus the live **`5x Determinism Proof`** button in Studio assert 100% identical 64-character SHA-256 hashes on canonical UTF-8 LF bytes.
4. **Q: What happens if a requirement is vague or incomplete?**
   *A:* Layer 0 blocks it in the **Quarantine Hold Queue** before AI ever sees it, provides plain-English remediation hints, and offers guided dropdown repairs right in the UI.
5. **Q: What happens if a requirement doesn't match any rule in the YAML Decision Tables?**
   *A:* `zen-engine` returns `{}` and Layer 2 routes it to `UNMAPPED_PATTERN` Quarantine—it **never guesses**.
6. **Q: Are you parsing SysML v2 with regex?**
   *A:* Zero regex parsing. Every parse, audit, diff, report, and SVG reads the official open-source **Open-MBEE `sysml-sdk 0.3.1`** AST + Stage 2 Deep Reference Walker.
7. **Q: Why do you need a "Stage 2 Deep Reference Walker" if you already use a real parser?**
   *A:* Preflight testing showed `sysml-sdk 0.3.1` catches syntax errors immediately on load, but silently tolerates unresolved type references until you actively dereference AST pointers (`UnresolvedReference`). Stage 2 traverses every relationship so `MH-02` catches 100% of broken links.
8. **Q: Will ModelHarness overwrite our Cameo diagrams or manual work?**
   *A:* Never. Audit Mode is 100% read-only, and `--baseline` Day-2 merging preserves unmanaged Cameo packages verbatim across Windows CRLF and Linux LF files.
9. **Q: What if our team hand-authored a `.sysml` model in Cameo without `@Provenance` tags?**
   *A:* Run Audit Mode with `--profile general`! It cleanly skips `MH-12` provenance checks while enforcing grammar, deep refs, `~Port` conjugation, boundaries, DAL-A redundancy, and unit-aware math.
10. **Q: Does `MH-09` throw false alarms on non-critical maintenance links?**
    *A:* No—redundancy is **DAL-gated**. `DAL-A`/`DAL-B` require parallel switch-disjoint paths (catching series-switch SPOFs too), while `DAL-C`/`D`/`E`/`QM` single-switch flows pass cleanly.
11. **Q: How does unit conversion handle temperatures like `-55 degC`?**
    *A:* Celsius-to-Kelvin is **affine** (`K = °C + 273.15`), not simple scaling. `core/parser_adapter.py` handles both linear SI conversions (`ms/s`, `kg/lb`, `W/kW`, `MBps/Mbps`) and affine thermal offsets, plus bilateral ranges and `pct × pct` availability products.
12. **Q: What prevents engineers from adding unrequested "gold-plated" hardware or actions?**
    *A:* Rule `MH-05` measures both **Forward Coverage** and **Backward / Reverse Traceability (`SE-4`)**, flagging untraced blocks or actions.
13. **Q: Can this work outside aerospace (e.g., satellites, EVs, robotics, medical devices)?**
    *A:* Yes—just add a declarative YAML **Governance Pack** under `packs/<domain>/`. Zero-code portability is proven by an automated **Spacecraft Thermal & Power** test pack.
14. **Q: Can we swap local Ollama for our private enterprise LLM?**
    *A:* Yes—update `LLM_PROVIDER=openai_compat`, `LLM_BASE_URL`, and `LLM_API_KEY` in `.env` with zero code changes.
15. **Q: Does ModelHarness work 100% air-gapped with zero internet?**
    *A:* Yes. Local Ollama + offline `rank-bm25` RAG + local Python/Rust runtime + loopback-only `127.0.0.1` server require zero external internet access.
16. **Q: What if our DOORS/Polarion spreadsheet uses different column headers?**
    *A:* Layer 0 automatically maps standard DOORS/Polarion aliases (`Object Identifier`, `Derived From`, `Safety Level`, `Subsystem`) and natively parses **OMG ReqIF 1.2 (`.reqif` / `.reqifz`)**.
17. **Q: Why does ModelHarness track the 500-element budget?**
    *A:* CATIA Magic / MSOSA 2026x Community Edition caps projects at 500 elements. Rule `MH-11` tracks exact semantic and bundled counts (and Logical/Physical hygiene avoids fake duplicate boxes) so models always stay importable.
18. **Q: How does `mh push-cameo` connect to an open Cameo project (like DESE)?**
    *A:* `integrations/cameo_mcp_push.py` speaks standard MCP JSON-RPC 2.0 Streamable HTTP to open-source Cameo MCP plugins on port `18740`, validating first via `sysml-sdk` before pushing.
19. **Q: Why build ModelHarness Studio as a React Web App instead of a desktop `.exe`?**
    *A:* Zero IT workstation installer friction, crisp 3-tier framed Light & Dark workbench UX, live interactive Cameo-styled SVGs, instant `Ctrl+K` navigation, and local loopback execution via one command (`cli.py serve`).
20. **Q: What happens if someone secretly edits a `SignedBaseline` JSON file after Gate 1 approval?**
    *A:* `SignedBaseline.assert_valid_signature()` recomputes the canonical SHA-256 hash and immediately rejects it with `BaselineSignatureError` before Layer 2 runs.

---

## 12.2 Complete Plain-English A–Z Glossary

- **ADT (Architecture Decision Table):** Human-readable YAML lookup tables (`packs/*/rules/*.yaml`) executed deterministically in Rust `zen-engine` to map extracted facts to SysML v2 constructs.
- **ARINC 664 Part 7 (AFDX):** Deterministic, dual-redundant switched aerospace Ethernet network used in modern aircraft.
- **ARP4754A:** SAE aerospace standard governing civil aircraft systems engineering, safety, and traceability.
- **AST (Abstract Syntax Tree):** Structured in-memory graph built by a real parser (`sysml-sdk`) so tools inspect exact meaning instead of fragile text regex.
- **BFS (Breadth-First Search):** Graph traversal used by `blast_radius.py` to trace every downstream requirement, LRU, flow, and test affected by a change.
- **CCB (Configuration Control Board):** Formal engineering board approving baseline changes (modeled by Gate 1 SHA-256 sign-off).
- **CDR / PDR / SFR / SRR / SVR / TRR:** ISO/IEC/IEEE 15288 lifecycle milestones — System Requirements Review (`SRR`), System Functional Review (`SFR`), Preliminary Design Review (`PDR`), Critical Design Review (`CDR`), Test Readiness Review (`TRR`), and System Verification Review (`SVR`).
- **DAL (Design Assurance Level):** Aerospace safety criticality grade from `DAL-A` (Catastrophic) to `DAL-E` / `QM`.
- **DO-178C / DO-254:** Civil aviation certification standards for airborne software and electronic hardware.
- **EARS:** *Easy Approach to Requirements Syntax* — standardized unambiguous templates (`While...`, `When...`, `If...`, `shall...`).
- **ECR (Engineering Change Request):** Formal proposal to revise an approved requirement or design—simulated safely in Studio's What-If ECR Lab.
- **IADT:** The 4 official verification methods: **I**nspection, **A**nalysis, **D**emonstration, **T**est.
- **IBD (Internal Block Diagram):** Diagram showing internal hardware blocks, live attribute compartments, `out` vs `~in` ports, boundary ports, and interconnecting signal flows.
- **ICD (Interface Control Document):** Master table listing every directed flow, sender port, conjugated receiver port, payload type, DAL, and latency margin.
- **IMA (Integrated Modular Avionics):** Shared aerospace computer racks (`CCR`), CPU modules (`GPM`), sensor concentrators (`RDC`), and redundant switches (`ACS`/`ARS`).
- **JDM (JSON Decision Model):** Executable decision table format run by GoRules Rust `zen-engine`.
- **KerML:** Kernel Modeling Language — the formal mathematical foundation underlying OMG SysML v2.
- **LRU (Line Replaceable Unit):** Modular physical hardware unit replaceable on the aircraft flight line.
- **MBSE:** *Model-Based Systems Engineering* — using one linked, computer-readable engineering model as the source of truth instead of disconnected Word/PowerPoint/Excel files.
- **MCP (Model Context Protocol):** Open JSON-RPC 2.0 standard enabling external tools (`mh push-cameo`) to talk to open-source Cameo plugins.
- **N² Matrix:** Grid showing which physical component (row) sends which signals to which receiving component (column), with components along the diagonal.
- **OMG:** *Object Management Group* — international standards consortium governing SysML v1, SysML v2, KerML, and ReqIF.
- **Port Conjugation (`~Port`):** SysML v2 operator (`~`) that flips a port's item direction (`out` → `in`) on the receiver so plugs mate cleanly into sockets.
- **RAG (Retrieval-Augmented Generation):** Providing curated reference facts (ModelHarness's 3-Store RAG) to Layer 1 AI so it uses approved names and examples.
- **ReqIF (`.reqif` / `.reqifz`):** OMG Requirements Interchange Format used by IBM DOORS Next, Polarion, and Jama.
- **RTM (Requirements Traceability Matrix):** Master table proving every requirement traces forward to design (`satisfy`) and testing (`verify`).
- **SHA-256:** Cryptographic 256-bit fingerprint used to seal Gate 1 baselines, prove 10/10 deterministic builds, and detect `MH-12` Suspect Links.
- **SoI (System of Interest):** Top-level boundary block separating internal subsystems from external actors (`ExternalActor`).
- **SPOF (Single Point of Failure):** Any single component whose outage breaks a safety-critical path (caught by `MH-09`).
- **Suspect Link:** Warning raised by `MH-12` when a requirement's current text hash no longer matches the hash sealed in the `.sysml` model.
- **TPM (Technical Performance Measure):** Tracked numeric engineering budget with scientific units and pass/fail margins (latency, mass, power, temperature, availability).
- **WAL (Write-Ahead Logging):** Fast, crash-safe SQLite journaling mode used by `pipeline/extraction_cache.py`.
