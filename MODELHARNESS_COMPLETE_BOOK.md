# The Complete Book of ModelHarness
## From Absolute Zero to Full Mastery: Systems Engineering, MBSE, SysML v2, Aerospace Avionics, Software Architecture, CATIA Magic / Cameo & Live Demos

> **How to Read This Book**
> This book assumes **zero prior knowledge** of Systems Engineering, MBSE, SysML v2, aerospace avionics, compilers, ASTs, AI/RAG pipelines, or CATIA Magic / Cameo.
> Every single idea is explained from first principles using everyday analogies first, then connected directly to the **exact files, code, math, and screens** inside your `ModelHarness` workspace (`C:\Users\Admin\Desktop\Documents\Projects\sysmlv2`).
>
> Take your time reading Chapters 1–6 to build rock-solid intuition, Chapters 7–10 to understand every file, rule, pilot, and integration in your repo, and Chapters 11–12 whenever you prepare to present or defend the system in front of engineers, professors, or executives.

---

## Table of Contents

- **Chapter 1:** What Is Systems Engineering & MBSE? *(Starting from Scratch)*
- **Chapter 2:** Aerospace Avionics 101 *(Understanding the Domain Your Project Models)*
- **Chapter 3:** Learning SysML v2 Line-by-Line *(Using Your Own Real Model File)*
- **Chapter 4:** The Core Philosophy — Why AI Must Be Caged *(The Strict AI Boundary)*
- **Chapter 5:** Deep Dive Into the 6-Layer Pipeline *(Layer 0 Through Layer 5)*
- **Chapter 6:** Every Single Validation Rule Explained (`MH-01` Through `MH-14`)
- **Chapter 7:** Advanced Capabilities *(Governance Packs, 3 Projections, ReqIF, Day-2 Merge, What-If ECR & Blast Radius)*
- **Chapter 8:** Complete Walkthrough of All 4 Built-In Projects *(Pilots 1, 2, 3 & Quarantine Demo)*
- **Chapter 9:** Full Software Architecture & Codebase Map *(Every Folder, File, API & Test Explained)*
- **Chapter 10:** CATIA Magic / Cameo Integration & Open-Source MCP Push *(Including DESE Setup)*
- **Chapter 11:** The Master Live Demo Playbook *(5-Minute Executive & 15-Minute Deep-Dive Scripts)*
- **Chapter 12:** The 20 Toughest Questions Engineers Ask & Complete A–Z Glossary

---

# Chapter 1: What Is Systems Engineering & MBSE?

## 1.1 Why Building an Airplane Is Harder Than Building an App
Imagine building a simple mobile app. One or two developers can hold the whole design in their heads. If a button crashes, you push a hotfix ten minutes later.

Now imagine building the electronics inside a commercial passenger jet:
- **500+ engineers** across 20 different teams (sensors, flight controls, cockpit displays, electrical power, cooling/thermal, networking, software, testing, safety certification).
- **10,000+ written rules** (called **Requirements**) describing every single thing the aircraft must do, how fast it must do it, how heavy it can be, how cold it can get at 40,000 feet (`-55°C`), and what must happen if a computer fails mid-flight.
- **Zero tolerance for guessing:** Before the aircraft is legally allowed to carry passengers, government regulators (like the **FAA** in the US or **EASA** in Europe) demand mathematical proof that:
  1. Every requirement was actually designed into real hardware/software (**Forward Traceability**),
  2. No rogue, unrequested mystery code or hardware was snuck into the airplane (**Backward Traceability / Anti-Gold-Plating**),
  3. Every wire connects compatible signals and plugs in the right direction,
  4. Every timing, weight, power, and temperature budget adds up safely, and
  5. Every single requirement has a concrete verification test proving it works.

**Systems Engineering (SE)** is the discipline of orchestrating all of that—connecting **What the customer needs** → **How the system behaves** → **What physical boxes & wires build it** → **How we prove it is safe**.

## 1.2 The Old Way (Document-Based Engineering) vs. MBSE
For decades, engineers did Systems Engineering using **disconnected documents**:
- Requirements lived in a 600-page Microsoft Word document (or a database called **IBM DOORS**).
- Architecture diagrams were drawn in PowerPoint or Visio (just dumb rectangles and arrows—PowerPoint has no idea whether an arrow carries voltage or flight alerts!).
- Weight, power, and timing budgets were calculated in separate Excel spreadsheets.
- Test plans lived in another Word document.

**What went wrong with documents?**
Suppose on Tuesday, the Cockpit Display team edits a sentence in Word: *"Alert latency must be 150 ms instead of 200 ms."*
- PowerPoint doesn't know.
- The Excel timing spreadsheet doesn't know.
- The Network team doesn't know.
- Six months later, during expensive lab testing, the hardware fails by 20 milliseconds—costing millions of dollars to redesign.

**MBSE (Model-Based Systems Engineering)** fixes this by moving from *drawings* to a **single, structured, computer-readable Engineering Model**—like replacing printed paper roadmaps with **Google Maps**:
- Every requirement, function, physical box, plug/port, wire, numeric budget, and test case is a **real linked object** inside one database/model.
- Diagrams are just **live views** rendered automatically from that underlying model.
- Because the model is structured like code, a computer can automatically check the wiring, add up the math, detect when a requirement changed, and compute the exact domino effect (**Blast Radius**) of any change!

## 1.3 The Systems Engineering "V-Model" (Your Project's Backbone)
Every aerospace engineer lives by a famous diagram shaped like the letter **V** (defined in international standards **ISO/IEC/IEEE 15288** and aerospace standard **ARP4754A**). You literally saw this V-Model rendered inside ModelHarness's **SE Vee Closure** view!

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

**How to read the V-Model in 10 seconds:**
- **Going down the Left side (Design):** You start broad (System Requirements) → break into Logical Functions ("What does it do?") → allocate to Physical Boxes & Wires ("Which computer runs it?").
- **At the Bottom (Apex):** You synthesize the formal SysML v2 blueprint.
- **Going up the Right side (Verification):** Each level on the Right **proves** the matching level on the Left!
  - Physical wiring & math-check (`V-R3`) proves Physical Design (`V-L4`).
  - Satisfaction & allocation checks (`V-R2`) prove Logical Architecture (`V-L3`).
  - Verification test cases & provenance hashes (`V-R1`) prove Top-Level Requirements (`V-L1/L2`).

## 1.4 Requirements Engineering Basics: EARS, Hierarchy & IADT
Before anything enters a model, requirements themselves must follow strict engineering discipline:

1. **The Golden Keyword: `shall`**
   - In engineering contracts, **`shall`** means *legally mandatory*. Words like *"should"*, *"may"*, or *"will"* are not binding requirements.
2. **EARS Patterns (Easy Approach to Requirements Syntax):**
   Engineers write requirements using standard sentence templates so nothing is ambiguous:
   - **Ubiquitous (Always true):** *"The `<System>` shall `<action>`."*
   - **State-Driven (Active in a mode):** *"**While** operating in `<Mode>`, the `<System>` shall `<action>`."*
   - **Event-Driven (Triggered by an event):** *"**When** `<trigger occurs>`, the `<System>` shall `<action>` within `<limit>`."*
   - **Unwanted Behavior (Fault handling):** *"**If** `<fault occurs>`, then the `<System>` shall `<mitigation>`."*
   - **Complex (Combined):** *"**While** in `FlightMode`, **when** `FMC` detects a sensor failure, the `FMC` shall transmit `FailureAlert` to `CAS` within `200 ms`."*
3. **Banned Vague Words:**
   - Words like *"quickly"*, *"safely"*, *"fast"*, *"reliable"*, *"robust"*, *"efficiently"*, *"minimize"* (with no number) are **illegal** in formal requirements because you **cannot write a pass/fail test** for "quickly"! Does "quickly" mean 5 milliseconds or 5 seconds? ModelHarness automatically blocks these in **Quarantine**!
4. **Tiered Requirement Hierarchy (`L1 → L2 → L3`):**
   - **Level 1 (System / Black-Box):** Applies to the whole system as one black box (*"CommonCoreSystem shall keep end-to-end alert latency `<= 150 ms`"*).
   - **Level 2 (Prime Item / Major Equipment):** Breaks the `150 ms` system requirement down into derived child requirements for major units (*"RDC shall acquire in `<= 20 ms`"*, *"Network transport `<= 145 ms`"*).
   - **Level 3 (Subsystem / Detailed):** Further derived child requirements (*"Guidance command `<= 70 ms`"*, *"Crew alert display `<= 75 ms`"*).
   - **Derivation Link (`derive`):** Every Level 2 and Level 3 requirement MUST point back to its parent requirement so nobody asks *"Why are we paying for this feature?"*
5. **IADT — The 4 Official Verification Methods:**
   Every requirement must specify *how* engineers will prove it passes:
   - **I — Inspection:** Visually checking drawings, code, or physical hardware (e.g., *"Does Cabinet house the GPM module?"*).
   - **A — Analysis:** Mathematical calculations, simulations, or reliability formulas (e.g., *"Availability = 99.85% × 99.85% = 99.70% >= 99.5%"*).
   - **D — Demonstration:** Turning the system on and watching it work without specialized test rigs (e.g., *"Watch a maintenance log appear on the screen"*).
   - **T — Test:** Running formal, instrumented lab/flight tests with stopwatches, thermal chambers (`-55°C`), and oscilloscopes (mandatory for most safety-critical `DAL-A` requirements!).

---

# Chapter 2: Aerospace Avionics 101 (Understanding Your Project's Domain)

Your project's three built-in pilots model **modern aircraft avionics** (the computer network inside an airplane—similar to the Boeing 787 or Airbus A350!). Knowing these 6 basic avionics concepts will make you sound like an aerospace insider.

## 2.1 What Is IMA (Integrated Modular Avionics)?
In older 1980s airplanes, every function had its own dedicated metal box and miles of separate copper wires (one box for navigation, one for fuel, one for cabin alerts, etc.)—super heavy and expensive.

Modern jets use **IMA (Integrated Modular Avionics)**: shared high-power computer cabinets connected by a deterministic aerospace Ethernet network called **ARINC 664 Part 7** (also known as **AFDX**).

Here are the exact real-world avionics boxes (called **LRUs — Line Replaceable Units**) you see in ModelHarness:

| Acronym | Full Name | Plain-English Role Inside the Airplane |
| :--- | :--- | :--- |
| **`CCR`** | **Common Computing Resource** | The rugged metal computer cabinet/rack that physically houses computing modules and manages power/weight. |
| **`GPM`** | **General Processing Module** | The "brains" (CPU blade inside the CCR cabinet) that runs flight software—computing guidance commands, monitoring faults, and triggering alerts. |
| **`FMC`** | **Flight Management Computer** | The main flight navigation & sensor monitoring computer (used in Pilot 1). |
| **`RDC`** | **Remote Data Concentrator** | A rugged translator box located near external aircraft sensors (like pitot tubes on the nose). It collects raw analog/digital sensor readings (`AirDataSample`) and puts them onto the digital network (`AirDataFrame`). |
| **`ACS`** | **Avionics Core Switch** | A high-reliability aerospace network router/switch (`ACS_A` and `ACS_B`) inside the network core. |
| **`ARS`** | **Avionics Remote Switch** | A secondary network switch (`ARS_Fwd`) located in a different physical bay of the aircraft for extra isolation. |
| **`CAS` / `GDU`** | **Crew Alerting System / Graphics Display Unit** | The cockpit pilot screens that flash red/amber warnings (`FailureAlert`, `CrewAlertSymbology`) to the pilots! |
| **`FCM`** | **Flight Control Module** | The computer that receives `GuidanceCommand` signals and moves the aircraft's wings/ailerons/rudder! |
| **`NMS` / `MaintenanceTerminal`** | **Network Management Server / Maintenance Terminal** | The mechanic's non-flight-critical logging computer that records `DiagnosticHealthLog` / `MaintenanceLog` for ground technicians after landing. |
| **`AirDataSensor`** | **External Air Data Sensor** | Physical pitot/static probes mounted **outside** the avionics system boundary (`ExternalActor`) measuring airspeed and altitude. |

## 2.2 Safety Criticality: DAL-A through DAL-E & QM
Aerospace standard **ARP4754A / DO-178C** classifies every function by its **DAL (Design Assurance Level)**—how catastrophic it would be if that function failed mid-flight:

| Level | Failure Impact | Real Example in Your Project | Redundancy Rule (`MH-09`) |
| :---: | :--- | :--- | :--- |
| **`DAL-A`** | **Catastrophic** (could cause loss of aircraft) | Flight Control (`GuidanceCommand`), Air Data (`AirDataFrame`), Crew Warnings (`FailureAlert`, `CrewAlertSymbology`) | **MUST have Dual-Redundant Disjoint Switches** (`Channel A` via `ACS_A` AND `Channel B` via `ACS_B` or `ARS_Fwd`). **ZERO Single Point of Failure!** |
| **`DAL-B`** | **Hazardous** (serious injury / major workload) | Cold-soak survival (`RDC_AirData` at `-55°C`), critical backup systems | **Dual-Redundant Switches Required** on critical flows. |
| **`DAL-C`** | **Major** | Secondary navigation/utility data | Single channel allowed. |
| **`DAL-D`** | **Minor** | Mechanic logs (`MaintenanceLog`, `DiagnosticHealthLog` to `NMS_Server`) | **Single channel (`ACS_A` only) is ALLOWED!** ModelHarness proves zero false alarms on `DAL-D`. |
| **`DAL-E` / `QM`** | **No Safety Effect** | Cabin entertainment, quality-managed utilities | Single channel allowed. |

## 2.3 Why Dual-Channel Disjoint Switches Matter (SPOF Prevention)
Imagine a `DAL-A` signal flying from `RDC` to `GPM`:
- **BAD (Single Point of Failure / SPOF):** Both Channel A and Channel B pass through `ACS_A`—OR Channel A passes through `ACS_A` and then `ACS_B` in a single chain (`RDC → ACS_A → ACS_B → GPM`). If `ACS_A` loses power or gets hit by lightning, **100% of air data dies instantly!**
- **GOOD (True Parallel Redundancy):**
  - **Path A:** `RDC → ACS_A → GPM`
  - **Path B:** `RDC → ACS_B → GPM`
  Even if `ACS_A` completely explodes, Path B via `ACS_B` keeps delivering `AirDataFrame` to `GPM` without dropping a beat!
- Your validation rule **`MH-09`** actually builds a mathematical **graph path analysis** of every switch in the model to prove that removing ANY single switch still leaves a working route from source to destination!

## 2.4 Quantitative Budgets (TPMs) & Conservation Laws
Engineers track **Technical Performance Measures (TPMs)**—real physical numbers with real scientific units—across the whole system:
1. **Additive Budgets (`Latency`, `Mass`, `Power`):**
   - The parts along a chain add up!
   - Example (Pilot 1): `FMC (40 ms)` + `ACS_A (50 ms)` + `CAS (60 ms)` = **`150 ms`**. Requirement limit = `<= 200 ms`. **Margin = `+50 ms` (PASS!)**.
   - Example (Pilot 3 Cabinet): `CCR Enclosure (16 kg)` + `GPM (6 kg)` = **`22 kg <= 28 kg`** (**Margin `+6 kg`**). Power: `75 W + 55 W = 130 W <= 180 W` (**Margin `+50 W`**).
   - **Unit-Aware Math:** If one box says `0.05 s` and another says `40 ms`, ModelHarness converts both to SI base units (`0.05 s + 0.04 s = 0.09 s = 90 ms`) automatically!
2. **Worst-Case Envelope Budgets (`Temperature`):**
   - Temperatures do NOT add up! If the requirement says *"operate down to `-55 degC`"*, the component must be rated at least as cold (e.g., `-60 degC <= -55 degC`, Margin = `+5 degC` colder!).
   - ModelHarness even handles **affine temperature conversion** (`°C ↔ Kelvin`: `K = °C + 273.15`, so `-55 degC = 218.15 K`!).
3. **Probabilistic Product Budgets (`Availability`):**
   - If a chain depends on two components in series with `99.85%` (`0.9985`) availability each, overall dispatch availability multiplies: `0.9985 × 0.9985 = 0.99700225` = **`99.70% >= 99.5%`** (**Margin `+0.20%`, PASS!**).

---

# Chapter 3: Learning SysML v2 Line-by-Line (Using Your Real Project!)

## 3.1 SysML v1 vs. SysML v2 (Why Everyone Is Moving to v2)
- **SysML v1 (2007–2024):** Built on top of software UML diagrams. Stored inside proprietary binary/XML `.mdzip` files. Hard to diff in Git, hard to automate, slow to validate outside Cameo.
- **SysML v2 (Modern OMG Standard, 2025/2026x):** Has **BOTH** a clean human-readable **Textual Notation (`.sysml` files)** AND **Graphical Diagrams** backed by the **exact same formal math/metamodel (KerML)**!
  - Because `.sysml` is plain text (like Python or C++), it works in Git, CI/CD, diffs cleanly, and can be parsed by an official open-source parser (**Open-MBEE `sysml-sdk`**) and imported directly into **CATIA Magic / Cameo 2026x**!

## 3.2 The 8 Building Blocks of SysML v2
Every `.sysml` model in ModelHarness is organized into **4 clean sub-packages** inside a root `package`:
1. **`package Requirements`** — What the system must do (`requirement def`, `requirement`, `#derivation`, `@Provenance`).
2. **`package Logical`** — What functions, operating modes/states, and data items exist, independent of physical metal boxes (`item def`, `state def`, `action def`).
3. **`package Physical`** — Real hardware boxes, plugs/ports, wires, flows, budgets, allocations, and satisfaction links (`part def`, `part`, `port def`, `port`, `connect`, `bind`, `flow`, `constraint def`, `assert constraint`, `allocate`, `satisfy`).
4. **`package Verification`** — How we prove every requirement works (`verification def`, `verification`, `verify`, `@VerificationSpec`).

### Definitions vs. Usages (The Cookie Cutter Rule!)
This is the #1 concept in SysML v2—and it's super easy once you see the analogy:
- **`def` (Definition) = A Cookie Cutter / Blueprint Class**
  - Example: `part def AlertCoreSwitch :> ACS;` means *"Here is the blueprint for an Avionics Core Switch."*
- **Usage (no `def`) = An Actual Cookie / Real Physical Instance**
  - Example: `part acsA : AlertCoreSwitch;` and `part acsB : AlertCoreSwitch;` mean *"Install TWO real switches—`acsA` and `acsB`—built from that blueprint!"*
- **`:>` (Specialization / Inherits From):**
  - `part def FMC :> LRU;` means *"An `FMC` IS-A kind of `LRU`"* (so it automatically inherits `processingLatency`, `mass`, and `powerDraw` from `AvionicsLibrary::LRU`!).
- **`:>>` (Redefinition / Setting a Specific Value):**
  - `attribute :>> processingLatency = 40 [ms];` means *"Set this specific box's `processingLatency` attribute to `40 milliseconds`."*

## 3.3 Line-by-Line Walkthrough of Your Real `pilot1_fmc_cas.sysml`
Let's read actual excerpts straight from your workspace file [`tests/golden/pilot1_fmc_cas.sysml`](file:///c:/Users/Admin/Desktop/Documents/Projects/sysmlv2/tests/golden/pilot1_fmc_cas.sysml) so you can read **any** SysML v2 screen during your demo without flinching!

### Block 1: Imports & Requirements with `@Provenance`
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
**Plain-English Translation:**
- `private import AvionicsLibrary::*;` loads our reusable avionics types (`LRU`, `ACS`, `ms`, `ARINC664Port`) and `@Provenance` metadata.
- `<'REQ-FMC-001'>` assigns the official short ID (`REQ-FMC-001`) to the requirement usage `fmcFailureAlertReq`.
- `@Provenance { ... }` stamps who approved it, why, and the **SHA-256 fingerprint (`source_text_hash`)** of the exact English sentence—which powers **Suspect Link (`MH-12`)** detection later!
- `#derivation connection` formally links child `REQ-FMC-001` back to parent `SYS-ALERT-001`.

### Block 2: Logical Behavior (No Dummy Mirror Boxes!)
```sysml
    package Logical {
        item def FailureAlert :> ARINC664Frame;

        state def SensorHealthState {
            state Normal;
            state SensorFailure;
        }

        action def DetectSensorFailure;
        action def TransmitFailureAlert;
    }
```
**Plain-English Translation:**
- `FailureAlert` is a network message payload inheriting from `ARINC664Frame`.
- `SensorHealthState` is a state machine with two operating states (`Normal` and `SensorFailure`).
- `DetectSensorFailure` and `TransmitFailureAlert` are genuine **logical functions**.
- **Architectural Hygiene Rule (#7):** We *only* put actual functions, states, and signals in `Logical`—we **never** create fake duplicate "LogicalFMC" mirror boxes for every physical box (which clutters models and wastes Cameo's 500-element cap!).

### Block 3: Physical Hardware & Port Conjugation (`Port` vs `~Port`)
```sysml
    package Physical {
        port def AlertPort :> ARINC664Port {
            out item alert : FailureAlert;
        }

        part def FMC :> LRU {
            port alertOutA : AlertPort;      // SENDER: normal AlertPort (out!)
            port alertOutB : AlertPort;
        }

        part def CAS :> LRU {
            port alertInA : ~AlertPort;      // RECEIVER: tilde ~ flips out -> in!
            port alertInB : ~AlertPort;
        }
```
**Plain-English Translation (THIS IMPRESSES EVERY ENGINEER!):**
- `port def AlertPort` defines a plug that sends `out item alert : FailureAlert`.
- On the **sender (`FMC`)**, we use `AlertPort` directly → it sends `FailureAlert` **OUT**.
- On the **receiver (`CAS`)**, we put a tilde **`~`** (`~AlertPort`, called **Conjugation**) → it flips `out` into **`in`** so `CAS` receives `FailureAlert` **IN**!
- If an engineer accidentally forgets the `~` on `CAS`, they just plugged an **output into an output**—and our rule **`MH-03`** catches it instantly using the real `sysml-sdk` `ConjugatedPortTyping` AST node!

### Block 4: System Boundary (`bind`), Connections, Flows & Budgets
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
```
**Plain-English Translation:**
- `bind sensorBoundaryIn = fmc.faultIn;` enforces **System Boundary Discipline (`MH-08`)**: an external sensor outside `AlertSystem` is NEVER allowed to reach illegally inside and wire directly to `fmc`—it MUST enter through the outer SoI boundary port `sensorBoundaryIn`, which then delegates (`bind`) inside to `fmc`!
- `connect` creates the physical wire; `flow` declares the actual `FailureAlert` data traveling along it with `@FlowAssurance` redundancy metadata.
- `assert constraint` binds the live formula `40 [ms] + 50 [ms] + 60 [ms] <= 200 [ms]` directly to the hardware attributes!

### Block 5: Traceability Closure (`allocate`, `satisfy`, `verify`)
```sysml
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
**The 4-Chain Traceability Loop (Complete!):**
1. **`derive`** links `REQ-FMC-001` → parent `SYS-ALERT-001`.
2. **`allocate`** places Logical function `detectSensorFailure` → Physical box `fmc`.
3. **`satisfy`** proves Physical box `fmc` fulfills `REQ-FMC-001`.
4. **`verify`** binds Formal Test Case `VerifyFmcFailureAlert` (`Test`, `DAL-A`) → `REQ-FMC-001`.

---

# Chapter 4: The Core Philosophy — Why AI Must Be Caged

Before diving into the 6 layers of ModelHarness, understand **why this architecture wins every technical review**.

If someone pitches *"I hooked GPT/Claude/Llama up to generate SysML v2 files!"*, experienced aerospace engineers immediately reject it for 4 fatal reasons:
1. **Syntax & Semantic Hallucinations:** LLMs invent invalid SysML v2 keywords, drop `~` conjugations, create broken references, or mix up `ms` and `s`.
2. **Non-Determinism:** Even at `temperature = 0`, GPU floating-point differences or prompt tweaks produce different models every run. Safety standards (**DO-178C / ARP4754A**) demand **repeatable, auditable toolchains**.
3. **Silent Guesswork on Bad Requirements:** If you feed an LLM *"The plane shall react quickly"*, an LLM happily hallucinates `50 ms` out of thin air—which is **catastrophically dangerous**!
4. **Destructive Edits:** Engineers spend months laying out diagrams in Cameo. An AI script that regenerates and overwrites their files is immediately banned.

### The 5 Non-Negotiable Architectural Guardrails of ModelHarness (`AGENTS.md`)
1. **Strict AI Boundary:** LLMs are invoked **ONLY in Layer 1** to extract structured Pydantic v2 JSON (`IntentBundle`). An explicit regex firewall (`RAW_SYSML_LEAK_RE` in `pipeline/llm_adapter.py`) **immediately crashes with `SysMLBoundaryViolationError`** if an LLM ever tries to output raw SysML syntax like `package`, `part def`, or `satisfy`!
2. **Zero AI in Layers 2–5:** Downstream rule mapping, multi-requirement assembly, math rollups, validation, and `.sysml` emission are **100% deterministic Python + Rust (`zen-engine`, `sysml-sdk`)**. Running Layers 2–5 ten times produces **10/10 bit-for-bit identical `.sysml` files** (verified by SHA-256).
3. **Quarantine Over Guessing:** Vague requirements (Layer 0) or unknown engineering patterns (Layer 2) are **never guessed**—they are deterministically routed to the **Quarantine Queue** for human clarification.
4. **Real Parser Only (Zero Regex):** Every parse, lint, diff, report, and diagram reads the real **Open-MBEE `sysml-sdk 0.3.1`** typed AST (backed by Rust native library `sysmlv2_abi.dll` + official OMG Standard Library).
5. **Human-in-the-Loop Cryptographic Sign-Off:** Nothing compiles without passing through **Gate 1**, where a human engineer reviews tabular allocations, writes mandatory rationales for any edits, and seals the baseline with a tamper-evident **SHA-256 digest**.

---

# Chapter 5: Deep Dive Into the 6-Layer Pipeline (Layer 0 → Layer 5)

Let's follow a single requirement—**`REQ-FMC-001`**—all the way through all 6 layers so you know *exactly* what happens inside the code at every millisecond!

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

## 5.1 Layer 0 — The Deterministic Quality Screening Gate (`pipeline/quality_gate.py`, `pipeline/reqif_loader.py`)
- **Zero AI.** Pure deterministic Python.
- **Ingestion:** Reads `.csv`, `.xlsx`, and **OMG ReqIF 1.2 (`.reqif` / `.reqifz`)** (the international XML exchange format used by IBM DOORS Next, Siemens Polarion, and Jama).
  - **Security (`SA-3`):** Rejects malicious XML `<!DOCTYPE` / `<!ENTITY` ("Billion Laughs" DoS attacks) upfront before parsing.
  - **Smart Column Alias Mapper:** Automatically maps real-world spreadsheet columns (`Object Identifier` → `req_id`, `Derived From` → `parent_req_id`, `Requirement Text` → `text`, `Safety Level` → `dal`, `Subsystem` → `owner`).
- **Checks performed on every row:**
  1. Required metadata present (`req_id`, `text`, valid `dal`, valid `IADT` verification method, `owner`, mandatory `shall`).
  2. **EARS Classification:** Ubiquitous, State-Driven (`while`), Event-Driven (`when`), Unwanted (`if`), Optional (`where`), or Complex.
  3. **Compound Detection:** Recognizes when one sentence contains multiple linked claims (trigger + flow + timing bound) so downstream layers preserve all of them together.
  4. **Vagueness Firewall:** Blocks subjective terms (`quickly`, `safely`, `adequate`, `efficiently`, `fast`, `robust`, `seamlessly`, `properly`, unbounded `minimize`/`maximize`).
  5. **Pack Anatomy Slots & Co-Required Triads (`strict` mode):** In `structured_slot_profile`, an event-triggered functional requirement MUST include all 3 pieces of the triad: `[event_trigger, input_interface, response_timing]`. Missing any one quarantines the row with exact remediation hints!
  6. **Assurance Rigor Advisories (`SE-6`):** Flags if a safety-critical `DAL-A`/`DAL-B` performance or environmental requirement mistakenly specifies `Inspection` instead of `Test` or `Analysis`.

## 5.2 Layer 1 — Purpose-Built 3-Store RAG, SQLite Cache & Bounded AI Extractor (`pipeline/retriever.py`, `pipeline/extraction_cache.py`, `pipeline/extractor.py`, `pipeline/llm_adapter.py`)
Only rows that **PASS Layer 0** ever reach Layer 1!

### What Is "3-Store RAG" and Why NOT Index SysML PDFs?
Many teams make the mistake of dumping a 1,000-page SysML v2 specification PDF into a vector database. That makes LLMs hallucinate syntax! We **never** put grammar PDFs in RAG because Layers 2–5 guarantee grammar deterministically. Instead, we retrieve strictly from **3 tiny, high-precision stores**:
1. **Store 1 — Canonical Glossary & Library Catalog (`glossary.yaml` + `AvionicsLibrary.sysml`):** Maps human synonyms (`"Flight Management Computer" → FMC`, `"Crew Alerting System" → CAS`) and defines boundary roles (`soi`, `internal`, `external`) and base hardware types (`LRU`, `ACS`, `RDC`, `GPM`).
2. **Store 2 — Dynamic Active Model Index (`sysml-sdk`):** As requirements are extracted one-by-one (or when merging into an existing Cameo `.sysml` baseline), Store 2 indexes every component, port, and signal already introduced so Requirement #5 uses the exact same `AirDataFrame` and `GPM` introduced in Requirement #2!
3. **Store 3 — Approved Few-Shot Extraction Bank (`examples.yaml`):** Curated, engineer-approved `(English sentence → structured JSON)` examples demonstrating how to preserve multi-claim compound requirements.

- **Retrieval Engine:** Uses pure **`rank-bm25`** offline with zero external dependencies by default. If you configure `EMBEDDING_MODEL=nomic-embed-text` in `.env`, it automatically upgrades to **Hybrid BM25 + ChromaDB MMR fused via Reciprocal Rank Fusion (RRF)**.
- **Composite-Key SQLite WAL Cache (`pipeline/extraction_cache.py`):** Caches extractions by `SHA-256(requirement_row || pack_sha256 || store1_2_digest || schema_version)`. Re-running unchanged specs is instant; changing a single word in a requirement OR editing a YAML pack rule automatically invalidates the cache key!
- **Dual-Provider AI Adapter (`pipeline/llm_adapter.py`):**
  - **Local Ollama** (`LLM_PROVIDER=ollama`, default `qwen2.5-coder:14b` or `gemma4:12b`, `temperature=0`, JSON Schema enforced).
  - **Enterprise OpenAI-Compatible API** (`LLM_PROVIDER=openai_compat` with `LLM_BASE_URL` and `LLM_API_KEY` from `.env`).
- **Post-Decode Grounding Verifier (`verify_slot_grounding`):** After the LLM returns JSON, deterministic Python checks every extracted slot value against the raw requirement text and Store 1/2 glossary. If the LLM invented a word not grounded anywhere (e.g., `"HallucinatedQuantumDrive"`), it tags `UNGROUNDED_SLOT:<slot_id>` in `ambiguity_flags` so the human reviewer immediately sees an amber warning!

### Concrete Peek: What Does Layer 1 Actually Output? (Real `pilot1_signed.json` Excerpt)
Notice there is **ZERO SysML v2 syntax** here—just clean, typed Pydantic JSON facts pulled straight from [`tests/inputs/pilot1_signed.json`](file:///c:/Users/Admin/Desktop/Documents/Projects/sysmlv2/tests/inputs/pilot1_signed.json):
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
    },
    {
      "claim_type": "behavior_state",
      "behavior_kind": "state",
      "name": "SensorHealthState",
      "allocated_to": "FMC",
      "states": ["Normal", "SensorFailure"]
    }
  ]
}
```
Notice how one single English sentence (*"When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms"*) stays **linked together** inside one bundle (`entity` + `interface_flow` + `behavior_state` + `constraint`)—AND notice the LLM wrote `"Flight Management Computer"` and `"Crew Alerting System"`, which Layer 3 will deterministically canonicalize to `FMC` and `CAS` via Store 1!

## 5.3 Gate 1 — Human Sign-Off & Cryptographic SHA-256 Sealing (`pipeline/human_gate.py`, `core/schemas.py`)
- Engineers never have to read curly-brace JSON! `Gate1Session.bundle_to_se_tables()` projects each extracted `IntentBundle` into 4 clean spreadsheets:
  1. **Blocks, Functions & Operational Modes**
  2. **Ports, Directed Flows & Redundancy Switches (`Switch A` / `Switch B`)**
  3. **Parametric Budgets (Latency, Mass, Power, Temp, Availability)**
  4. **Requirement Anatomy Slots**
- **Configuration Management (CM) Control:** If the engineer edits any cell, `apply_se_tables_edit()` **rejects saving** unless a non-empty **engineering rationale** is provided (`BaselineSignatureError`).
- **SHA-256 Sealing (`SignedBaseline.seal()`):** Serializes all approved bundles canonically (`frozen=True`, `strict=True`, `extra="forbid"`) and computes a 64-character `bundle_sha256` + records `pack_id`, `pack_sha256`, `reviewer_id`, `timestamp`, and `rationale`.
- **Tamper Protection:** Before Layer 2 runs, `assert_valid_signature()` recomputes the SHA-256 hash. If anyone secretly edited even a single character in the signed JSON file, compilation **halts immediately**!

## 5.4 Layer 2 — Architecture Decision Tables (YAML → Rust `zen-engine`) (`pipeline/adt/`)
Instead of burying engineering rules inside messy `if/elif` Python spaghetti, mapping rules are written in **human-readable, PR-reviewable YAML tables** (`packs/<pack_id>/rules/01_entities.yaml` .. `05_relationships.yaml`).
- Example from [`packs/ears_incose_default/rules/02_interfaces.yaml`](file:///c:/Users/Admin/Desktop/Documents/Projects/sysmlv2/packs/ears_incose_default/rules/02_interfaces.yaml):
  - **IF** `verb` is `"transmit"` AND `dal` is `"DAL-A"` AND `is_boundary_crossing == false` AND `has_dual_switches == true`
  - **THEN** emit `ADT-IF-003` → `arinc664_dual_channel_flow` with `sender_base_receiver_conjugated` and `dual_channel_distinct_switches`!
  - **IF** `dal` is `"DAL-D"` AND `has_dual_switches == false`
  - **THEN** emit `ADT-IF-007` → `arinc664_single_channel_flow` (`single_channel_exempt`)!
- `compile_jdm.py` deterministically compiles those YAML tables into **GoRules JDM JSON** executed inside the blazing-fast Rust **`zen-engine`** (~12 microseconds per rule!).
- Supports both `hit_policy: first` (single winning rule) and `hit_policy: collect` (multi-edge rules firing simultaneously for `allocate`, `satisfy`, `refine`, `trace`, `verify`).
- **No Guessing Rule:** If a claim matches zero rows, `zen-engine` returns `{}` → raises `UnmappedPatternError` (Quarantine) rather than guessing!

### Concrete Peek: What Does a Real YAML ADT Rule Look Like?
Excerpt from [`packs/ears_incose_default/rules/02_interfaces.yaml`](file:///c:/Users/Admin/Desktop/Documents/Projects/sysmlv2/packs/ears_incose_default/rules/02_interfaces.yaml):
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
Any chief systems engineer—even one who does not write Python—can open this YAML file in a pull request, read it in 5 seconds, and audit the exact architectural policy!

## 5.5 Layer 3 — Multi-Requirement Canonical Assembler (`core/assembler.py`)
Real models aren't 1 requirement—they are 10 to 500 interconnected requirements that refer to the same boxes, ports, and signals! Layer 3 merges all directives into a single clean, deduplicated **`SemanticModelGraph`**:
- **Canonical Alias Resolution:** `"Flight Management Computer"`, `"FMC"`, and `"fmc"` all merge into ONE single `FMC` block—zero duplicate `part def`s!
- **Logical/Physical Hygiene:** Only genuine actions/states go in `Logical` and get `allocate`d to `Physical` blocks.
- **Black-Box SoI Allocation (`SE-1`):** Level 1 system-wide requirements can be satisfied directly by the root `SystemOfInterest` block (`CommonCoreSystem`).
- **Unilateral Boundary Port Auto-Wiring (`SE-2`):** If Requirement A says *"RDC transmits `NavStateFrame` via `NavStatePort`"* (without naming receiver) and Requirement B says *"GPM receives `NavStateFrame` via `NavStatePort`"* (without naming sender), Layer 3 automatically pairs them across requirements and wires `rdc.navStateOut → gpm.~navStateIn`!
- **Semantic Naming (`SE-8`):** Turns `L1-CCS-001` into clean readable identifiers (`commonCoreSystemDistributeFlightCriticalReq` with short ID `<'L1-CCS-001'>`).
- **Cross-Requirement Conflict Detection:** Detects if two requirements give contradictory budgets or illegal SoI self-flows and logs explicit `GraphConflict` records.

## 5.6 Layer 5 — Multi-Projection Deterministic SysML v2 Emitter (`core/emitter.py`)
*(Notice Layer 5 emits canonical text, which Layer 4 immediately parses and validates!)*
- Emits clean, readable, Cameo-tested SysML v2 textual notation normalized to **UTF-8 with Unix LF (`\n`) line endings** (`write_canonical_utf8_lf`) so the on-disk file's SHA-256 **matches `emit_and_hash()` bit-for-bit on Windows and Linux!**
- **Three Export Modes for CATIA Magic:**
  1. **Single-File Bundled (`--bundle`):** Embeds `AvionicsLibrary`, `TraceabilityLibrary`, and `ConceptProfileLibrary` inside one `.sysml` file → 1-click import into a fresh Cameo project!
  2. **Modular Package (`.sysml`) + Shared Libraries (`.zip`):** Import shared libraries once, then import multiple modular packages into the same Cameo project without duplicating library definitions.
  3. **Federated Owner Shards (`--partition-by owner`):** Splits a large model into `SharedInterfaces.sysml` + one file per subsystem team (`Subsystem_Network_Team.sysml`, `Subsystem_Flight_Controls.sysml`, etc.) so multiple teams can work in Git without merge conflicts!

## 5.7 Layer 4 — The 3-Stage Formal Verification Engine (`core/parser_adapter.py`, `validation/rules.py`)
During preflight testing, we discovered a critical quirk in Open-MBEE `sysml-sdk 0.3.1`:
- Syntax errors crash immediately during `Model.from_toolkit(...)`.
- **HOWEVER**, unresolved references (like typing a port as `: NonExistentPort`) load **silently** without error until you actively traverse the AST pointer (`UnresolvedReference`)!

Therefore, Layer 4 **ALWAYS runs 3 mandatory stages** (wrapped inside a 16 MB Windows worker thread stack helper `threading.stack_size(16 * 1024 * 1024)` + deterministic `LoadedModel.close()` C-heap session cleanup):
1. **Stage 1:** Parse with Open-MBEE `sysml-sdk` + official OMG Standard Library (`MH-01`).
2. **Stage 2:** Deep Reference Walker inspecting every `ownedRelationship`, `ownedTyping`, port, connection, flow, allocation, constraint, and requirement target (`MH-02`).
3. **Stage 3:** Execute all semantic, wiring, math, redundancy, hierarchy, and provenance rules (`MH-03` through `MH-14`).

---

# Chapter 6: All 14 Verification Rules Explained (`MH-01` Through `MH-14`)

Every rule in [`validation/rules.py`](file:///c:/Users/Admin/Desktop/Documents/Projects/sysmlv2/validation/rules.py) has a dedicated fault-injection test model in `tests/broken_models/` proving it catches real engineering bugs!

| Rule ID | Official Name | What Bug It Catches (Plain English) | Real-World Consequence If Missed | Profile |
| :---: | :--- | :--- | :--- | :---: |
| **`MH-01`** | **OMG SysML v2 Syntax** | Missing semicolons, mismatched braces, invalid SysML v2 keywords (`ToolkitError`). | CATIA Magic / Cameo refuses to import the file at all. | General & Strict |
| **`MH-02`** | **Deep Reference Integrity** | Pointing to a type, port, part, or requirement that does not exist (`UnresolvedReference`). | Silent broken links in Cameo (red unresolved proxies everywhere). | General & Strict |
| **`MH-03`** | **Port Conjugation & Directionality** | Plugging `out` into `out` (missing `~` on receiver) OR plugging `~in` into `~in` (sender accidentally conjugated). | Reversed hardware/software interface—two boxes both trying to transmit on the same pin! | General & Strict |
| **`MH-04`** | **Flow Endpoint & Payload Compatibility** | Sending a `MaintenanceLog` payload through a port declared to carry `FailureAlert`, or wiring incompatible port types. | Data corruption or runtime deserialization crash on the avionics bus. | General & Strict |
| **`MH-05`** | **Requirement Satisfaction Coverage** | A requirement exists in the model, but **no** part/block has a `satisfy` relationship fulfilling it. Also computes **Reverse Traceability (`SE-4`)** flagging untraced "gold-plated" hardware! | You forgot to build a customer requirement—or built unapproved mystery hardware! | General & Strict |
| **`MH-06`** | **V-Model Verification Closure** | A requirement has no `verify` case, OR its `@VerificationSpec` method isn't one of the 4 official IADT methods (`Inspection`, `Analysis`, `Demonstration`, `Test`). | Regulators reject certification because there's no proof the requirement will be tested. | General & Strict |
| **`MH-07`** | **Bound Constraint Discipline** | Floating/unbound constraints that aren't tied to actual part attributes (`actualLatency <= maxLatency` with no inputs wired!). | "Paper math" that looks nice in a diagram but never actually checks real component numbers. | General & Strict |
| **`MH-08`** | **System Boundary Discipline** | An `ExternalActor` (outside the system) illegally bypassing the `SystemOfInterest` boundary to connect straight to an internal LRU without a boundary port + `bind`. | Broken ICD boundary—nobody owns the external aircraft connector pinout! | General & Strict |
| **`MH-09`** | **DAL-Gated Redundancy (No SPOF)** | A safety-critical **`DAL-A` or `DAL-B`** flow has 0 switches, only 1 switch, or 2 switches wired in series (so removing 1 switch breaks all paths!). **Smart Exemption:** `DAL-C`/`DAL-D`/`DAL-E`/`QM` single-switch flows PASS with zero false positives! | Single lightning strike or switch power loss wipes out flight controls! | General & Strict |
| **`MH-10`** | **Quantitative Budget Rollup (Unit-Aware Math)** | Evaluates every `assert constraint` mathematically using real unit conversion (`ms ↔ s`, `kg ↔ g ↔ lb`, `W ↔ mW ↔ kW`, `degC ↔ K` affine `+273.15`, `MBps ↔ Mbps`, `pct * pct` availability products) and checks `<=`, `<`, `>=`, `>`, `==` with exact margin! | Aircraft system misses timing deadline (`220 ms > 200 ms`, margin `-20 ms`) or exceeds rack mass/power limit! | General & Strict |
| **`MH-11`** | **Derivation & Scale Hygiene** | Orphan derived requirements missing a parent `#derivation` link, OR total element count exceeding **CATIA Magic Community Edition's 500-element cap** (`WARN` above 350, `ERROR` above 500). | Untraceable requirement creep or a model that refuses to load in Cameo CE. | General & Strict |
| **`MH-12`** | **Provenance & Suspect Link Detection** | Missing required `@Provenance` fields (`req_id`, `source_text_hash`, `approver_id`, `rationale`, etc.), OR the `source_text_hash` stored in the `.sysml` model **no longer matches** the current requirement text in the CSV/Excel/ReqIF file! | Requirements drifted in DOORS/Excel after modeling—your blueprint is silently obsolete! | **Strict Only** |
| **`MH-13`** | **Pack Slot Anatomy & Multi-Edge Closure** | Checks that pack-governed requirements populated mandatory anatomy slots (including co-required triads like `[event_trigger, input_interface, response_timing]`) and emitted all required traceability edges (`allocate`, `satisfy`, `refine`, `verify`). | Incomplete event-triggered specifications slip into design without defining which port triggers them. | Pack-Active |
| **`MH-14`** | **Hierarchy Ordering & Vertical Budget Conservation** | Checks that child requirements never claim a higher tier than their parent (e.g., `Level1_System` derived from `Level3_Subsystem` = illegal!) AND verifies vertical budget conservation across parent-child specs (e.g., child cold-soak `-40 degC` violates parent `-55 degC` envelope!). | Subsystem team secretly relaxes a budget, breaking the parent system guarantee! | Pack-Active |

### Understanding `--profile general` vs. `--profile strict`
- **`general` profile:** Designed for **Day-2 Audit Mode on ANY hand-authored CATIA Magic / Cameo `.sysml` export**—even models created completely outside ModelHarness that don't have `@Provenance` tags! It skips `MH-12` cleanly while still enforcing syntax, deep refs, `~Port` conjugation, boundary discipline, DAL-A redundancy, and unit-aware math (`MH-01`..`MH-11`).
- **`strict` profile:** Designed for **governed ModelHarness baselines** and **Suspect Link audits**—enforces all rules including full `@Provenance` metadata and cryptographic `source_text_hash` cross-checking against your CSV/ReqIF source (`MH-12`).

## 6.2 Seeing Real Bugs Caught Red-Handed (`tests/broken_models/`)
Here is an actual broken `.sysml` file from [`tests/broken_models/broken_mh03_backwards_conjugation.sysml`](file:///c:/Users/Admin/Desktop/Documents/Projects/sysmlv2/tests/broken_models/broken_mh03_backwards_conjugation.sysml). Notice how subtle this real aerospace bug is to the naked eye:

```sysml
part def FMC :> LRU {
    port alertOut : AlertPort;      // out item alert : FailureAlert
}
part def CAS :> LRU {
    /* DEFECT: Missing ~ conjugation on receiver port! */
    port alertIn : AlertPort;       // BUG! Also 'out' instead of '~AlertPort' ('in')!
}
```
- **Why regex fails here:** Both lines look like valid SysML v2 syntax! Even Open-MBEE `sysml-sdk`'s parser loads this file with **ZERO syntax errors**!
- **How ModelHarness catches it:** Layer 4 walks the real AST `connect` and `flow` endpoints, checks `ConjugatedPortTyping` on both ends, sees `out → out` (`direction_mismatch`), and immediately flags **`MH-03 ERROR`**—and in the **Excel ICD sheet**, marks that row `[MISMATCH] out -> out`!

### Complete Catalog of All 14 Fault-Injection Test Models
You can run **any** of these live in Studio (`Day-2 Audit & ECR Lab → Read-Only Audit`) during a demo:
1. `broken_mh01_syntax_error.sysml` — Invalid SysML v2 grammar (`MH-01`)
2. `broken_mh02_unresolved_ref.sysml` — Port typed by a non-existent `GhostPort` (`MH-02` Stage 2 Deep Walker)
3. `broken_mh03_backwards_conjugation.sysml` — Missing `~` on receiver `CAS.alertIn` (`MH-03`)
4. `broken_mh03_sender_conjugated.sysml` — Accidental `~` on sender `FMC.alertOut` (`MH-03`)
5. `broken_mh04_payload_mismatch.sysml` — Wrong item payload flowing across a typed port (`MH-04`)
6. `broken_mh05_unsatisfied_req.sysml` — Requirement with zero `satisfy` links (`MH-05`)
7. `broken_mh06_missing_verify.sysml` — Requirement missing `verify` case (`MH-06`)
8. `broken_mh07_floating_constraint.sysml` — Unbound math constraint not wired to attributes (`MH-07`)
9. `broken_mh08_boundary_bypass.sysml` — External actor wired straight to internal LRU (`MH-08`)
10. `broken_mh09_dala_single_switch_spof.sysml` — `DAL-A` flow routed through only 1 switch (`MH-09`)
11. `broken_mh10_latency_budget_exceeded.sysml` — Latency chain sums higher than limit (`MH-10`)
12. `broken_mh10_mixed_units_exceeded.sysml` — Mixed `s` + `ms` chain exceeds budget after SI conversion (`MH-10`)
13. `broken_mh11_orphan_derived_req.sysml` — Derived requirement missing parent `#derivation` (`MH-11`)
14. `broken_mh12_missing_provenance.sysml` — Missing `@Provenance` metadata under `strict` profile (`MH-12`)


---

# Chapter 7: Advanced Capabilities That Set ModelHarness Apart

Once you understand the 6-layer pipeline and the 14 rules, these **7 advanced capabilities** are what transform ModelHarness from a student prototype into an enterprise-grade Systems Engineering platform.

## 7.1 Declarative YAML Governance Packs (`packs/`) & Zero-Code Domain Portability
Most engineering tools hardcode one company's rules directly inside Python/Java code. If a new program (say, Satellites instead of Avionics) uses different terminology, different safety levels (`ASIL-D` instead of `DAL-A`), or different rules, you have to rewrite the software.

ModelHarness cleanly separates **Mechanism (Python + Rust)** from **Policy (YAML Governance Packs)**! Each pack lives in its own folder under `packs/<pack_id>/`:
- `pack.yaml` — Assurance levels, vague-word blacklist, rigor rules (`SE-6`), hierarchy levels (`L1/L2/L3`), conservation laws (`additive`, `worst_case_min`, `probabilistic_product`), and metric definitions (`latency`, `mass`, `power`, `temperature`, `availability`, `data_rate`).
- `grammar_slots.yaml` — Requirement categories (`functional_performance`, `design`, `environmental`, `suitability`), mandatory slots, and co-required triads.
- `ontology_profile.yaml` — How concepts map onto SysML v2 stereotypes (`@ResourceArtifact`, `#resourceArtifact`, etc.).
- `glossary.yaml` — Canonical component names, aliases, boundary roles (`soi`/`internal`/`external`), and base types.
- `examples.yaml` — Approved few-shot examples for Store 3 RAG.
- `rules/01_entities.yaml` .. `05_relationships.yaml` — Architecture Decision Tables compiled into `zen-engine` JDM.
- `libraries/*.sysml` — Optional domain-specific SysML v2 profile libraries (`ConceptProfileLibrary.sysml`).

**Two Packs Ship Out of the Box:**
1. **`ears_incose_default`** — Clean open ISO/IEC/IEEE 29148 + INCOSE + EARS baseline (powers Pilots 1 & 2).
2. **`structured_slot_profile`** — Strict 4-category anatomy matrix, 13 typed slots, 8 canonical avionics archetypes, co-required event-trigger triads, and 3-tier vertical conservation laws (powers Pilot 3).

**Proven Zero-Code Portability:** In `tests/test_v2_1_packs_incremental_and_service.py`, test `test_vr2_zero_code_third_domain_spacecraft_thermal_and_power_pack_portability` dynamically creates a brand-new **Spacecraft Thermal & Electrical Power YAML Pack** (`Mission → Spacecraft → Payload`, `-135 degC` cryogenic survival + bus `W` power conservation) and compiles + verifies it end-to-end with **ZERO Python code edits**!

## 7.2 Three SysML v2 Notation Projections (From One Model Graph!)
Different companies prefer different SysML v2 visual styles. From the **exact same neutral `SemanticModelGraph`**, ModelHarness can emit any of **3 valid OMG SysML v2 projections** (you can even toggle them live in the top bar of ModelHarness Studio!):
1. **`vanilla`** — Pure, unadorned standard OMG SysML v2 (`part gpmFlight : GpmFlight;`). Maximum portability across every tool.
2. **`metadata_tags`** — Attaches formal `@ConceptTag` metadata annotations (`@ResourceArtifact;`, `#refine connection`, `#trace connection`, `@Rationale`) inside elements for rich ontology tagging.
3. **`semantic_dsl`** — Uses OMG `Metaobjects::SemanticMetadata` domain keywords directly in front of declarations (`#resourceArtifact part gpmFlight : GpmFlight;`, `#systemFunction perform action ...`)—turning SysML v2 into a clean, domain-specific engineering language!

All 3 projections parse cleanly in Open-MBEE `sysml-sdk` and pass **14/14 rules**!

## 7.3 Lossless Day-2 Baseline Merging (`core/baseline_merger.py`)
**The #1 Question on Day 2:** *"We imported your starter `.sysml` model into CATIA Magic, and then our mechanical and thermal teams added custom packages (`package UserExtensions`, `ThermalBracket`, trade studies) inside Cameo. Now a requirement changed in DOORS—if we re-run ModelHarness, will it wipe out our Cameo work?"*

**Answer: NO!** When you pass `--baseline existing_cameo.sysml` to `mh compile`:
1. `extract_unmanaged_slices()` locates all human-authored packages outside ModelHarness's managed sections (`Requirements`, `Logical`, `Physical`, `Verification`) using byte-accurate slicing that works identically on **Windows CRLF (`\r\n`)** AND **Linux LF (`\n`)** files!
2. It merges the updated delta requirement(s) with the untouched baseline requirements.
3. It re-injects all human-authored packages verbatim!
4. **Mathematical Idempotency Law (`SA-5`):** Merging the same delta twice produces the exact same file hash: `SHA256(merge(merge(B, D), D)) == SHA256(merge(B, D))`.

## 7.4 Plain-English 10-Bucket AST Semantic Diff (`validation/semantic_diff.py`)
Comparing two `.sysml` files with `git diff` is noisy—reordering lines or changing whitespace triggers false diffs. ModelHarness parses **both** `.sysml` revisions into real Open-MBEE `sysml-sdk` ASTs and compares them semantically across **10 engineering buckets**:
1. Parts & LRUs
2. Ports & Conjugation *(catches `~AlertPort` flipped to `AlertPort` immediately!)*
3. Connections & Bindings
4. Directed Flows & Payloads
5. Constraints & Budgets
6. Requirements & Text
7. `satisfy` Links
8. `verify` Cases & IADT Methods
9. States & Actions
10. Allocations, Derivations, Refines & Traces

Output is plain English: e.g., *"Port conjugation modified on `CAS::alertIn`: `~AlertPort` (conjugated) → `AlertPort` (non-conjugated)."*

## 7.5 Transitive BFS Change Impact / Blast Radius (`validation/blast_radius.py`)
When a requirement changes (e.g., `L2-CCS-005` in Pilot 3), how do you know what else in the aircraft is affected?
ModelHarness builds an in-memory dependency graph directly from the parsed AST (`derive`, `trace`, `satisfy`, `allocate`, `refine`, `flow`, `verify`) and runs a **Breadth-First Search (BFS)** starting from the changed requirement ID(s):
- **Impacted Requirements:** Walks downward through child derived specs (`L2-CCS-005 → L3-CCS-006, L3-CCS-007`).
- **Impacted LRUs / Blocks:** Finds every hardware box satisfying or allocated from those requirements (`rdcAirData`, `gpmFlight`, `acsA`, `acsB`, `fcmPrimary`, `gduPrimary`).
- **Impacted Flows & Ports:** Identifies every wire/signal touching those blocks.
- **V&V Verification Cases to Re-Run:** Lists the exact formal tests that must be re-executed for recertification (`VerifyL2Ccs005`, `VerifyL3Ccs006`, `VerifyL3Ccs007`)!

## 7.6 Interactive What-If ECR & Switch Outage Simulator (`service/studio_ops.py`)
Exclusive to **ModelHarness Studio**, engineers don't have to edit their real Cameo model to test an Engineering Change Request (ECR):
1. **Spec Drift What-If:** Pick any requirement (`L2-CCS-005`), edit its limit (`145 ms → 40 ms`), and click **Simulate ECR Impact** → instantly computes:
   - Word-by-word red/green diff,
   - Live proposed budget margin (`55 ms` actual vs `40 ms` proposed = **`-15 ms BUDGET EXCEEDED`**),
   - Real `MH-12` Suspect Link hash mismatch, and
   - Full Transitive V&V Blast Radius (`43` impacted elements, `3` test cases to re-run)!
2. **DAL-A Switch Outage SPOF Drill:** Pick a switch (`ACS_B`) and click **Simulate Switch Outage** → reroutes traffic onto surviving switch `ACS_A` in an isolated temporary model and runs real `sysml-sdk` `MH-09` validation so you watch real Single-Point-of-Failure diagnostics light up!

## 7.7 AST-Driven Engineering Reports & 3 Pure-Python SVGs (`validation/reports.py`, `validation/svg_views.py`)
Every single deliverable is generated directly from the validated `sysml-sdk` AST (never from stale CSV copies!):
- **4-Sheet Excel Workbook (`ModelHarness_Report.xlsx`):**
  1. `RTM` (Requirements Traceability Matrix with exact `@TracedTo` joins and Suspect Flag)
  2. `ICD` (Interface Control Document showing real `out → in` vs `[MISMATCH] out → out` conjugation + flow-only latency budgets)
  3. `N2_Matrix` (Component-to-Component interaction grid)
  4. `Audit_Log` (All 12 or 14 rules with error/warning counts & notes)
- **Standalone HTML Engineering Report (`ModelHarness_Report.html`):** Embeds crisp vector SVGs + tables in one email-ready file.
- **3 Zero-Dependency Interactive XML SVGs:**
  1. **SE Vee Lifecycle Closure Diagram** (`SRR → SFR/PDR → CDR → TRR/SVR`)
  2. **Multi-Edge Requirement Traceability Diagram** (`derive/trace`, `refine/allocate`, `satisfy`, `assert constraint`, `verify`)
  3. **Physical Interconnection Block Diagram (IBD)** with external actors, SoI boundary proxy ports, dashed internal `bind` delegation, de-overlapped flow labels, `>20`-part neighborhood scoping (`SA-6`), and bottom budget margin strip!

---

# Chapter 8: Complete Walkthrough of All 4 Built-In Projects

Knowing the exact story and numbers behind all 4 built-in projects makes your demo effortless.

## Project 1: Flight Alert (`FMC → CAS`) — *The Clean Starter Story*
- **Files:** `tests/inputs/pilot1_reqs.csv` + `pilot1_signed.json` + `tests/golden/pilot1_fmc_cas.sysml`
- **Pack:** `ears_incose_default` | **Validation:** `12/12 PASS`
- **The Story (2 Requirements):**
  1. `SYS-ALERT-001` *(Top-Level, DAL-A, Test)*: Avionics Alert System notifies flight crew of critical sensor failures within certified latency limits.
  2. `REQ-FMC-001` *(Derived from `SYS-ALERT-001`, DAL-A, Test)*: *"When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms."*
- **What It Proves:**
  - Compound requirement preservation (`SensorFailure` state + `FailureAlert` flow + `200 ms` budget stay linked!).
  - Exact Port Conjugation (`FMC.alertOutA : AlertPort` → `CAS.alertInA : ~AlertPort`).
  - Dual-redundant `DAL-A` switches (`ACS_A` & `ACS_B`).
  - Exact Latency Math: **`40 ms (FMC) + 50 ms (ACS) + 60 ms (CAS) = 150 ms <= 200 ms`** (**Margin: `+50 ms`**).

## Project 2: ARINC 664 IMA Platform — *Multi-Requirement Merging & DAL-D Exemption*
- **Files:** `tests/inputs/pilot2_reqs.csv` + `pilot2_signed.json` + `tests/golden/pilot2_arinc664.sysml`
- **Pack:** `ears_incose_default` | **Validation:** `12/12 PASS`
- **The Story (7 Interconnected Requirements):**
  - `SYS-IMA-001` *(Parent)*: Top-level IMA platform spec.
  - `REQ-IMA-001`: `CCR` houses `GPM` and executes air data monitoring (`Inspection`).
  - `REQ-IMA-002`: External `AirDataSensor` sends `AirDataSample` through the **SoI boundary port** into `RDC` within **`20 ms`** (`20 <= 20 ms`, `0 ms` margin).
  - `REQ-IMA-003` & `REQ-IMA-004`: `RDC` sends `AirDataFrame` to `GPM` over **dual-redundant `ACS_A` + `ACS_B`** (`DAL-A`) within **`100 ms`** (`20 + 25 + 25 = 70 ms <= 100 ms`, `+30 ms` margin).
  - `REQ-IMA-005`: When `GPM` detects `AirDataFault`, it transmits `FlightAlert` to `CAS` over dual switches (`DAL-A`) within **`150 ms`** (`100 ms <= 150 ms`, `+50 ms` margin).
  - `REQ-IMA-006` *(THE CLEVER ONE!)*: `GPM` sends `MaintenanceLog` to `MaintenanceTerminal` over a **SINGLE switch (`ACS_A`)** with criticality **`DAL-D`** (`Demonstration`).
- **What It Proves:**
  - Zero duplicate `part def`s when merging 7 requirements referencing shared LRUs (`RDC`, `GPM`, `ACS_A`, `ACS_B`).
  - **Smart DAL-Gated Redundancy (`MH-09`):** `DAL-D` single-switch maintenance traffic **PASSES with zero false alarms**, while `DAL-A` flows strictly enforce dual disjoint switches!

## Project 3: Common Core Avionics (8 LRUs) — *The Flagship Enterprise Benchmark*
- **Files:** `tests/inputs/pilot3_ccs_reqs.csv` + `pilot3_ccs_signed.json` + `outputs/pilot3_ccs/Pilot3_ModularAvionics_CCS_bundled.sysml`
- **Pack:** `structured_slot_profile` | **Projection:** `@metadata_tags` (also passes `vanilla` & `semantic_dsl`) | **Validation:** `14/14 PASS` | **Elements:** `225` semantic (`338` bundled) `< 500` Cameo Community cap | **Traceability:** `100%` Forward / `100%` Backward.
- **All 9 Tiered Requirements (`Level1 → Level2 → Level3`) & Their Live TPM Budgets:**

| Req ID | Tier | Parent | Category | DAL | What It Requires | Live TPM Math Check |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- |
| **`L1-CCS-001`** | L1 System | *(Root)* | Functional/Perf | DAL-A | Black-box `CommonCoreSystem` distributes flight-critical telemetry `<= 150 ms` | Parent envelope (`150 ms`) |
| **`L1-CCS-002`** | L1 System | *(Root)* | Suitability | DAL-A | `CommonCoreSystem` dispatch availability `>= 99.5%` | `99.85% × 99.85% = 99.70% >= 99.5%` (**+0.20% PASS**) |
| **`L2-CCS-003`** | L2 Prime | `L1-CCS-001` | Design | DAL-A | `CCR_Cabinet` houses `GPM_Flight`, mass `<= 28 kg`, power `<= 180 W` | Mass `22 <= 28 kg` (**+6 kg**); Power `130 <= 180 W` (**+50 W**) |
| **`L2-CCS-004`** | L2 Prime | `L1-CCS-001` | Functional/Perf | DAL-A | External `AirDataSensor` → `RDC_AirData` boundary acquire `<= 20 ms` | `15 <= 20 ms` (**+5 ms PASS**) |
| **`L2-CCS-005`** | L2 Prime | `L1-CCS-001` | Functional/Perf | DAL-A | `RDC_AirData` → `GPM_Flight` dual-channel (`ACS_A`/`ACS_B`) `<= 145 ms` | `55 <= 145 ms` (**+90 ms PASS**) |
| **`L3-CCS-006`** | L3 Subsys | `L2-CCS-005` | Functional/Perf | DAL-A | `GPM_Flight` → `FCM_Primary` via `ACS_A` & `ARS_Fwd` `<= 70 ms` | `67 <= 70 ms` (**+3 ms TIGHT!**) |
| **`L3-CCS-007`** | L3 Subsys | `L2-CCS-005` | Functional/Perf | DAL-A | `GPM_Flight` → `GDU_Primary` crew alert via `ACS_A` & `ACS_B` `<= 75 ms` | `70 <= 75 ms` (**+5 ms TIGHT!**) |
| **`L3-CCS-008`** | L3 Subsys | `L2-CCS-003` | Environmental | DAL-B | `RDC_AirData` operates in `ColdSoakMode` at `<= -55 degC` for `>= 2 h` | `-60 <= -55 degC` (**+5 degC PASS**, affine `K` verified!) |
| **`L3-CCS-009`** | L3 Subsys | `L1-CCS-002` | Functional/Perf | DAL-D | `GPM_Flight` → `NMS_Server` health log via single `ACS_A` `<= 500 ms` | `80 <= 500 ms` (**+420 ms PASS**, DAL-D exempt!) |

## Project 4: Incoming Draft Specs (Quarantine Demo)
- **File:** `tests/inputs/demo_mixed_reqs.csv` (7 rows: **5 PASS, 2 QUARANTINED**)
- **`REQ-BAD-001` (Blocked):** *"The avionics system shall respond **quickly** and **safely** under abnormal conditions."* → Blocked for subjective vague terms (`quickly`, `safely`) and missing measurable units!
- **`REQ-BAD-002` (Blocked):** *"The flight system **should minimize** latency **efficiently** and **adequately**."* (Missing `DAL`, invalid V&V method `Review`, missing `Owner`, missing `shall`, unbounded `minimize`, vague `efficiently` & `adequately`!) → Blocked with exact remediation guidance!

---

# Chapter 9: Full Software Architecture & Complete Codebase Map

Here is how your entire workspace (`C:\Users\Admin\Desktop\Documents\Projects\sysmlv2`) is structured and what every single piece does.

```mermaid
flowchart TB
    subgraph UI["User Interfaces"]
        REACT["frontend/ (React 19 + Vite + TypeScript)\n3-Pane ModelHarness Studio SPA\nServed at http://127.0.0.1:8090"]
        STREAMLIT["ui/app.py + ui/view_helpers.py\nLegacy 4-Tab Streamlit Workbench\nServed at http://127.0.0.1:8501 or 8502"]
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
        RPT["validation/reports.py (Excel/HTML) + svg_views.py (3 SVGs)"]
    end

    REACT --> API
    API --> OPS
    OPS & STREAMLIT & CLI & MCP --> PIPE & CORE & VAL
```

## 9.1 Guided Tour of the ModelHarness Studio 3-Pane IDE (`http://127.0.0.1:8090`)
When you open **ModelHarness Studio**, the interface works like a real professional engineering IDE (similar to CATIA Magic or VS Code) organized into **4 regions**:

1. **Top Navy Command Bar:**
   - Shows the active **Project Name**, live **Validation Badge** (`PASS 14/14` in green or `FAIL (N)` in red), **Governance Pack selector** (`ears_incose_default` / `structured_slot_profile`), **Notation Projection toggle** (`vanilla` / `@metadata_tags` / `#semantic_dsl`), and **Audit Profile** (`strict` / `general`).
2. **Left Pane — Model Explorer Dock (`ExplorerDock.tsx`):**
   - **Quick-Load Built-In Projects:** One-click switching between *Common Core Avionics (8 LRUs)*, *ARINC 664 IMA Platform*, *Flight Alert (FMC → CAS)*, and *Incoming Draft Specs (Quarantine Demo)*.
   - **Collapsible Containment Tree:** Browse `Requirements`, `Physical Parts`, `Flows`, `Budgets (TPMs)`, and `V&V Cases` directly from the live parsed AST—with an instant search box (`Filter elements...`)! Clicking any item selects it in the Right Inspector.
3. **Center Pane — 5-Tab Engineering Workspace:**
   - **Tab 1 — `Overview & TPMs` (`OverviewTab.tsx`):** ISO/IEC/IEEE 15288 4-gate maturity bar (`SRR → SFR/PDR → CDR → TRR/SVR`), 4 executive KPI tiles (Traceability Closure, Cameo 500-Element Budget, V&V Closure, Rule Score), clickable **TPM Margin Bars** (color-coded green `PASS` vs amber `TIGHT` vs red `FAIL`), and 1-click deliverable download buttons (`.sysml`, 4-sheet `.xlsx`, `.html`, `.json`).
   - **Tab 2 — `Specs & Quality` (`SpecsTab.tsx`):** Drag-and-drop `.csv` / `.xlsx` / `.reqif` / `.reqifz` uploader with automatic DOORS/Polarion column mapping, **Quarantine Alert Banner** with guided inline dropdown repairs (`DAL`, `IADT`, text fix) + **`Apply Fixes & Re-Screen`**, **3-Store RAG Preview** drawer, and **`Extract Architecture`** (live Ollama / Enterprise LLM extraction).
   - **Tab 3 — `Allocate & SysML` (`AllocateTab.tsx`):** Gate 1 human review tables (Blocks/Functions, Ports/Flows/Switches, Parametric Budgets), mandatory rationale field on overrides, **`Seal Baseline (SHA-256) & Compile`** button, dark syntax-highlighted **SysML v2 Code Viewer** with copy/download, and **`5x Determinism Proof`** verifying identical SHA-256 hashes live!
   - **Tab 4 — `Diagrams & Matrices` (`DiagramsTab.tsx`):** Interactive **IBD Diagram** (clicking any hardware block inside the SVG inspects it live on the right!), **Requirement Traceability Diagram**, **SE Vee Closure Diagram**, plus live AST-backed **RTM** and **ICD** searchable tables.
   - **Tab 5 — `Day-2 Audit & ECR Lab` (`AuditLabTab.tsx`):** Three live engineering labs:
     - *Read-Only Audit:* Upload any Cameo `.sysml` export OR pick any of the 14 built-in fault-injection samples.
     - *What-If ECR & SPOF Simulator:* Edit a requirement spec limit (e.g., `145 ms → 40 ms`) to preview red/green word diff, proposed budget margin, `MH-12` Suspect Link, and BFS Blast Radius—OR simulate a `DAL-A` switch outage (`ACS_B`) to prove `MH-09` SPOF detection!
     - *10-Bucket AST Semantic Diff & Cameo Folder Watch:* Plain-English comparison between two `.sysml` revisions and live scanning of local Cameo export folders.
4. **Right Pane — Live Element Inspector (`ElementInspector.tsx`):**
   - Updates instantaneously whenever you click an element in the Left Tree, a TPM Bar, or a block inside the IBD SVG! Shows the element's stereotype, typed attributes (`latency`, `mass`, `power`, `temperature`), color-coded ports (blue `out` vs green `~in` conjugated), linked requirements/flows/tests, and the exact SysML v2 snippet!

## Directory-by-Directory Map
| Folder / File | Purpose & Key Contents |
| :--- | :--- |
| **`core/`** | The 100% deterministic heart of ModelHarness:<br>• `schemas.py` — Immutable Pydantic v2 data contracts (`RequirementRow`, `IntentBundle`, `SignedBaseline`, `SemanticModelGraph`).<br>• `pack_loader.py` — Loads & SHA-256 hashes YAML Governance Packs (`packs/`), blocks path traversal (`SA-2`).<br>• `assembler.py` — Multi-requirement canonicalizer, alias merger, Black-Box SoI (`SE-1`), unilateral port auto-wiring (`SE-2`).<br>• `baseline_merger.py` — Lossless Day-2 `--baseline` merger preserving unmanaged Cameo packages across CRLF/LF.<br>• `emitter.py` — Canonical LF UTF-8 emitter for `vanilla`, `metadata_tags`, `semantic_dsl`, `--bundle`, `--partition-by owner`, and `.zip` libraries.<br>• `parser_adapter.py` — Open-MBEE `sysml-sdk 0.3.1` loader (16 MB Windows thread stack wrapper + Stage 2 Deep Reference Walker + affine unit converter + `LoadedModel.close()` C-heap cleanup). |
| **`pipeline/`** | Left-Vee ingestion, bounded Layer 1 AI, Gate 1 & Layer 2 ADT:<br>• `quality_gate.py` — Layer 0 EARS, vagueness, slot screening, `SE-6` rigor, smart DOORS/Excel column alias mapper.<br>• `reqif_loader.py` — Pure-stdlib OMG ReqIF 1.2 XML & `.reqifz` ZIP loader with Billion Laughs XXE guard.<br>• `retriever.py` — 3-Store RAG (`rank-bm25` default; hybrid ChromaDB MMR + RRF when `EMBEDDING_MODEL` set).<br>• `extraction_cache.py` — Composite-key SQLite WAL extraction cache (`.cache/extractions.sqlite3`).<br>• `llm_adapter.py` — Dual-provider client (local Ollama + Enterprise OpenAI-compatible API) with `RAW_SYSML_LEAK_RE` AI firewall.<br>• `extractor.py` — Layer 1 dynamic pack-schema extractor + deterministic post-decode `verify_slot_grounding()`.<br>• `human_gate.py` — Gate 1 bidirectional SE tables (`bundle_to_se_tables` / `apply_se_tables_edit`), mandatory override rationale, SHA-256 sealing.<br>• `adt/` — Compiles YAML rules into Rust `zen-engine` JDM (`hit_policy: first` and `collect`). |
| **`validation/`** | Right-Vee formal verification & reporting:<br>• `rules.py` — All 14 deterministic rules (`MH-01`..`MH-14`) across `general` and `strict` profiles.<br>• `semantic_diff.py` — 10-bucket plain-English AST diff.<br>• `blast_radius.py` — Transitive BFS downstream change impact & V&V re-test scoping.<br>• `reports.py` — AST-driven 4-sheet Excel (`openpyxl`), standalone HTML, Markdown, and JSON reports.<br>• `svg_views.py` — Pure-Python valid XML SVG renderers (V-Model, Requirement Trace, IBD with interactive click hooks). |
| **`service/`** | Stateless backend service:<br>• `api.py` — Hardened stdlib `ThreadingHTTPServer` (`10 MB` payload cap, CORS, REST `/api/v1/*`, static SPA serving for `frontend/dist/`).<br>• `studio_ops.py` — Full Studio model snapshot builder, What-If ECR & Switch SPOF simulator, binary report streamer, watch folder scanner. |
| **`frontend/`** | **ModelHarness Studio** (React 19 + Vite 6 + TypeScript + `lucide-react`):<br>• `src/App.tsx`, `src/api.ts`, `src/types.ts`, `src/styles.css` — 3-pane IDE shell.<br>• `src/components/` — `ExplorerDock`, `ElementInspector`, `OverviewTab`, `SpecsTab`, `AllocateTab`, `DiagramsTab`, `AuditLabTab`, `SysmlCodeViewer`.<br>• `dist/` — Built production static bundle served directly by `mh serve` (zero Node needed at runtime once built!). |
| **`ui/`** | Legacy 4-tab Streamlit Workbench (`ui/app.py` < 750 lines + `ui/view_helpers.py`), preserved 100% intact for `mh demo` and `AppTest` regression suites. |
| **`integrations/`** | `cameo_mcp_push.py` — Open-source Cameo MCP JSON-RPC 2.0 Streamable HTTP push bridge (`mh push-cameo`). |
| **`packs/` & `libraries/`** | Declarative YAML Governance Packs (`ears_incose_default/`, `structured_slot_profile/`) and reusable SysML v2 base libraries (`AvionicsLibrary.sysml`, `TraceabilityLibrary.sysml`, `ConceptProfileLibrary.sysml`). |
| **`cli.py`** | Unified `mh` command-line tool (`screen`, `check`, `diff`, `compile`, `serve`, `demo`, `watch`, `push-cameo`). |
| **`tests/` & `preflight_tests/`** | **9 automated test suites (`83` verified tests!)** covering preflight toolchain, all 14 fault-injected broken models, 10/10 determinism, QA hardening regressions, live Ollama E2E, REST DoS security, 3rd-domain Spacecraft portability, Streamlit `AppTest`, Studio API + What-If ECR, and Cameo MCP Push! |

## All CLI Commands at a Glance
```powershell
# 1. Start ModelHarness Studio (Modern React 3-Pane Web App + REST API)
.\.venv\Scripts\python.exe cli.py serve --host 127.0.0.1 --port 8090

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

# 7. Push a validated test case directly into an open DESE Cameo project via open-source MCP
.\.venv\Scripts\python.exe cli.py push-cameo outputs\pilot3_ccs\Pilot3_ModularAvionics_CCS_bundled.sysml --pack structured_slot_profile --target-package DESE_TestCases --execute

# 8. Launch legacy Streamlit UI
.\.venv\Scripts\python.exe cli.py demo --port 8502

# 9. Run the entire automated qualification test suite
.\.venv\Scripts\pytest.exe -v -rs
```

---

# Chapter 10: CATIA Magic / Cameo Integration & DESE MCP Setup

How ModelHarness connects to CATIA Magic / Cameo depends on which edition of Cameo you are using:

## Path A: CATIA Magic Community Edition (`MSOSA 2026x Refresh2 CE`)
- **Constraint:** Community Edition has a **500-element limit** and disables custom Java OpenAPI plugins and headless batch CLIs.
- **How to use ModelHarness with CE cleanly:**
  1. Launch MSOSA → choose **Community Edition** in the license dialog → install the **SysML v2 Plugin** via `Help > Resource/Plugin Manager`.
  2. Create a new project: **File > New Project > SysML v2 Project**.
  3. Import **one** bundled file per fresh project: **File > Import From > SysML v2 Textual File...** → select `outputs/pilot3_ccs/Pilot3_ModularAvionics_CCS_bundled.sysml` (338 elements, safely under 500!).
  4. When editing inside Cameo, export `.sysml` into a folder monitored by `mh watch <folder>` (or Tab 5 → **Cameo Folder Watch**) for instant read-only audits!

## Path B: Open-Source Cameo MCP Plugin Push (For Your DESE Cameo Project!)
When running standard/academic/commercial Cameo (2024x or 2026x) with an open-source MCP plugin installed:
- **[`millserd/Cameo-mcp-full`](https://github.com/millserd/Cameo-mcp-full):** Pure Java Cameo plugin running an embedded Streamable HTTP MCP server at **`http://127.0.0.1:18740/mcp`** (supports both SysML v2 textual import AND SysML v1 creation!). Check status inside Cameo via **`MCP > MCP Server Status...`**.
- **[`ajhcs/cameo-mcp-bridge`](https://github.com/ajhcs/cameo-mcp-bridge):** Python + Java Cameo bridge on port `18740` for SysML v1 projects.

**3-Step Push Workflow (`integrations/cameo_mcp_push.py`):**
1. **Discover live tools:** `mh push-cameo --discover --mcp-url http://127.0.0.1:18740/mcp`
2. **Dry-run safely (validates first via `sysml-sdk`, touches nothing):**
   `mh push-cameo outputs/pilot3_ccs/Pilot3_ModularAvionics_CCS_bundled.sysml --pack structured_slot_profile --target-package DESE_TestCases --mode auto`
3. **Execute live push into DESE Cameo project:** Add `--execute` (or `--mode sysml1` if your DESE Cameo project is SysML v1!).

## Path C: Commercial Enterprise Teamwork Cloud / CI Gate
In enterprise settings with Dassault Teamwork Cloud / 3DEXPERIENCE:
- Run `mh serve` on an internal server as a **read-only CI/CD quality gate** over the OMG Standard SysML v2 REST API—or pair a thin 300-line Java Cameo `ValidationSuite` plugin that `POST`s package text to `/api/v1/audit` and maps returned findings directly onto native red Cameo diagram badges!

---

# Chapter 11: The Master Live Demo Playbook

## Version A: The 5-Minute Executive Demo (High Impact, Zero Waiting)
*Open `http://127.0.0.1:8090` beforehand with **Common Core Avionics (8 LRUs)** loaded.*

1. **0:00–0:45 — Hook & Overview (`Overview & TPMs`):**
   - State the core rule: *"AI only reads English into structured tables; AI never writes SysML. Everything after human sign-off is 100% deterministic."*
   - Point to the 4 green ISO 15288 gates, `100% / 100%` forward & reverse traceability, `225 / 500` Cameo budget, and the amber **`TIGHT`** TPM latency bars (`67 <= 70 ms`, `+3 ms` margin!).
   - Click `gpmFlight` in the left tree → point to the Right Element Inspector showing attributes, blue `out` vs green `~in` conjugated ports, and SysML v2 source!
2. **0:45–1:30 — Interactive IBD & Excel Reports (`Diagrams & Matrices`):**
   - Open `IBD Diagram` → point to external `airDataSensor` entering the `CommonCoreSystem` boundary port cleanly.
   - **Click directly on `rdcAirData` inside the SVG** → watch the Right Inspector jump to `rdcAirData` (`-60 degC` cold-soak rating!).
   - Flash `SE Vee Closure` and point to `Export 4-Sheet Excel`.
3. **1:30–2:30 — Quarantine Firewall (`Specs & Quality`):**
   - Click **`Incoming Draft Specs (Quarantine Demo)`** in the left sidebar.
   - Show `REQ-BAD-001` (*"quickly and safely"*) and `REQ-BAD-002` blocked in red **before AI ever touches them**, with guided dropdown fixes.
   - Click **`Preview 3-Store RAG`** to show instant offline glossary/model/example grounding citations.
4. **2:30–3:15 — Governance & 5/5 Determinism (`Allocate & SysML`):**
   - Click **`Common Core Avionics (8 LRUs)`** → open **`Allocate & SysML`**.
   - Show `SHA-256 Locked`, editable tables, dark syntax-highlighted SysML v2, and click **`5x Determinism Proof`** → highlight **5/5 identical SHA-256 hashes**!
5. **3:15–5:00 — The Showstopper (`Day-2 Audit & ECR Lab`):**
   - Run **Read-Only Audit** on `Fault Sample: broken_mh03_backwards_conjugation.sysml` → top bar turns red (`FAIL (2)`), catching plug-to-plug `MH-03` conjugation error with zero regex!
   - Reload Pilot 3 → switch to **`What-If ECR & SPOF Simulator`** → select **`L2-CCS-005`**, change **`145 ms` → `40 ms`**, click **`Simulate ECR Impact`** → point to: (1) Red/green Word Diff, (2) Red **`BUDGET EXCEEDED (-15 ms)`**, (3) **`43` Impacted Elements & `3` V&V Test Cases**, and (4) **`MH-12` Suspect Link**!
   - *(Optional final punch, 15s)*: Click **`Simulate Switch Outage`** on `ACS_B` → watch **`MH-09`** catch DAL-A SPOF while exempting DAL-D!

## Version B: Extended 15-Minute Deep-Dive Demo (For Professors, Architects & Review Boards)
Run Version A above, and add these 4 live deep-dive moments:
1. **Live Notation Projection Switch (1 min):** In the top navy command bar, switch **`Notation: @metadata_tags` → `#semantic_dsl`** → jump to `Allocate & SysML` and show `#resourceArtifact part ...` generated from the exact same model and still passing `14/14` rules!
2. **Live Quarantine Repair (2 min):** On `Incoming Draft Specs`, fix `REQ-BAD-001` inline (replace *"quickly and safely"* with *"within 100 ms"*), fix `REQ-BAD-002` using the `DAL` and `IADT` dropdowns, click **`Apply Fixes & Re-Screen`** → watch Quarantine drop from `2` to **`0`**!
3. **Live Local Ollama Extraction (2 min):** Switch to `Flight Alert (FMC -> CAS)`, go to `Specs & Quality`, click **`Extract Architecture`** to show live local `qwen2.5-coder:14b` extracting structured claims (with SQLite WAL caching on second run!) and opening Gate 1 review!
4. **10-Bucket Semantic Diff & CLI Proof (2 min):** In `Day-2 Audit & ECR Lab → 10-Bucket AST Semantic Diff`, compare `Pilot 1` vs `broken_mh03_backwards_conjugation.sysml` to show the plain-English impact summary, and mention `mh watch` + `mh push-cameo` for Cameo/DESE integration!

---

# Chapter 12: 20 Tough Questions & Complete A–Z Glossary

## 12.1 The 20 Toughest Questions Engineers, Managers & Professors Will Ask

1. **Q: Why not just prompt GPT-4 / Claude / Llama to write `.sysml` directly?**
   *A:* LLMs hallucinate syntax, drop `~` conjugations, invent non-existent ports, and are non-deterministic—making them uncertifiable under DO-178C/ARP4754A. Caging AI to structured JSON inside Layer 1 while keeping Layers 2–5 100% deterministic guarantees repeatability and formal validity.
2. **Q: How do you stop the LLM from outputting SysML anyway or hallucinating component names?**
   *A:* Three defenses: (1) JSON Schema structured decoding at `temperature=0`, (2) a hard regex firewall (`RAW_SYSML_LEAK_RE`) raising `SysMLBoundaryViolationError`, and (3) a deterministic post-decode `verify_slot_grounding()` verifier that flags any ungrounded token as `UNGROUNDED_SLOT` for human review.
3. **Q: What proves Layers 2–5 are truly deterministic?**
   *A:* Automated tests (`test_10_of_10_bit_for_bit_determinism_sha256`) and the live **`5x Determinism Proof`** button in the UI compile the exact same signed baseline repeatedly and assert 100% identical 64-character SHA-256 hashes on UTF-8 LF bytes.
4. **Q: What happens if a requirement is vague or incomplete?**
   *A:* Layer 0 blocks it in the **Quarantine Queue** before AI ever sees it, lists exact remediation hints, and provides dropdown fixes in the UI.
5. **Q: What happens if a requirement describes an engineering pattern not in your rule tables?**
   *A:* `zen-engine` returns an empty result `{}` and Layer 2 routes it to `UNMAPPED_PATTERN` Quarantine—it **never guesses**.
6. **Q: Are you parsing SysML v2 with regex?**
   *A:* Zero regex parsing. Everything parses via the official open-source **Open-MBEE `sysml-sdk 0.3.1`** (native Rust library + OMG Standard Library) plus a Stage 2 Deep Reference Walker.
7. **Q: Why do you need a "Stage 2 Deep Reference Walker" if you use a real parser?**
   *A:* During preflight testing, we discovered `sysml-sdk 0.3.1` catches syntax errors immediately on load, but silently tolerates unresolved type references until you actively dereference AST pointers (`UnresolvedReference`). Stage 2 walks every relationship so nothing slips past `MH-02`.
8. **Q: Will ModelHarness overwrite our Cameo diagrams or manual work?**
   *A:* No. Audit Mode is 100% read-only. And `--baseline` Day-2 merging extracts and preserves unmanaged Cameo packages verbatim across Windows CRLF and Linux LF files.
9. **Q: What if our team already wrote a `.sysml` model by hand in Cameo without `@Provenance` tags?**
   *A:* Run Audit Mode with `--profile general`! It skips `MH-12` provenance checks cleanly while still auditing syntax, deep references, port conjugation, boundaries, DAL-A redundancy, and unit-aware math.
10. **Q: Does `MH-09` throw false alarms on non-critical maintenance links?**
    *A:* No—redundancy is **DAL-gated**. `DAL-A` and `DAL-B` require dual switch-disjoint paths (and we even catch series-switch SPOFs like `fmc → acsA → acsB → cas`!). `DAL-C`/`DAL-D`/`DAL-E`/`QM` single-switch flows pass cleanly (proven by Pilot 2 `REQ-IMA-006` and Pilot 3 `L3-CCS-009`).
11. **Q: How does unit conversion work for temperatures like `-55 degC`?**
    *A:* Unlike mass or latency, Celsius-to-Kelvin is **affine** (`K = °C + 273.15`, not just multiplying!). `core/parser_adapter.py`'s `UnitSpec` handles both linear scaling (`ms/s`, `kg/lb`, `W/kW`, `MBps/Mbps`) and affine offsets (`degC ↔ K`), plus bilateral tolerances (`100 +/- 5 ms`) and availability products (`pct * pct`).
12. **Q: What prevents engineers from adding unrequested "gold-plated" hardware or actions?**
    *A:* Rule `MH-05` computes **both Forward Coverage** (every requirement satisfied) and **Backward / Reverse Traceability (`SE-4`)** flagging untraced actions or blocks!
13. **Q: Can we use this for a totally different industry like satellites, EVs, or robotics?**
    *A:* Yes—just author a YAML **Governance Pack** under `packs/<domain>/`. We already prove zero-code portability with an automated **Spacecraft Thermal & Electrical Power** pack test.
14. **Q: What if our company forbids local Ollama or requires our private enterprise LLM?**
    *A:* Flip `.env` from `LLM_PROVIDER=ollama` to `LLM_PROVIDER=openai_compat` with your internal HTTPS base URL and API key. Zero code changes.
15. **Q: Can this work 100% air-gapped with zero internet?**
    *A:* Yes. Local Ollama + zero-dependency `rank-bm25` RAG + local Python/Rust runtime + loopback-only `127.0.0.1` server require zero external network calls.
16. **Q: What if our DOORS/Polarion Excel export doesn't have exact column names like `req_id`?**
    *A:* Our smart column alias mapper automatically recognizes standard DOORS/Polarion headers (`Object Identifier`, `Derived From`, `Requirement Text`, `Safety Level`, `Verification Method`, `Subsystem`) AND we natively parse **OMG ReqIF 1.2 (`.reqif` / `.reqifz`)**!
17. **Q: Why does ModelHarness track the 500-element budget?**
    *A:* CATIA Magic / MSOSA 2026x Community Edition caps projects at 500 elements. Rule `MH-11` tracks exact semantic and bundled element counts (and our Logical/Physical hygiene avoids fake duplicate mirror boxes) so models stay importable!
18. **Q: How does ModelHarness push into an open Cameo project (like DESE)?**
    *A:* Via `mh push-cameo` (`integrations/cameo_mcp_push.py`), which speaks standard MCP JSON-RPC 2.0 Streamable HTTP to open-source Cameo MCP plugins (`millserd/Cameo-mcp-full` or `ajhcs/cameo-mcp-bridge` on port `18740`), auto-discovering SysML v2 or SysML v1 tools and running Layer 4 validation before writing a single element.
19. **Q: Why build a React Web App (`ModelHarness Studio`) instead of a Python PyQt desktop app?**
    *A:* Zero workstation IT installation friction for enterprise teams, rich interactive SVG diagrams + syntax-highlighted code + 3-pane explorer, shared CCB governance, AND it runs locally on `127.0.0.1` with one command (`mh serve`)—and can be wrapped in Tauri/`pywebview` if an `.exe` is ever needed.
20. **Q: What happens if someone tampers with a `SignedBaseline` JSON file after Gate 1 approval?**
    *A:* `SignedBaseline.assert_valid_signature()` recomputes the canonical SHA-256 hash and immediately rejects it with `BaselineSignatureError` before Layer 2 ever executes.

---

## 12.2 Complete A–Z Glossary

- **ADT (Architecture Decision Table):** Human-readable YAML lookup tables (`packs/*/rules/*.yaml`) mapping extracted claims to SysML v2 constructs deterministically via `zen-engine`.
- **ARINC 664 Part 7 (AFDX):** Deterministic, switched dual-redundant aerospace Ethernet standard used in modern aircraft avionics (Boeing 787, Airbus A350).
- **ARP4754A:** SAE aerospace standard governing civil aircraft & systems development, safety assessment, and requirement traceability.
- **AST (Abstract Syntax Tree):** The structured in-memory graph created when a real parser (`sysml-sdk`) reads a `.sysml` file—enabling exact, regex-free inspection.
- **BFS (Breadth-First Search):** Graph traversal algorithm used by `validation/blast_radius.py` to find every downstream requirement, LRU, flow, and test impacted by a change.
- **CCB (Configuration Control Board):** Formal engineering board responsible for reviewing, approving, and locking baseline changes (represented by Gate 1 SHA-256 sealing).
- **CDR (Critical Design Review):** Milestone at the bottom of the V-Model approving the detailed SysML v2 baseline before build/test.
- **DAL (Design Assurance Level):** Aerospace criticality classification (`DAL-A` Catastrophic → `DAL-E` No Safety Effect / `QM` Quality Managed).
- **DO-178C / DO-254:** Aviation certification standards for airborne software and airborne electronic hardware.
- **EARS:** *Easy Approach to Requirements Syntax* — standardized sentence templates (`While...`, `When...`, `If...`, `shall...`).
- **ECR (Engineering Change Request):** Formal proposal to modify an already-approved requirement or design—simulated safely in Studio's What-If ECR Lab.
- **IADT:** The 4 standard verification methods: **I**nspection, **A**nalysis, **D**emonstration, **T**est.
- **IBD (Internal Block Diagram):** Diagram showing physical blocks inside a System-of-Interest, their ports (`out` vs `~in`), boundary ports, and interconnecting data flows.
- **ICD (Interface Control Document):** Tabular specification of every signal/flow, source port, conjugated target port, payload type, assurance level, and latency margin.
- **IMA (Integrated Modular Avionics):** Shared aerospace computing cabinets (`CCR`), processing modules (`GPM`), concentrators (`RDC`), and redundant switches (`ACS`/`ARS`).
- **JDM (JSON Decision Model):** Executable decision table format run by GoRules Rust `zen-engine`.
- **KerML:** Kernel Modeling Language — the formal mathematical foundation underneath OMG SysML v2.
- **LRU (Line Replaceable Unit):** Modular physical avionics hardware unit replaceable on the flight line.
- **MBSE:** *Model-Based Systems Engineering* — using a single formal, linked digital system model as the source of truth instead of disconnected documents.
- **MCP (Model Context Protocol):** Open JSON-RPC 2.0 standard allowing external tools/clients to discover and invoke actions on an application (used by `mh push-cameo` to talk to open-source Cameo plugins).
- **N² Matrix:** Square matrix showing all component-to-component signal interactions (senders on rows, receivers on columns).
- **OMG:** *Object Management Group* — international standards consortium behind SysML v1, SysML v2, KerML, and ReqIF.
- **Port Conjugation (`~Port`):** SysML v2 mechanism flipping a port definition's item directions (`out` → `in`) on the receiving end so signals flow cleanly plug-to-socket.
- **RAG (Retrieval-Augmented Generation):** Providing curated reference snippets (ModelHarness's 3-Store RAG) to an LLM before extraction so it uses exact domain terminology.
- **ReqIF (`.reqif` / `.reqifz`):** OMG Requirements Interchange Format — XML standard used by DOORS, Polarion, and Jama to export/import requirements hierarchies.
- **RTM (Requirements Traceability Matrix):** Master verification table proving every requirement traces forward to design (`satisfy`) and testing (`verify`).
- **SFR / PDR / SRR / SVR / TRR:** ISO/IEC/IEEE 15288 engineering review gates — System Requirements Review (`SRR`), System Functional Review (`SFR`), Preliminary Design Review (`PDR`), Test Readiness Review (`TRR`), System Verification Review (`SVR`).
- **SHA-256:** 256-bit cryptographic fingerprint used to seal approved baselines (`bundle_sha256`), prove 10/10 determinism (`emitted_sha256`), and detect Suspect Links (`source_text_hash`).
- **SoI (System of Interest):** The top-level boundary block separating internal subsystems from external actors (`ExternalActor`).
- **SPOF (Single Point of Failure):** A single component whose failure brings down a safety-critical function (caught by `MH-09`).
- **Suspect Link:** Alert triggered by `MH-12` when a requirement's current text hash differs from the hash recorded in the `.sysml` model's `@Provenance`.
- **TPM (Technical Performance Measure):** Tracked quantitative engineering metric with units and margins (latency, mass, power, temperature, availability).
- **WAL (Write-Ahead Logging):** SQLite concurrency mode used by `pipeline/extraction_cache.py` for fast, safe local caching.
