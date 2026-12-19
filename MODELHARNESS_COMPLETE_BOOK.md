# The Complete Step-by-Step Course to ModelHarness v2.1
## Starting From Absolute Zero: Model-Based Systems Engineering, Systems Modeling Language Version 2, Aerospace Avionics, Upgraded Studio Tour, Technical Deep Dives & CATIA Magic Integration

> **Welcome — Built for Someone Starting From Zero**
>
> Never heard of **Model-Based Systems Engineering (MBSE)**, **Systems Modeling Language version 2 (SysML v2)**, **aerospace avionics**, or **CATIA Magic / Cameo**? **You are in the exact right place.**
>
> This handbook is structured like a **progressive 4-part, 12-lesson course**—not a reference manual that dumps confusing abbreviations on Page 1 and hides definitions at the end:
> - **Full forms inline everywhere:** Every technical term is written out in plain English and decoded right where you first meet it—no glossary at the back of the book.
> - **True learning order:** First *why* this problem exists (Lesson 1) → *how* requirements and verification work (Lesson 2) → *what* aircraft computers do (Lesson 3) → *how* to read Systems Modeling Language version 2 like plain English (Lesson 4) → and *only then* the live screenshots of ModelHarness Studio (Lesson 5), followed by deep technical examples and CATIA Magic automation!

---

## Course Syllabus

- **Lesson 1:** The Big Picture — What ModelHarness Does & What We Are Trying to Achieve *(Part I: Foundations)*
- **Lesson 2:** Requirements, Testing & The Systems Engineering V-Model *(Part I: Foundations)*
- **Lesson 3:** Understanding the Example System — Aircraft Electronics (Avionics) 101 *(Part I: Foundations)*
- **Lesson 4:** Reading Systems Modeling Language Version 2 (SysML v2) Like Plain English *(Part I: Foundations)*
- **Lesson 5:** Visual Guided Tour of the Upgraded ModelHarness Studio Interface *(Part II: Hands-On Tour)*
- **Lesson 6:** Why Artificial Intelligence Must Be Caged & The 6-Layer Pipeline *(Part III: Inside the Engine)*
- **Lesson 7:** All 14 Automated Safety & Quality Checks (`MH-01` Through `MH-14`) *(Part III: Inside the Engine)*
- **Lesson 8:** Feature-by-Feature Engineering Deep Dive — Why, How & Worked Examples *(Part III: Inside the Engine)*
- **Lesson 9:** Complete Walkthrough of All 4 Built-In Practice Projects *(Part III: Inside the Engine)*
- **Lesson 10:** Codebase Map, 9-Stage Process, Private Prompts & CATIA Magic Automation *(Part IV: Production & Demos)*
- **Lesson 11:** The Master Live Demo Playbook *(Updated Click-by-Click for the Upgraded Interface)* *(Part IV: Production & Demos)*
- **Lesson 12:** Answers to the 20 Toughest Questions Engineers, Managers & Professors Ask *(Part IV: Production & Demos)*

---

# Chapter 1: Lesson 1 — The Big Picture: What ModelHarness Does & What We Are Trying to Achieve

> **What You'll Learn in Lesson 1**
>
> What **Systems Engineering** and **Model-Based Systems Engineering (MBSE)** actually mean using everyday analogies, why building safety-critical machines like passenger airplanes is completely different from building a phone app, and the exact real-world goal ModelHarness was built to achieve.

## 1.1 Starting From Zero: What Is Model-Based Systems Engineering?
Before using a single technical tool, let's understand the core problem in plain English.

Imagine building a simple smartphone app. One or two programmers can hold the entire app in their heads. If a button breaks, they upload a fix ten minutes later.

Now imagine building the electronics inside a commercial passenger jet:
- **Over 500 engineers** across 20 separate teams design airspeed sensors, flight-control computers, cockpit warning screens, power racks, cooling systems, network cables, and laboratory tests at the same time.
- **Over 10,000 written engineering rules** (called **Requirements**) define every exact behavior the airplane must perform: how fast a warning must appear (for example, within `75 milliseconds`), how heavy a metal computer rack can be (no more than `28 kilograms`), how cold a sensor box must survive at 40,000 feet (`-55 degrees Celsius`), and what must happen if a computer loses power mid-flight.
- **Aviation safety regulators** (such as the Federal Aviation Administration in the United States and the European Union Aviation Safety Agency in Europe) require **mathematical proof** before the airplane is allowed to carry passengers.

For decades, engineering teams managed all of this using **disconnected office files**:
- Written requirements sat in a 600-page Microsoft Word file or a requirements database (such as **IBM DOORS**).
- System architecture drawings sat in Microsoft PowerPoint or Visio (which are just flat rectangles and arrows—PowerPoint has no idea whether an arrow carries electricity or cockpit warnings!).
- Weight, timing, and electrical power calculations lived in separate Microsoft Excel spreadsheets.
- Testing checklists lived in yet another Word document.

> **Everyday Analogy — Printed Paper Maps vs. Google Maps**
>
> Planning a complex aircraft with disconnected Word, PowerPoint, and Excel files is like planning a cross-country road trip using a paper road atlas, handwritten driving notes, and fuel estimates on sticky notes. If a bridge closes on Tuesday, **none of the other papers automatically update**.
>
> **Model-Based Systems Engineering (MBSE)** replaces those disconnected papers with **one single, live, computer-readable digital blueprint**—just like Google Maps. Every requirement, software function, physical hardware box, connector plug, cable, timing/weight budget, and verification test is a **real linked object** inside one formal model. Diagrams and spreadsheets are generated automatically from that live model, so a computer can verify every cable, check every math formula, and immediately show what breaks if a single requirement changes.

## 1.2 Our Mission: What We Are Trying to Achieve (Before vs. After)
In real engineering organizations, moving from written spreadsheets to a verified digital engineering model hits a painful wall we call the **"Text-to-Formal-Model Chasm"**:
1. **Doing it by hand is painfully slow:** Engineers spend **2 to 3 weeks** reading hundreds of requirement rows in spreadsheets and manually re-typing every box, connector plug, cable, math constraint, and test link into desktop modeling software such as **CATIA Magic** (also known as **Cameo Systems Modeler**), and then manually maintaining Excel tables on the side.
2. **Asking standard Artificial Intelligence (like ChatGPT) to write the model directly is unsafe:** Large Language Models frequently invent broken modeling syntax, connect cables backwards, silently guess numbers when a requirement is vague, produce slightly different files every time you run them, and overwrite diagrams engineers spent months arranging in CATIA Magic.

**What ModelHarness Achieves in One Sentence:**
**ModelHarness** safely converts structured engineering requirements (spreadsheets or standard requirement files) into **mathematically verified, 100% repeatable digital architecture models written in Systems Modeling Language version 2 (SysML v2)**—and also works as a **100% read-only safety auditor** on models exported from **CATIA Magic / Cameo** without ever overwriting existing diagrams.

| Engineering Job | Before ModelHarness (Manual Work or Raw AI) | With ModelHarness v2.1 (Governed Step-by-Step Pipeline) |
| :--- | :--- | :--- |
| **Catching Vague or Incomplete Requirements** | Fuzzy wording slips into design; raw Artificial Intelligence silently invents fake numbers (turning *"quickly"* into `50 milliseconds` without asking!). | **Layer 0 Quality Quarantine Gate (Pure Python, No AI)** stops vague or incomplete rows *before* Artificial Intelligence ever sees them and explains exactly how to fix each one. |
| **Building Formal Digital Models (`SysML v2`)** | 2–3 weeks of manual typing and drawing—or unpredictable Artificial Intelligence guesswork that changes every run. | **Artificial Intelligence only reads English into a strict checklist**, a human engineer reviews and locks it with a **digital fingerprint (256-bit Secure Hash Algorithm)**, and pure rule code generates **10 out of 10 bit-for-bit identical models** in seconds. |
| **Catching Wiring, Safety & Unit Mistakes** | Hidden mistakes (plugging two outputs together, mixing up `seconds` and `milliseconds`, or leaving a single backup switch) are found months later during expensive hardware lab testing. | **Layer 4 Formal Auditor** uses the real open-source **Systems Modeling Language parser (`sysml-sdk`)** to mathematically check grammar, broken links, plug directions, backup network paths, and scientific unit math in under a second. |
| **Traceability & Wiring Spreadsheets** | Engineers maintain Excel checklists and wiring tables by hand, so they go out of date the moment a diagram changes. | **4-Sheet Excel Workbooks, Web Reports, and Interactive Diagrams** are generated directly from the verified digital model—never stale! |
| **Testing Requirement Changes Later ("Day 2")** | Teams spend hours in meetings guessing which boxes and laboratory tests are affected when a requirement changes. | **Built-In "What-If" Change Simulator** computes word-by-word diffs, new timing/weight margins, outdated links, and the exact list of tests to re-run in one click. |
| **Working Safely With CATIA Magic / Cameo** | Automation scripts overwrite engineers' hand-crafted diagrams or quietly exceed the 500-element cap of the free Community Edition. | **100% Read-Only Audit Mode**, **Lossless Baseline Merging** (preserving manual packages), live element budget tracking, and **Model Context Protocol** push scripts. |

> **Honest Engineering Boundary — What ModelHarness Intentionally Does NOT Do**
>
> ModelHarness accelerates formal modeling **after** human engineers have already decided the high-level architecture and written derived subsystem/interface requirements. It **never** invents aircraft hardware from vague business wishes, **never** lets an Artificial Intelligence model write raw modeling code, and **never** silently hides or auto-repairs a safety failure behind an engineer's back.

## 1.3 Two Ways Engineers Use ModelHarness (Built on One Engine)
1. **Build Mode (Creating New Models or Adding Updates):** Imports structured requirement files (Comma-Separated Values `.csv`, Microsoft Excel `.xlsx`, or standard Requirements Interchange Format `.reqif` / `.reqifz`), blocks vague entries, uses caged Artificial Intelligence strictly for reading English into structured tables, obtains human approval, and deterministically compiles validated `.sysml` models plus Excel and web reports.
2. **Audit Mode (Day-2 CATIA Magic / Cameo Read-Only Sidecar):** Inspects *any* `.sysml` file exported from CATIA Magic / Cameo completely **read-only** to check grammar, wiring, safety redundancy, scientific unit math, plain-English change summaries, and outdated requirement links—never modifying Cameo diagrams.

> **Lesson 1 Key Takeaway — Before Moving to Lesson 2**
>
> - **Model-Based Systems Engineering (MBSE)** replaces disconnected Word, PowerPoint, and Excel files with **one live, computer-verifiable digital blueprint**.
> - **ModelHarness** bridges the gap from written requirement tables to verified **Systems Modeling Language version 2 (SysML v2)** models without letting Artificial Intelligence write raw code or overwrite CATIA Magic diagrams.
> - **Up Next (Lesson 2):** How engineers write unambiguous requirements, what words are banned, how requirements cascade from system to subsystem, and how the **Systems Engineering V-Model** proves everything works.

---

# Chapter 2: Lesson 2 — Requirements, Testing & The Systems Engineering V-Model

> **What You'll Learn in Lesson 2**
>
> How real engineers write clear, testable **Requirements**, why certain everyday words are forbidden, how requirements cascade from top-level system goals down to individual parts, how the 4 official testing methods work, and how the famous **Systems Engineering V-Model** ties everything together.

## 2.1 How Engineers Write Requirements That Computers & Humans Agree On
A **Requirement** is a legally binding engineering rule describing something the system must do or survive. To prevent misunderstandings across hundreds of engineers, formal requirements follow four clear rules:

1. **The Mandatory Keyword — `shall`:**
   - In engineering specifications, the word **`shall`** means *legally mandatory and must be tested*. Softer words like *"should"*, *"may"*, or *"will"* are not binding requirements.
2. **Easy Approach to Requirements Syntax (EARS — Standard Sentence Templates):**
   Instead of free-form essays, engineers write requirements using 5 clean sentence patterns so nothing is ambiguous:
   - **Ubiquitous (Always active):** *"The `<System>` **shall** `<action>`."*
   - **State-Driven (Active in an operating mode):** *"**While** operating in `<Mode>`, the `<System>` **shall** `<action>`."*
   - **Event-Driven (Triggered by an event):** *"**When** `<trigger happens>`, the `<System>` **shall** `<action>` within `<numeric limit>`."*
   - **Unwanted Behavior (Handling faults):** *"**If** `<fault happens>`, then the `<System>` **shall** `<recovery action>`."*
   - **Complex (Combined compound rule):** *"**While** operating in `FlightMode`, **when** the Flight Management Computer detects a sensor failure, it **shall** transmit a `FailureAlert` to the Crew Alerting System within `200 milliseconds`."*
3. **Why Everyday Vague Words Are Banned:**
   - Words like *"quickly"*, *"safely"*, *"fast"*, *"efficiently"*, *"adequate"*, or *"robust"* (without an exact number and unit) are **illegal** in formal requirements because no test engineer can prove whether the system passed or failed. Does *"quickly"* mean `5 milliseconds` or `5 seconds`? ModelHarness automatically stops these words in **Quarantine**.
4. **Tiered Requirement Hierarchy (`Level 1 → Level 2 → Level 3`):**
   Big engineering goals are broken into smaller, testable pieces—like a family tree where every child points back to its parent (a **Derivation Link**):
   - **Level 1 (Whole System / Black-Box):** Applies to the entire system as one box (*"The Common Core System shall distribute critical flight data within `150 milliseconds`"*).
   - **Level 2 (Major Equipment / Prime Item):** Splits that `150 millisecond` budget across major units derived from Level 1 (*"Sensor acquisition `<= 20 milliseconds`"*, *"Network transport `<= 145 milliseconds`"*).
   - **Level 3 (Detailed Subsystem):** Breaks Level 2 down to individual subsystems (*"Flight guidance path `<= 70 milliseconds`"*, *"Cockpit alert display `<= 75 milliseconds`"*).

## 2.2 The 4 Official Ways to Prove a Requirement Works (`IADT`)
Every single requirement must declare *how* engineers will prove it passes before the product ships. Across international standards, there are exactly **4 Verification Methods** (remembered by the acronym **IADT**):
1. **Inspection:** Visually examining engineering blueprints, wiring diagrams, or physical parts (example: *"Confirm the computer cabinet physically houses the processor blade"*).
2. **Analysis:** Using mathematics, physics formulas, or computer simulations (example: *"Multiply two backup reliability rates: `99.85% × 99.85% = 99.70% >= 99.5%`"*).
3. **Demonstration:** Turning the system on and observing normal operation without specialized measurement instruments (example: *"Watch a maintenance log message appear on the ground technician's screen"*).
4. **Test:** Running formal, instrumented laboratory or flight tests with precision timers, electrical meters, or `-55°C` thermal chambers (usually required for life-critical safety requirements!).

## 2.3 The Systems Engineering "V-Model" (Your Course Roadmap)
Every major engineering program follows a classic lifecycle shaped like the letter **V** (defined in international standard **ISO/IEC/IEEE 15288** and aerospace safety standard **ARP4754A**):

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

**How to Read the V-Model in 15 Seconds:**
- **Going Down the Left Wing (Designing the System):**
  1. **System Requirements Review (`SRR`):** Confirm written requirements are clear, measurable, and complete.
  2. **System Functional Review (`SFR`):** Define *Logical Behavior*—what functions and operating modes the system needs, before picking physical metal boxes.
  3. **Preliminary Design Review (`PDR`):** Assign functions to *Physical Hardware*, define plugs (Ports) and wires (Flows), and check physical budgets (timing, weight, power).
- **At the Bottom Tip (Apex — Critical Design Review `CDR`):** Freeze and build the formal, verified **Systems Modeling Language version 2** blueprint.
- **Going Up the Right Wing (Proving Everything Works):**
  - Each level on the Right **directly proves** the matching level across from it on the Left:
    - Physical wiring, backup paths, and math checks prove the Physical Design.
    - **Forward Traceability** (every requirement is satisfied by hardware) + **Backward Traceability** (no unrequested "gold-plated" mystery hardware exists) prove Logical Allocation.
    - **Test Readiness & System Verification Review (`TRR / SVR`):** Every single requirement is linked to an official Inspection/Analysis/Demonstration/Test case and verified with zero defects!

---

# Chapter 3: Lesson 3 — Understanding the Example System: Aircraft Electronics (Avionics) 101

> **What You'll Learn in Lesson 3**
>
> Plain-English explanations of the onboard aircraft electronics used in ModelHarness's built-in practice projects—so when you see names like `CCR`, `GPM`, `RDC`, `ACS`, `DAL-A`, or `Single Point of Failure` on screen in Lesson 5, you immediately recognize what every single one means! *(Remember: ModelHarness itself is 100% generic and works on any industry, not just airplanes.)*

## 3.1 Modern Aircraft Computers: Integrated Modular Avionics (IMA)
In older 1980s airplanes, every single job had its own heavy metal box and miles of separate copper wiring (one box for navigation, one for warnings, one for air data, etc.).

Modern passenger jets (like the Boeing 787 or Airbus A350) use **Integrated Modular Avionics (IMA)**: shared, rugged computer cabinets holding modular processor blades, all linked together by a high-reliability aerospace Ethernet network standard called **ARINC 664 Part 7** (also called **Avionics Full-Duplex Switched Ethernet**). Each swappable hardware box is called a **Line Replaceable Unit (LRU)** because mechanics can slide a faulty box out on the airport ramp and plug a spare in within minutes.

Here are the exact aircraft hardware units you will see inside ModelHarness's built-in projects:

| Short Name | Full Engineering Name | Everyday Analogy & Role Inside the Airplane |
| :--- | :--- | :--- |
| **`CCR`** | **Common Computing Resource** | The rugged server cabinet/rack that physically houses computer blades and governs total cabinet weight (`kilograms`) and power (`Watts`). |
| **`GPM`** | **General Processing Module** | The "CPU brain" blade plugged inside the cabinet that runs flight guidance and cockpit warning logic. |
| **`FMC`** | **Flight Management Computer** | The main flight navigation and sensor-monitoring computer (used in our starter Project 1). |
| **`RDC`** | **Remote Data Concentrator** | A rugged field translator mounted near external nose/wing probes that converts raw sensor readings (`AirDataSample`) into digital network packets (`AirDataFrame`). |
| **`ACS`** | **Avionics Core Switch** | A high-reliability aerospace network router (`ACS_A` and `ACS_B`) inside the main electronics bay. |
| **`ARS`** | **Avionics Remote Switch** | A physically separated network switch (`ARS_Fwd`) mounted in a different bay of the airplane for extra physical damage protection. |
| **`CAS` / `GDU`** | **Crew Alerting System / Graphics Display Unit** | The cockpit pilot screens that flash red or amber warnings (`FailureAlert`, `CrewAlertSymbology`) to the flight crew. |
| **`FCM`** | **Flight Control Module** | The computer that receives `GuidanceCommand` signals and moves the airplane's wing and tail control surfaces. |
| **`NMS` / `MaintenanceTerminal`** | **Network Management Server** | A non-flight-critical logging computer that records `DiagnosticHealthLog` / `MaintenanceLog` entries for ground mechanics after landing. |
| **`AirDataSensor`** | **External Air Data Sensor** | Physical pitot/static pressure probes mounted **outside** the avionics system boundary measuring airspeed and altitude. |

## 3.2 Safety Criticality: Design Assurance Level (`DAL-A` Through `DAL-D`)
Under aerospace certification standards (**ARP4754A** for aircraft systems and **DO-178C** for airborne software), every function is assigned a **Design Assurance Level (DAL)** measuring how serious a mid-flight failure would be:

| Safety Level | Failure Consequence | Real Example in ModelHarness | Backup Network Switch Rule (`MH-09`) |
| :---: | :--- | :--- | :--- |
| **`DAL-A`** *(Catastrophic)* | Could prevent continued safe flight and landing. | Flight Control (`GuidanceCommand`), Air Data (`AirDataFrame`), Cockpit Warnings (`FailureAlert`, `CrewAlertSymbology`). | **MUST have two independent backup network switches** (e.g., `ACS_A` AND `ACS_B`, or `ACS_A` AND `ARS_Fwd`). Zero Single Point of Failure! |
| **`DAL-B`** *(Hazardous)* | Serious injury or severe crew workload. | High-altitude cold-soak survival (`RDC_AirData` down to `-55 degrees Celsius`). | **Dual independent switches required** on critical flows. |
| **`DAL-C`** *(Major)* | Noticeable reduction in safety margins. | Secondary navigation or utility status links. | Single switch allowed. |
| **`DAL-D`** *(Minor)* | Slight inconvenience, zero impact on safe flight. | Ground mechanic logs (`MaintenanceLog`, `DiagnosticHealthLog` to `NMS_Server`). | **Single switch (`ACS_A` only) is ALLOWED!** ModelHarness proves zero false alarms on `DAL-D`. |
| **`DAL-E` / `QM`** | No safety effect (`Quality Managed`). | Cabin entertainment or non-safety utilities. | Single switch allowed. |

## 3.3 Single Point of Failure (SPOF) — Why Two Parallel Switches Matter
> **Everyday Analogy — Two Bridges Across a River**
>
> Imagine an emergency ambulance (`DAL-A` flight-control data) that must cross a river even during an earthquake. Putting **two lanes on the same bridge**—or driving over Bridge A and then Bridge B one after the other in a single chain—still leaves the ambulance completely stranded if Bridge A collapses. That fragile bottleneck is called a **Single Point of Failure (SPOF)**.
>
> The only safe design is **two completely separate bridges running in parallel**:
> - **Channel A:** `Remote Data Concentrator → Switch A → General Processing Module`
> - **Channel B:** `Remote Data Concentrator → Switch B → General Processing Module`
> Now, even if Switch A completely loses power mid-flight, Switch B keeps delivering airspeed data without dropping a single beat!

## 3.4 Physical Budgets With Scientific Units: Technical Performance Measures (TPMs)
Engineers track numeric budgets—called **Technical Performance Measures (TPMs)**—with strict physical units across the entire design:
1. **Additive Budgets (Timing Latency, Mass, Electrical Power):**
   - Components along a signal path add up. Example (Project 1): `Flight Management Computer (40 milliseconds)` + `Core Switch (50 milliseconds)` + `Crew Alerting System (60 milliseconds)` = **`150 milliseconds`** against a requirement limit of `<= 200 milliseconds` → **`+50 milliseconds` safety margin (PASS!)**.
   - ModelHarness automatically converts mixed units using the **International System of Units (SI)**—so `0.05 seconds` + `40 milliseconds` is accurately computed as `90 milliseconds`.
2. **Worst-Case Envelope Budgets (Temperature):**
   - Temperatures do not add together! If a requirement demands survival down to `-55 degrees Celsius`, a box rated to `-60 degrees Celsius` passes with `+5 degrees Celsius` of extra cold margin. ModelHarness converts Celsius to absolute **Kelvin** using the proper **affine offset formula** (`Kelvin = Celsius + 273.15`).
3. **Reliability Product Budgets (System Availability):**
   - When two components operate in series, their uptime percentages multiply: `99.85% × 99.85% = 99.700225% >= 99.5%` → **`+0.200225%` margin (PASS!)**.

---

# Chapter 4: Lesson 4 — Reading Systems Modeling Language Version 2 (SysML v2) Like Plain English

> **What You'll Learn in Lesson 4**
>
> Why the global engineering industry is moving to **Systems Modeling Language version 2 (SysML v2)**, the 4 clean folders inside every ModelHarness file, the "Cookie Cutter" rule (`def` vs. usage), how **Port Conjugation (`~`)** works like a wall plug and outlet, and a plain-English translation of real `.sysml` code.

## 4.1 What Is Systems Modeling Language Version 2 (SysML v2)?
- **Old Standard (`SysML v1`, 2007–2024):** Stored models inside proprietary binary archives (`.mdzip`). Hard to track changes in Git, hard to compare versions, and difficult to check outside expensive graphical tools.
- **Modern Standard (`SysML v2`, published by the Object Management Group for 2025/2026x):** Gives engineers **both** clean, human-readable **plain-text code (`.sysml` files)** AND **graphical diagrams** backed by the exact same formal mathematics (called **Kernel Modeling Language**). Because `.sysml` is plain text, software engineers, Git version control, open-source parsers (`sysml-sdk`), and **CATIA Magic / Cameo 2026x** all share one exact source of truth!

## 4.2 The 4 Clean Folders & The "Cookie Cutter" Rule
Every ModelHarness `.sysml` file is neatly organized into **4 sub-packages (folders)** inside one top-level package:
1. **`package Requirements`** — The written rules the system must obey, plus who approved them and their digital fingerprint.
2. **`package Logical`** — Actual software/system behaviors, operating modes (states), and network messages—*without* creating fake dummy mirror copies of every physical metal box!
3. **`package Physical`** — Real hardware boxes (`part`), connector plugs (`port`), wires (`connect`), data signals (`flow`), math budgets (`assert constraint`), and traceability links (`allocate`, `satisfy`).
4. **`package Verification`** — Official Inspection/Analysis/Demonstration/Test cases proving every requirement passes (`verify`).

> **Everyday Analogy — The Cookie Cutter (`def`) vs. Real Cookies (Usages)**
>
> Whenever you read `.sysml` code, spotting the tiny keyword **`def`** (short for *Definition*) unlocks everything:
> - **`part def AlertCoreSwitch :> ACS;`** is a **cookie cutter (blueprint)**. The `:>` arrow means *"inherits from `ACS`"* (so it automatically inherits attributes like processing delay).
> - **`part acsA : AlertCoreSwitch;`** and **`part acsB : AlertCoreSwitch;`** (no `def`!) are **two real physical cookies (switches)** stamped out from that blueprint!
> - **`:>>`** sets a specific value on one box: `attribute :>> processingLatency = 40 [ms];` means *"This specific box takes 40 milliseconds."*

## 4.3 Line-by-Line Plain-English Walkthrough of Real `pilot1_fmc_cas.sysml`

### Part 1: Requirements & Tamper-Evident `@Provenance` (Origin Stamp)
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
- `<'REQ-FMC-001'>` gives this requirement its official ID tag.
- `@Provenance` (origin audit stamp) records **who** approved it (`chief_systems_eng`), **why**, and the **256-bit Secure Hash Algorithm (`SHA-256`) digital fingerprint (`source_text_hash`)** of the exact English sentence. If someone edits the spreadsheet later, ModelHarness compares the fingerprints and flags an outdated **Suspect Link** automatically!
- `#derivation connection` formally links child requirement `REQ-FMC-001` back to its parent `SYS-ALERT-001`.

### Part 2: Port Conjugation (`Port` vs. `~Port`) — Plug Into Wall Socket!
> **Everyday Analogy — Power Plugs & Wall Outlets**
>
> You cannot plug a male power cord into another male power cord—one side must be the **plug (sending power out)** and the other side must be the **wall socket (receiving power in)**.
>
> In Systems Modeling Language version 2, a `port def` declares a connector sending data **`out`**. Adding a tiny wavy tilde **`~`** (`~AlertPort`, called **Port Conjugation**) on the receiving computer flips **`out` → `in`**, turning it into the matching socket!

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
If an engineer accidentally forgets the `~` on the receiving `CAS` display, they just wired an **output directly into another output**—and ModelHarness's validator (`MH-03`) catches it instantly!

### Part 3: System Boundary (`bind`), Wires, Math Budgets & The 4-Chain Loop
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
- **System-of-Interest Boundary (`bind`):** External sensors outside `AlertSystem` are forbidden from reaching illegally straight into an internal box. They must connect to the outer boundary port (`sensorBoundaryIn`), which delegates cleanly inside via `bind`.
- **The Complete 4-Chain Traceability Loop:**
  1. **`derive`** connects child requirement `REQ-FMC-001` → parent `SYS-ALERT-001`.
  2. **`allocate`** assigns Logical behavior `detectSensorFailure` → Physical box `fmc`.
  3. **`satisfy`** proves Physical box `fmc` fulfills `REQ-FMC-001`.
  4. **`verify`** links Formal Test Case `VerifyFmcFailureAlert` (`Test`, `DAL-A`) → `REQ-FMC-001`.

---

# Chapter 5: Lesson 5 — Visual Guided Tour of the Upgraded ModelHarness Studio Interface

> **What You'll Learn in Lesson 5**
>
> Now that you understand Requirements, the V-Model, Avionics boxes, and Systems Modeling Language version 2, every screen in **ModelHarness Studio** will make immediate sense! You will learn how to launch Studio in 10 seconds, understand the 3-tier framed workbench layout, explore all 5 workspace modes with real Light and Dark mode screenshots, and complete a 2-minute hands-on tour.

## 5.1 Starting ModelHarness Studio in One Command
From the `modelharness-v2/` project folder in PowerShell:
```powershell
# Start ModelHarness Studio (runs both the web interface and local verification engine)
.\.venv\Scripts\python.exe cli.py serve --host 127.0.0.1 --port 8091
```
Open **`http://127.0.0.1:8091`** in Chrome, Edge, or Firefox. *(Tip: `cli.py serve` defaults to port `8080`; pass any free port like `--port 8091` if another local program uses `8080`.)*

## 5.2 Understanding the 3-Tier Framed Workbench (Why Every Box Is Clearly Separated)
ModelHarness Studio uses a **3-tier desktop workbench layout** inspired by **CATIA Magic / Cameo Enterprise Architecture**:
- **Tier 0 — Structural Frame (Recessed `7px` Gutters):** Cool steel-blue (Light mode) or deep obsidian (Dark mode) gaps physically separate every tool window so your eye immediately sees where one region ends and the next begins.
- **Tier 1 — Docked Tool Windows (`MODEL EXPLORER` & `PROPERTIES INSPECTOR`):** Clearly titled panels on the left (with aligned `34px` headers).
- **Tier 2 — Elevated Main Document Window:** Your wide engineering canvas (~78% of screen width), opening straight onto the interactive **Internal Block Diagram (IBD — hardware wiring view)**.

![ModelHarness Studio Upgraded 3-Tier Framed Workbench — Architectural Light Internal Block Diagram View](docs/images/ui_light_ibd.png)

### Every Region on Your Screen — Explained in Plain English

| Screen Region | What You See | Plain-English Purpose |
| :--- | :--- | :--- |
| **Row 1: Global Mode Bar** *(Top)* | `ModelHarness Studio v2.1` · **`Diagrams`** · **`Overview`** · **`Specs`** · **`Allocate`** · **`Audit & ECR`** · `Quick Jump Ctrl+K` · `Dark/Light` · `?` | Switches between the **5 workspace modes** (2 visual/health lenses + 3 V-Model lifecycle stages; keys `1`–`5`), opens instant search (`Ctrl+K`), toggles Light/Dark theme, and opens keyboard shortcuts (`?`). |
| **Row 2: Model Context Strip** *(Below Row 1)* | `Model:` selector · `PASS 14/14` badge · `Pack:` · `Notation:` · `.sysml` / `Excel` / `HTML` · `Explorer` · `Inspector: Left` | Switches between the 4 practice projects, displays live verification status, changes rule pack or SysML v2 notation style, downloads deliverables, and toggles or moves panels. |
| **Left Top: `MODEL EXPLORER`** | `Containment` \| `Spec Tree` \| `Projects` + filter box + numbered folders (`01 Physical Architecture`, `02 Requirements`, `03 Logical Behavior`, `04 Verification Cases`) | Your model's folder tree (just like Cameo's Containment Tree). Filter any block or requirement instantly and click it to inspect its details. |
| **Left Bottom: `PROPERTIES INSPECTOR`** | `Properties` \| `Trace (N)` \| `SysML v2` + dock-right & close buttons | Live specification sheet for whatever you clicked! Shows the **2-column `Property / Value` grid**, base `out` vs. conjugated `~in` ports, clickable trace chips, and syntax-highlighted **SysML v2 source** with `Wrap` and `Copy`. *(Press `]` to move it: Bottom-Left → Right Side → Off.)* |
| **Center: Main Document Window** | Unified `34px` header (`IBD Diagram`, `Req Trace`, `SE Vee`, `RTM`, `ICD`, `N² Matrix` + Scope & Zoom) over a subtle dot-grid drafting board | Your clean, uncluttered primary engineering canvas. **Click directly on any hardware box or budget card inside the diagram** to inspect it! |
| **Bottom: Status Bar** | Live activity message on left · `Elements: 225/500 · Trace: 100%/100% · TPM: 9/9 · 14/14 Rules PASS` on right | Always-visible health strip tracking CATIA Magic Community Edition's 500-element cap, forward/reverse traceability, physical budgets, and passing rules. |

### Why Exactly These 5 Workspace Modes?
Instead of cramming 10+ cluttered tabs across the top, Studio groups every job into **5 focused mental modes**:
1. **`Diagrams` (`1` — Architect's Visual Lens):** Placed first (just like Cameo) to view the **Internal Block Diagram**, **Requirement Trace**, **Systems Engineering V-Model**, **Requirements Traceability Matrix (RTM)**, **Interface Control Document (ICD)**, and **N-Squared Interaction Matrix (`N²`)**.
2. **`Overview` (`2` — Executive & Budget Health Lens):** Instant readiness view of all 4 lifecycle gates and clickable **Technical Performance Measure** budget bars.
3. **`Specs` (`3` — V-Model Stage 1: Requirements Gate):** Import spreadsheets or Requirements Interchange Format files, catch vague wording in Quarantine, and run bounded Artificial Intelligence extraction.
4. **`Allocate` (`4` — V-Model Stage 2: Human Sign-Off & Build):** Review friendly allocation spreadsheets, lock with a digital fingerprint, and compile deterministic `.sysml`.
5. **`Audit & ECR` (`5` — V-Model Stage 3: Verification & Change Control):** Read-only 14-rule auditing, **What-If Engineering Change Request (`ECR`)** simulations, switch-outage drills, plain-English diffs, and Cameo folder watching.

## 5.3 Reading the Obsidian Dark `N-Squared (N²) Component Interaction Matrix`
Click **`N² Matrix`** in the Main Document Window header and click **`Dark`** in the top-right corner to inspect how every physical hardware box communicates in crisp **Obsidian Dark** mode:

![ModelHarness Studio Obsidian Dark Mode — N-Squared Component Interaction Matrix](docs/images/ui_dark_n2.png)

**How to Read an N-Squared Matrix in 5 Seconds:**
- **Diagonal boxes (`acsA`, `gpm`, `rdc`, `cas`):** The physical hardware units in your system. Click any diagonal box to inspect it in `PROPERTIES INSPECTOR`.
- **Shaded blue cells off the diagonal (e.g., Row `gpm`, Column `acsA` → `FlightAlert, MaintenanceLog`):** Means **Row (`gpm`) sends those signals TO Column (`acsA`)**! A dash (`—`) means no direct flow travels in that direction.
- **Look back at Figure 5.1 (`Internal Block Diagram`):** Every hardware box renders its **live attributes directly inside the compartment** (`latency = 30 ms`, `mass = 6 kg`, `power = 55 W`), with square white **Base Ports (`out`)** and blue **Conjugated Ports (`~in`)**.

## 5.4 Reading `Overview & Technical Performance Measures`
Click **`Overview`** (or press `2`) to check project readiness at a glance:

![ModelHarness Studio — Lifecycle Overview & Technical Performance Measures](docs/images/ui_overview_tpm.png)

- **Top Review Gate Strip:** Shows all 4 ISO 15288 gates (`System Requirements Review` → `System Verification Review`). Click any gate to jump directly to its tab.
- **4 Summary Metric Cards:** Overall `PASS/FAIL` verdict, Bidirectional Traceability (`100% / 100%`), passing physical budgets (`9 / 9`), and CATIA Magic Community Edition element cap (`225 / 500`).
- **Clickable Budget Bars:** Green (`PASS`), amber (`TIGHT`—like `67 ms <= 70 ms` with only `3 ms` margin left!), and red (`OVER`). Clicking any bar immediately opens that exact math constraint and linked requirement in `PROPERTIES INSPECTOR`.

## 5.5 Seeing the `Specs & Quality` Quarantine Gate in Action
Switch **`Model:`** in Row 2 to **`Incoming Draft Specs (Quarantine Demo)`** (or press `3`) to watch ModelHarness stop vague requirements *before* Artificial Intelligence ever sees them:

![ModelHarness Studio — Specs & Quality Gate (Quarantine Hold Queue)](docs/images/ui_specs_quarantine.png)

- **Red Quarantine Cards (`REQ-BAD-001`, `REQ-BAD-002`):** Flag every banned vague word (`"quickly"`, `"safely"`, `"adequate"`, `"efficiently"`) and missing field (`DAL`, verification method, owner, `shall`) with exact step-by-step repair instructions.
- **Guided Inline Repair:** Fix fields using the dropdowns (or click **`Fill Valid Example`**) and click **`Apply Fixes & Re-Screen`** to watch Quarantine drop cleanly to `0`.

## 5.6 Keyboard Shortcuts & Your First 2-Minute Guided Exercise

| Shortcut | What It Does |
| :---: | :--- |
| **`Ctrl + K`** | Open **Quick Jump Command Palette** — type any block, requirement, budget, project, or mode name and press `Enter` |
| **`1` – `5`** | Jump directly between `Diagrams` (`1`), `Overview` (`2`), `Specs` (`3`), `Allocate` (`4`), and `Audit & ECR` (`5`) |
| **`[`** | Show or hide the **Model Explorer** window |
| **`]`** | Move **Properties Inspector** between `Bottom-Left` → `Right Side` → `Off` |
| **`?`** / **`Esc`** | Toggle Shortcuts Help / close active popup |

> **Try It Yourself (Your First 2-Minute Hands-On Tour!)**
>
> 1. Open **`http://127.0.0.1:8091`** — Pilot 3 (*Common Core Avionics*) loads straight onto the **Internal Block Diagram**.
> 2. Click the yellow **`gpmFlight : GpmFlight`** box inside the diagram → watch `PROPERTIES INSPECTOR` display `30 ms`, `6 kg`, `55 W`. Click **`Trace (15)`** to see its conjugated ports, then **`SysML v2`** to see its exact code!
> 3. Click **`N² Matrix`** in the canvas header, then click **`Dark`** in the top-right corner to inspect the Obsidian Dark interaction grid.
> 4. Press **`Ctrl + K`**, type `guidance`, and press `Enter` to inspect the tight `67 <= 70 ms` timing budget!

---

# Chapter 6: Lesson 6 — Why Artificial Intelligence Must Be Caged & The 6-Layer Pipeline

> **What You'll Learn in Lesson 6**
>
> Why letting a Large Language Model generate `.sysml` files directly fails in safety-critical engineering, the **5 Non-Negotiable Guardrails** that make ModelHarness auditable, and a layer-by-layer walkthrough from raw spreadsheet (Layer 0) to validated model (Layer 4 & Layer 5).

## 6.1 Why Artificial Intelligence Must Never Write Modeling Code Directly
If someone tells an aerospace review board *"We hooked ChatGPT up to write our SysML v2 blueprints!"*, senior engineers immediately reject it for 4 reasons:
1. **Hallucinated Syntax & Broken Wiring:** Language models invent invalid keywords, forget `~` port conjugation, reference missing connectors, or mix up `seconds` and `milliseconds`.
2. **Non-Determinism:** Running the exact same prompt twice yields different models—unacceptable under aviation certification (**DO-178C / ARP4754A**), which demands exact repeatability.
3. **Silent Guessing on Vague Input:** Feed an Artificial Intelligence *"react quickly"* and it happily invents `50 ms` with zero engineering approval.
4. **Destructive Overwrites:** Regenerating files destroys months of carefully arranged CATIA Magic diagrams.

> **Everyday Analogy — The 5-Station Certified Aerospace Factory**
>
> Think of ModelHarness as a **strictly governed 5-station engineering factory**:
> - **Layer 0 (The Front-Door Bouncer — Zero AI):** Checks every incoming requirement for vague wording and missing fields. Bad rows go straight to Quarantine.
> - **Layer 1 (The AI Intake Clerk — The ONLY AI in the Entire System):** Reads clean English sentences and fills out a strict, structured checklist form (**JavaScript Object Notation / JSON**). **Strictly forbidden from touching blueprints!**
> - **Gate 1 (The Chief Engineer's Sign-Off):** A human engineer reviews friendly spreadsheets, writes an explanation for any edits, and stamps a tamper-evident **256-bit Secure Hash Algorithm (`SHA-256`) digital seal**.
> - **Layers 2, 3 & 5 (Precision Computer-Controlled Machines — Zero AI):** Deterministic rule tables (**Architecture Decision Tables** executed in Rust) + Python compiler assemble **10 out of 10 bit-for-bit identical** `.sysml` blueprints.
> - **Layer 4 (The Independent Quality Inspector — Real Open-Source Parser):** Parses the final `.sysml` file with the official **Open-MBEE `sysml-sdk`** compiler and verifies all 14 safety, wiring, and math rules.

### The 5 Non-Negotiable Architectural Guardrails (`AGENTS.md`)
1. **Strict Artificial Intelligence Boundary:** Large Language Models run **only in Layer 1** to output strict **Pydantic JSON (`IntentBundle`)**. A hard firewall (`RAW_SYSML_LEAK_RE`) immediately aborts if the model ever tries to leak SysML syntax!
2. **Zero Artificial Intelligence in Layers 2–5:** Everything after human sign-off is 100% deterministic Python + Rust (`zen-engine` rule engine + `sysml-sdk` parser), proven **10/10 bit-for-bit identical** by SHA-256.
3. **Quarantine Over Guessing:** Vague specs (Layer 0) or unknown engineering patterns (Layer 2) go to **Quarantine**—never guessed.
4. **Real Parser Only (Zero Regular-Expression Guessing):** Every audit, diff, diagram, and report reads the real typed **Abstract Syntax Tree (AST — the computer's exact grammatical map)** built by Open-MBEE `sysml-sdk`.
5. **Cryptographic Human Sign-Off:** Every build passes through **Gate 1** human approval and SHA-256 sealing (`SignedBaseline`).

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

## 6.2 Quick Peek Inside Each Pipeline Stage
- **Layer 0 (`pipeline/quality_gate.py`, `reqif_loader.py`):** Reads `.csv`, `.xlsx`, and **Requirements Interchange Format (ReqIF `.reqif` / `.reqifz`)**, maps arbitrary DOORS/Polarion column names automatically, blocks XML security attacks, and screens vague words, EARS syntax, and required fields.
- **Layer 1 (`pipeline/retriever.py`, `extractor.py`, `llm_adapter.py`):** Uses **3-Store Retrieval-Augmented Generation (RAG — looking up approved reference facts before asking the AI)** from (1) Canonical Glossary, (2) Live Active Model symbols, and (3) Approved Few-Shot Examples—plus a local **SQLite Write-Ahead Logging (WAL)** cache so unchanged rows never re-run. Supports both local **Ollama** (`qwen2.5-coder:14b` / `gemma4:12b`) and company **Enterprise OpenAI-compatible** servers via `.env`.

### Real Example: What Layer 1 Extracts (Clean JSON Checklist — Zero SysML!)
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
- **Gate 1 (`pipeline/human_gate.py`):** Turns that JSON into editable spreadsheets in the **Allocate** tab, requires an engineering rationale for any edit, and seals the baseline with a 64-character `SHA-256` hash.
- **Layer 2 (`pipeline/adt/`):** Evaluates human-readable YAML lookup rules (**Architecture Decision Tables**) inside Rust **`zen-engine`**:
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
- **Layers 3, 5 & 4 (`core/assembler.py`, `emitter.py`, `parser_adapter.py`, `validation/rules.py`):** Merge all requirements cleanly into one deduplicated model graph, emit canonical `.sysml` text, and run **3 mandatory verification stages** (Stage 1 Real OMG Parse → Stage 2 Deep Reference Walker → Stage 3 Rules `MH-01`–`MH-14`).

---

# Chapter 7: Lesson 7 — All 14 Automated Safety & Quality Checks (`MH-01` Through `MH-14`)

> **What You'll Learn in Lesson 7**
>
> Every single automated check inside ModelHarness's verification engine—explained in plain English with full terms—plus how General vs. Strict audit profiles work and how to test real broken models live in Studio.

| Rule ID | Full Check Name | What Bug It Catches (Plain English) | Real-World Risk If Missed | Audit Mode |
| :---: | :--- | :--- | :--- | :---: |
| **`MH-01`** | **OMG SysML v2 Grammar Syntax** | Missing semicolons, mismatched braces, or invalid SysML v2 keywords. | CATIA Magic / Cameo refuses to import the file. | General & Strict |
| **`MH-02`** | **Deep Reference Integrity** | Typing a box, connector port, or requirement to a name that does not exist anywhere in the model. | Silent red broken proxy links inside Cameo. | General & Strict |
| **`MH-03`** | **Port Conjugation & Direction** | Wiring an output plug (`out`) to another output plug (`out` — missing `~`), or wiring two inputs (`~in`) together. | Two hardware boxes trying to transmit into each other on the same electrical pin! | General & Strict |
| **`MH-04`** | **Signal Payload & Port Match** | Sending a `MaintenanceLog` through a connector port declared to carry `FailureAlert`. | Data corruption or software crash on the avionics bus. | General & Strict |
| **`MH-05`** | **Requirement Satisfaction & Anti-Gold-Plating** | A requirement exists with no hardware fulfilling it (`satisfy`)—plus **Reverse Traceability** flagging unrequested mystery hardware. | Missed customer requirement, or paying to certify unapproved hardware. | General & Strict |
| **`MH-06`** | **V-Model Verification Closure** | A requirement has no linked test case (`verify`) or uses an invalid method outside Inspection/Analysis/Demonstration/Test. | Regulators reject certification for lack of test proof. | General & Strict |
| **`MH-07`** | **Bound Math Constraint Discipline** | A math budget exists on paper (`actual <= limit`) but isn't wired to real hardware box attributes. | Unchecked "paper math" disconnected from real component values. | General & Strict |
| **`MH-08`** | **System Boundary Discipline** | An external sensor outside the system illegally connects straight to an internal box without crossing the System-of-Interest boundary port (`bind`). | Broken external connector pinout ownership. | General & Strict |
| **`MH-09`** | **Safety-Level Redundancy (No Single Point of Failure)** | A critical `DAL-A` or `DAL-B` flow has 0 switches, 1 switch, or 2 switches chained in series. *(Smartly exempts minor `DAL-C`/`D`/`E`/`QM` links!)* | A single failed network switch wipes out flight controls! | General & Strict |
| **`MH-10`** | **Scientific Unit-Aware Budget Math** | Evaluates every numeric constraint converting units automatically (`ms/s`, `kg/lb`, `W/kW`, Celsius-to-Kelvin `+273.15`, availability `pct × pct`) with exact margins. | Missed timing deadline (`220 > 200 ms`), overweight cabinet, or overheating unit. | General & Strict |
| **`MH-11`** | **Requirement Hierarchy & 500-Element Cap** | Derived child requirements missing a parent link, OR model size exceeding CATIA Magic Community Edition's 500-element cap. | Untraceable requirement creep or Cameo Community Edition refusal to load. | General & Strict |
| **`MH-12`** | **Origin Provenance & Suspect Links** | Missing `@Provenance` audit tags OR the stored digital fingerprint (`source_text_hash`) no longer matches the requirement spreadsheet text. | Silent requirement drift—blueprint no longer matches the contract! | **Strict Only** |
| **`MH-13`** | **Governance Pack Anatomy & Multi-Edge Closure** | Missing required pack anatomy slots/triads or missing traceability links (`allocate`, `satisfy`, `refine`, `verify`). | Incomplete event-triggered specifications slip into design. | Pack-Active |
| **`MH-14`** | **Tier Ordering & Budget Conservation** | Child claiming a higher tier than its parent (`Level 1` under `Level 3`) OR child relaxing a parent budget guarantee. | A subsystem silently violates a top-level system requirement. | Pack-Active |

### General vs. Strict Audit Modes (When to Use Each)
- **General Mode (`--profile general`):** Best for auditing **any hand-authored CATIA Magic / Cameo `.sysml` export** created outside ModelHarness (cleanly skips `@Provenance` rule `MH-12` while running `MH-01`–`MH-11`).
- **Strict Mode (`--profile strict`):** Best for **governed ModelHarness baselines** and **Suspect Link** drift audits (enforces full origin provenance and cryptographic hash comparison).

### Real Bug Caught Live (`tests/broken_models/broken_mh03_backwards_conjugation.sysml`)
```sysml
part def FMC :> LRU { port alertOut : AlertPort; }    // Sends FailureAlert OUT
part def CAS :> LRU { port alertIn : AlertPort; }     // BUG: Missing ~ conjugation! Also OUT!
```
Even though this snippet has **zero syntax errors**, Layer 4 inspects the real **Abstract Syntax Tree** port typing, catches **`MH-03 ERROR (direction_mismatch: out → out)`**, and flags that row `[MISMATCH]` in the Excel Interface Control Document! All **14 broken fault-injection models** can be audited live inside Studio under **`Audit & ECR → Read-Only 14-Rule Audit`**.

---

# Chapter 8: Lesson 8 — Feature-by-Feature Engineering Deep Dive (Why, How & Worked Examples)

> **What You'll Learn in Lesson 8**
>
> The deeper engineering story behind **all 9 core features** of ModelHarness v2.1. For every feature, you will read: (1) **Why We Built This Feature** (the exact real-world failure it solves), (2) **Technical Mechanism Under the Hood** (exact modules, algorithms, data structures, and math formulas), and (3) **A Concrete Worked Technical Example** (exact input → step-by-step execution → exact result).

---

## 8.1 Feature 1 — Layer 0 Quality Gate, Smart Column Mapper, Anatomy Triads & ReqIF Security
*Modules: [`pipeline/quality_gate.py`](pipeline/quality_gate.py), [`pipeline/reqif_loader.py`](pipeline/reqif_loader.py)*

> **Why We Built This Feature**
>
> Requirement exports from IBM DOORS, Polarion, or Excel rarely share identical column headers, often include untestable buzzwords (*"quickly"*, *"safely"*), and frequently omit safety levels or verification methods. Feeding messy text directly to Artificial Intelligence guarantees silent hallucinations. Also, external **Requirements Interchange Format (ReqIF)** XML files can carry XML Entity Expansion ("Billion Laughs") denial-of-service payloads.

> **Technical Mechanism Under the Hood**
>
> - **Smart Column Alias Mapper (`detect_column_mapping`):** Automatically normalizes real-world spreadsheet headers (`Object Identifier` → `req_id`, `Derived From` → `parent_req_id`, `Requirement Text` → `text`, `Safety Level` → `dal`, `Subsystem` → `owner`).
> - **Pure-Python Screening (Zero AI):** Enforces mandatory metadata, active `shall`, Easy Approach to Requirements Syntax classification, pack vague-word blacklists, safety-rigor advisories (flagging `DAL-A`/`B` quantitative requirements assigned only `Inspection`), and `strict`-mode **co-required anatomy triads** (`[event_trigger, input_interface, response_timing]`).
> - **XML Entity Firewall:** Scans `.reqif`/`.reqifz` byte streams for `<!DOCTYPE` or `<!ENTITY` declarations and aborts with `ReqIFSecurityError` before XML parsing.

> **Worked Technical Example (Blocking & Repairing a Defective Row)**
>
> - **Input (`REQ-BAD-002`):** `text = "The flight system should minimize latency efficiently and adequately."` | `dal = ""` | `verification_method = "Review"` | `owner = ""`
> - **Layer 0 Trace:** Detects missing `shall`, 3 blacklisted vague phrases (`minimize (unbounded)`, `efficiently`, `adequately`), invalid verification method (`Review`), and missing `dal` and `owner`.
> - **Output:** Blocked in **Quarantine Hold Queue** (`passed = False`, never reaches AI) with guided repair steps. After rewriting (`"When FMC detects SensorFailure through FaultPort, the FMC shall transmit FailureAlert to CAS within 100 ms."`, `DAL-A`, `Test`, `Avionics_SE`), re-screening passes (`passed = True`).

---

## 8.2 Feature 2 — Purpose-Built 3-Store Retrieval-Augmented Generation, SQLite Cache & AI Firewall
*Modules: [`pipeline/retriever.py`](pipeline/retriever.py), [`pipeline/extraction_cache.py`](pipeline/extraction_cache.py), [`pipeline/llm_adapter.py`](pipeline/llm_adapter.py), [`pipeline/extractor.py`](pipeline/extractor.py)*

> **Why We Built This Feature**
>
> Dumping a 1,000-page Systems Modeling Language PDF into a vector database still causes syntax hallucinations and inconsistent component names across requirements. Re-calling an AI model on unchanged rows wastes minutes and risks output drift—and without an explicit firewall, models sometimes leak raw modeling syntax inside JSON strings.

> **Technical Mechanism Under the Hood**
>
> - **3 Curated Reference Stores (Zero Grammar PDFs):**
>   1. **Store 1 (Glossary & Libraries):** Canonical IDs, human aliases, boundary roles (`soi | internal | external`), and library base types.
>   2. **Store 2 (Dynamic Active Model Index):** Live symbols parsed via `sysml-sdk` from earlier requirements or an existing Cameo baseline.
>   3. **Store 3 (Approved Few-Shot Bank):** Curated `(English → structured JSON)` compound examples.
> - **Retrieval Engine:** Offline zero-dependency **`rank-bm25`** by default; automatically enables **Hybrid BM25 + ChromaDB** merged via **Reciprocal Rank Fusion** (`score(d) = Σ 1 / (60 + rank(d))`) when `EMBEDDING_MODEL` is configured.
> - **Composite-Key SQLite Write-Ahead Logging (WAL) Cache:** Keyed by `SHA-256(req_row || pack_sha256 || store1_2_digest || schema_version)`. Editing a single requirement word or YAML pack rule auto-invalidates only affected cache rows.
> - **Dual Hallucination Defenses:** `RAW_SYSML_LEAK_RE` raises `SysMLBoundaryViolationError` on any leaked SysML syntax, and `verify_slot_grounding()` flags any invented token not found in the source sentence or Store 1/2 as `UNGROUNDED_SLOT`.

> **Worked Technical Example (Grounding, Instant Cache Hit & Hallucination Catch)**
>
> - **Input:** `REQ-FMC-001` naming `"Flight Management Computer"` and `"Crew Alerting System"`.
> - **Execution:** Store 1 maps aliases to `FMC` and `CAS`; Store 3 supplies a compound example; retrieved citations are logged in `IntentBundle.rag_citations`. Run #1 calls local Ollama (`temperature=0`, JSON Schema) and caches the result in `.cache/extractions.sqlite3`. Run #2 hits the cache in `< 1 ms`. If an AI ever invents `"QuantumHyperBus"`, `verify_slot_grounding()` immediately attaches `UNGROUNDED_SLOT` so the human reviewer sees an amber alert in Gate 1.

---

## 8.3 Feature 3 — Gate 1 Human Review Tables & Cryptographic `SHA-256` Sealing
*Modules: [`pipeline/human_gate.py`](pipeline/human_gate.py), [`core/schemas.py`](core/schemas.py)*

> **Why We Built This Feature**
>
> Systems engineers will not sign off on 400 lines of raw JSON during a design review, and certification boards (**Configuration Control Boards**) demand tamper-evident proof of *who* approved each allocation, *when*, and *why* any AI output was edited.

> **Technical Mechanism Under the Hood**
>
> - **Bidirectional Spreadsheets:** `bundle_to_se_tables()` projects each `IntentBundle` into 4 clean tables (`Blocks/Functions/Modes`, `Ports/Flows/Switches`, `Parametric Budgets`, `Anatomy Slots`); `apply_se_tables_edit()` validates edits back into strict Pydantic models and **blocks saving without a written `override_rationale`** (`BaselineSignatureError`).
> - **Cryptographic Seal (`SignedBaseline.seal()`):** Serializes approved bundles (`frozen=True`, `strict=True`, `extra="forbid"`) into canonical sorted JSON and computes a 64-character **256-bit Secure Hash Algorithm (`SHA-256`)** fingerprint (`bundle_sha256` + `pack_sha256`). Before Layer 2 starts, `assert_valid_signature()` recomputes the hash and halts on any discrepancy.

> **Worked Technical Example (Override Accountability & Tamper Rejection)**
>
> - **Scenario:** In Studio's **Allocate** tab, an engineer changes `FMC` latency from `40` → `45` ms.
> - **Trace:** Status flips from `SHA-256 Locked` to `1 Unsaved Edit — Re-Seal`, enforcing a written justification (*"Updated from Rev C hardware datasheet"*). Re-sealing stamps a fresh `bundle_sha256`. If anyone later alters `45` back to `40` in the JSON file manually, `cli.py compile` immediately halts with `BaselineSignatureError`!

---

## 8.4 Feature 4 — Declarative YAML Governance Packs & Rust `zen-engine` Decision Tables
*Modules: [`core/pack_loader.py`](core/pack_loader.py), [`pipeline/adt/compile_jdm.py`](pipeline/adt/compile_jdm.py), `packs/`*

> **Why We Built This Feature**
>
> Burying engineering rules inside Python `if/elif` chains prevents chief engineers from auditing policy in code reviews and forces software rewrites whenever the tool moves to a new industry (satellites, electric vehicles, robotics, or medical devices).

> **Technical Mechanism Under the Hood**
>
> - **Engine vs. Policy Separation:** Domain safety levels, banned words, hierarchy tiers, budget conservation laws, glossary aliases, and SysML mapping rules live declaratively in YAML files under `packs/<pack_id>/` (with path-traversal protection and SHA-256 hashing).
> - **YAML → Rust `zen-engine`:** `compile_jdm.py` compiles human-readable YAML tables (`01_entities.yaml`..`05_relationships.yaml`) into **JSON Decision Model (JDM)** graphs evaluated in Rust (~12 microseconds per rule), supporting `hit_policy: first` and `collect`. Unmatched patterns return `{}` → `UnmappedPatternError` (Quarantine)—never guessing.

> **Worked Technical Example (Safety-Gated Routing & Zero-Code Spacecraft Portability)**
>
> - **Avionics Policy:** `{verb: "transmit", dal: "DAL-A", has_dual_switches: true}` matches `ADT-IF-003` → dual-channel redundant flow; `{verb: "publish", dal: "DAL-D", has_dual_switches: false}` matches `ADT-IF-007` → single-channel flow (exempt from redundancy error).
> - **Third-Domain Proof:** Automated test `test_vr2_zero_code_third_domain_spacecraft_thermal_and_power_pack_portability` creates a **Spacecraft Thermal & Electrical Power** YAML pack (`Mission → Spacecraft → Payload`, `-135 degC` cryogenic survival + bus `W` conservation) and compiles + verifies it end-to-end with **zero Python edits**!

---

## 8.5 Feature 5 — Canonical Multi-Requirement Assembler & Cross-Requirement Port Auto-Wiring
*Modules: [`core/assembler.py`](core/assembler.py)*

> **Why We Built This Feature**
>
> Compiling requirements one-by-one creates duplicate `part def` declarations, disconnected fragments, and bloated "dummy logical mirror boxes" that waste CATIA Magic Community Edition's 500-element budget. Moreover, real interface specs often state the sender in Document A and the receiver in Document B.

> **Technical Mechanism Under the Hood**
>
> - **Unified `SemanticModelGraph`:** Canonicalizes all aliases via Store 1 into single unique blocks, keeps `Logical` strictly to genuine behaviors/states/signals allocated onto `Physical` blocks, and supports black-box System-of-Interest satisfaction.
> - **Unilateral Boundary Port Auto-Wiring (`SE-2`):** Tracks open one-sided `transmit` ports and one-sided `receive` ports across all requirements and automatically pairs matching `port_type_name` / `payload` endpoints into conjugated connections and flows.

> **Worked Technical Example (Pairing Two Separate Requirements Automatically)**
>
> - **Requirement A:** *"The `RDC` shall transmit `NavStateFrame` via `NavStatePort`."* *(No receiver named!)*
> - **Requirement B:** *"The `GPM` shall receive `NavStateFrame` via `NavStatePort`."* *(No sender named!)*
> - **Assembler Output:** Pairs them across requirements into base `NavStatePort` on `RDC`, conjugated `~NavStatePort` on `GPM`, `connect rdc.navStateOut to gpm.navStateIn`, and `flow of NavStateFrame`—with zero duplicate parts!

---

## 8.6 Feature 6 — Multi-Projection Canonical Emitter & Lossless Day-2 Cameo Merge
*Modules: [`core/emitter.py`](core/emitter.py), [`core/baseline_merger.py`](core/baseline_merger.py)*

> **Why We Built This Feature**
>
> Different companies standardize on different SysML v2 notation styles (`vanilla` vs. `@metadata` vs. `#semantic_dsl`); Windows vs. Linux line endings (`CRLF` vs. `LF`) break repeatable hashes; and re-generating a model after a Day-2 requirement change normally wipes out custom packages engineers added inside CATIA Magic.

> **Technical Mechanism Under the Hood**
>
> - **3 Projections From 1 Model:** Renders one neutral graph into `vanilla`, `metadata_tags`, or `semantic_dsl`, normalized to canonical UTF-8 Unix `LF` bytes (`10/10` identical SHA-256 hashes), with single-file `--bundle` and team-sharded `--partition-by owner` exports.
> - **Byte-Accurate Lossless Merger:** `extract_unmanaged_slices()` locates all human-authored packages outside managed sections across CRLF and LF files, updates only changed requirements, and re-injects human packages verbatim with mathematical idempotency (`SHA256(merge(merge(B, D), D)) == SHA256(merge(B, D))`).

> **Worked Technical Example (3 Live Styles + Preserving Manual Cameo Packages)**
>
> - **Same `gpmFlight` part toggled live via Row 2's `Notation:` selector:**
>   - `vanilla`: `part gpmFlight : GpmFlight { attribute :>> processingLatency = 30 [ms]; }`
>   - `metadata_tags`: `part gpmFlight : GpmFlight { @ResourceArtifact; attribute :>> processingLatency = 30 [ms]; }`
>   - `semantic_dsl`: `#resourceArtifact part gpmFlight : GpmFlight { attribute :>> processingLatency = 30 [ms]; }`
> - **Day-2 Merge:** When a thermal engineer adds `package UserExtensions { part thermalBracket; }` in Cameo, running `cli.py compile delta_signed.json --baseline cameo_rev2.sysml` updates the delta requirement while keeping `package UserExtensions` **100% untouched**.

---

## 8.7 Feature 7 — 3-Stage Open-MBEE `sysml-sdk` Auditor (Deep Refs, Graph SPOF & Affine Unit Math)
*Modules: [`core/parser_adapter.py`](core/parser_adapter.py), [`validation/rules.py`](validation/rules.py)*

> **Why We Built This Feature**
>
> Text-search regex linters break on nested SysML v2 syntax. Preflight testing also proved that Open-MBEE `sysml-sdk 0.3.1` catches grammar errors immediately on load **but silently tolerates unresolved type names until you actively walk the pointer graph**. Likewise, counting switches naively misses series-switch Single Points of Failure, and linear multiplication fails on Celsius-to-Kelvin temperatures.

> **Technical Mechanism Under the Hood**
>
> - **16 MB Windows Stack Guard + Stage 2 Deep Reference Walker:** Wraps every Rust `sysml-sdk` parse inside a 16 MB worker thread with deterministic C-heap cleanup (`LoadedModel.close()`), then recursively traverses every `ownedTyping`, port, flow, connection, allocation, and requirement target (`MH-02`).
> - **Graph Cut-Vertex Redundancy Proof (`MH-09`):** Builds a directed connectivity graph per `DAL-A`/`B` flow and tests whether removing **any single switch** breaks connectivity—while cleanly exempting `DAL-C`/`D`/`E`/`QM` links.
> - **Linear + Affine Unit Engine (`MH-10`):** Evaluates constraints via `UnitSpec(scale, offset)` (`v_base = v × scale + offset`), handling `ms ↔ s`, `kg ↔ lb`, `W ↔ kW`, Celsius-to-Kelvin (`+273.15`), bilateral tolerances, and series reliability products (`pct × pct`).

> **Worked Technical Examples (4 Real Mathematical Proofs)**
>
> 1. **Stage 2 Deep Reference (`MH-02`):** `port badPort : GhostPort;` passes Stage 1 parsing with 0 syntax errors, but Stage 2 catches `UnresolvedReference("GhostPort")` → **FAIL (`MH-02`)**.
> 2. **Graph Single-Point-of-Failure (`MH-09`):** Series chain `FMC → ACS_A → ACS_B → CAS` fails when `ACS_A` is removed (**FAIL**); parallel `ACS_A || ACS_B` survives (**PASS**); `DAL-D` single-switch `GPM → ACS_A → NMS_Server` passes with zero false alarms (**PASS**).
> 3. **Mixed Unit + Affine + Availability Math (`MH-10`):**
>    - `0.05 [s] + 40 [ms] + 60 [ms]` = `150 ms <= 200 ms` (**Margin `+50 ms`, PASS**).
>    - `-60 [degC] <= -55 [degC]` → `213.15 K <= 218.15 K` (**Margin `+5 K`, PASS**).
>    - `99.85 [pct] * 99.85 [pct]` = `99.7002% >= 99.5%` (**Margin `+0.2002%`, PASS**).

---

## 8.8 Feature 8 — Day-2 Change Intelligence: 10-Bucket Diff, Blast Radius & What-If Change Lab
*Modules: [`validation/semantic_diff.py`](validation/semantic_diff.py), [`validation/blast_radius.py`](validation/blast_radius.py), [`service/studio_ops.py`](service/studio_ops.py)*

> **Why We Built This Feature**
>
> Standard `git diff` drowns reviewers in whitespace noise, silent requirement drift invalidates approved blueprints, and engineering teams need to know the exact budget and recertification test cost of an **Engineering Change Request (ECR)** *before* editing their Cameo model.

> **Technical Mechanism Under the Hood**
>
> - **10-Bucket Abstract Syntax Tree Comparator:** Diffs two parsed models across 10 semantic categories (Parts, Ports/Conjugation, Connections, Flows, Constraints, Requirements, Satisfy, Verify, States/Actions, Allocations/Derivations) in plain English.
> - **Transitive Breadth-First Search (BFS) Blast Radius:** Walks the AST dependency graph (`derive → trace → satisfy → allocate → refine → flow → verify`) starting from changed requirements to enumerate every impacted child spec, hardware unit, wire, and exact verification test case.
> - **Isolated What-If Simulator:** Mutates an in-memory copy of the model/CSV (never touching disk or Cameo), running word diffs, proposed margin recalculations, `MH-12` Suspect Link hash checks, or simulated switch failures (`ACS_B`).

> **Worked Technical Example (Tightening Pilot 3 `L2-CCS-005` From `145 ms` to `40 ms`)**
>
> - **Action:** In Studio **Audit & ECR → What-If ECR & SPOF Lab**, pick `L2-CCS-005`, click **Preset: Tighten to 40 ms**, and click **Simulate ECR Impact**.
> - **Result (< 1 Second):**
>   1. **Word Diff:** `...transport latency <= ` ~~`145 ms`~~ **`40 ms`**
>   2. **Proposed Margin (`MH-10`):** Actual `55 ms` vs. Proposed `40 ms` → **`-15 ms (BUDGET EXCEEDED)`**.
>   3. **Suspect Link (`MH-12`):** Hash mismatch immediately flags **`SUSPECT LINK`** on `L2-CCS-005`.
>   4. **Blast Radius:** Walks `L2-CCS-005 → L3-CCS-006, L3-CCS-007` → **6 impacted hardware boxes** → **3 exact laboratory tests to re-run** (`VerifyL2Ccs005`, `VerifyL3Ccs006`, `VerifyL3Ccs007`) — **43 total impacted elements**!

---

## 8.9 Feature 9 — Framed 3-Tier Cameo Studio Interface, Live Diagrams & Model Context Protocol Push
*Modules: `frontend/src/`, [`validation/svg_views.py`](validation/svg_views.py), [`validation/reports.py`](validation/reports.py), [`integrations/cameo_mcp_push.py`](integrations/cameo_mcp_push.py)*

> **Why We Built This Feature**
>
> Engineers need an intuitive visual workbench—not raw terminal logs or bloated business-dashboard cards—where every diagram is rendered live from the parsed model (so visuals never drift from code), plus an automated, non-destructive bridge into CATIA Magic / Cameo.

> **Technical Mechanism Under the Hood**
>
> - **3-Tier Framed Web Workbench:** React 19 + TypeScript application served locally by Python's standard HTTP server (`service/api.py`, `10 MB` payload guard), featuring `7px` structural gutters, Light & Obsidian Dark themes, `Ctrl+K` Quick Jump, and dedented SysML v2 code highlighting.
> - **Pure-Python Cameo Diagrams (`svg_views.py`):** Generates valid XML vector diagrams directly from the parsed model with chamfered OMG SysML pentagon headers, live hardware attribute compartments, de-overlapped connectors, `>20`-part scoping, and `data-element-id` click hooks.
> - **Model Context Protocol (`MCP`) Bridge (`cameo_mcp_push.py`):** Pure-Python JSON-RPC 2.0 Streamable HTTP client discovering live Cameo MCP tools (`tools/list`), enforcing Layer 4 validation first, saving dry-run plans, and supporting both SysML v2 and SysML v1 Cameo insertion (`run_cameo_mcp_workflow.ps1`).

> **Worked Technical Example (Live Click-to-Inspect & Dry-Run Cameo Push)**
>
> - **Studio UI:** Clicking `gpmFlight : GpmFlight` inside the Internal Block Diagram resolves `data-element-id="gpmFlight"`, synchronizes the Model Explorer highlight, fills the 2-column `Property / Value` sheet (`30 ms`, `6 kg`, `55 W`), lists all 7 ports in `Trace (15)`, and shows clean dedented SysML v2 code.
> - **Cameo Push:** Running `.\integrations\run_cameo_mcp_workflow.ps1 -SysmlFile Pilot3_ModularAvionics_CCS_bundled.sysml -OfflinePlan` passes `14/14` strict checks and saves a full push plan (`9` requirements, `13` parts, `15` flows, `9` verification cases) ready for `-Execute`.

---

# Chapter 9: Lesson 9 — Complete Walkthrough of All 4 Built-In Practice Projects

> **What You'll Learn in Lesson 9**
>
> The story, exact numbers, and learning objective behind each of the 4 ready-to-open projects in ModelHarness Studio (accessible anytime via Row 2's **`Model:`** dropdown).

## Project 1: Flight Alert (`FMC → CAS`) — *Best Starter Project*
- **Governance Pack:** `ears_incose_default` | **Verdict:** `PASS 12/12` | **Requirements:** 2 (`SYS-ALERT-001`, `REQ-FMC-001`)
- **What It Teaches:** Preserving a compound requirement (`SensorFailure` state + `FailureAlert` flow + `200 ms` timing limit stay linked), exact `AlertPort → ~AlertPort` conjugation, dual `DAL-A` switches (`ACS_A` & `ACS_B`), and additive latency math: `40 + 50 + 60 = 150 ms <= 200 ms` (**Margin `+50 ms`**).

## Project 2: ARINC 664 IMA Platform — *Multi-Requirement Merging & Smart Minor-Link Exemption*
- **Governance Pack:** `ears_incose_default` | **Verdict:** `PASS 12/12` | **Requirements:** 7 (`SYS-IMA-001` + `REQ-IMA-001`..`006`)
- **What It Teaches:** Merges 7 interconnected requirements sharing `RDC`, `GPM`, `ACS_A`, and `ACS_B` with zero duplicate boxes, enforces boundary-port entry for external `AirDataSensor`, and proves **`REQ-IMA-006` (minor `DAL-D` single-switch `MaintenanceLog`) passes `MH-09` with zero false alarms** while critical `DAL-A` links strictly enforce dual switches.

## Project 3: Common Core Avionics (8 LRUs) ★ — *Flagship Full-Scale Benchmark*
- **Governance Pack:** `structured_slot_profile` | **Verdict:** `PASS 14/14` | **Elements:** `225` semantic (`338` bundled) `< 500` Cameo Community cap | **Traceability:** `100% / 100%`

| Req ID | Tier | Parent | Category | Safety Level | Summary | Live Physical Budget Result |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- |
| **`L1-CCS-001`** | Level 1 System | *(Root)* | Functional/Perf | DAL-A | Whole `CommonCoreSystem` distributes critical telemetry `<= 150 ms` | Parent envelope (`150 ms`) |
| **`L1-CCS-002`** | Level 1 System | *(Root)* | Suitability | DAL-A | Dispatch availability `>= 99.5%` | `99.85% × 99.85% = 99.70% >= 99.5%` (**+0.20% PASS**) |
| **`L2-CCS-003`** | Level 2 Prime | `L1-CCS-001` | Design | DAL-A | `CCR_Cabinet` houses `GPM_Flight`, `<= 28 kg`, `<= 180 W` | `22 <= 28 kg` (**+6 kg**); `130 <= 180 W` (**+50 W**) |
| **`L2-CCS-004`** | Level 2 Prime | `L1-CCS-001` | Functional/Perf | DAL-A | External `AirDataSensor` → `RDC_AirData` boundary acquire `<= 20 ms` | `15 <= 20 ms` (**+5 ms PASS**) |
| **`L2-CCS-005`** | Level 2 Prime | `L1-CCS-001` | Functional/Perf | DAL-A | `RDC_AirData` → `GPM_Flight` dual switches (`ACS_A`/`ACS_B`) `<= 145 ms` | `55 <= 145 ms` (**+90 ms PASS**) |
| **`L3-CCS-006`** | Level 3 Subsys | `L2-CCS-005` | Functional/Perf | DAL-A | `GPM_Flight` → `FCM_Primary` via `ACS_A` & `ARS_Fwd` `<= 70 ms` | `67 <= 70 ms` (**+3 ms TIGHT!**) |
| **`L3-CCS-007`** | Level 3 Subsys | `L2-CCS-005` | Functional/Perf | DAL-A | `GPM_Flight` → `GDU_Primary` crew alert via `ACS_A` & `ACS_B` `<= 75 ms` | `70 <= 75 ms` (**+5 ms TIGHT!**) |
| **`L3-CCS-008`** | Level 3 Subsys | `L2-CCS-003` | Environmental | DAL-B | `RDC_AirData` cold-soak `<= -55 degC` for `>= 2 h` | `-60 <= -55 degC` (**+5 degC PASS**, Kelvin verified) |
| **`L3-CCS-009`** | Level 3 Subsys | `L1-CCS-002` | Functional/Perf | DAL-D | `GPM_Flight` → `NMS_Server` health log via single `ACS_A` `<= 500 ms` | `80 <= 500 ms` (**+420 ms PASS**, DAL-D exempt) |

## Project 4: Incoming Draft Specs (Quarantine Demo)
- **File:** `tests/inputs/demo_mixed_reqs.csv` (7 rows: **5 Cleared, 2 Blocked at Layer 0**)
- **`REQ-BAD-001`:** *"respond **quickly** and **safely**"* → Blocked for subjective vague words & missing thresholds.
- **`REQ-BAD-002`:** *"should **minimize** latency **efficiently** and **adequately**"* (missing safety level, invalid `Review` method, missing owner, missing `shall`) → Blocked with guided inline fixes!

---

# Chapter 10: Lesson 10 — Codebase Map, 9-Stage Process, Private Prompts & CATIA Magic Automation

> **What You'll Learn in Lesson 10**
>
> How the entire repository is organized, every command-line tool (`cli.py`), the complete **9-Stage End-to-End Systems Engineering Process**, how to connect to **CATIA Magic / Cameo** via file import or **Model Context Protocol (MCP)** (`run_cameo_mcp_workflow.ps1`), and **3 copy-paste Artificial Intelligence prompts** for safely converting and pushing your own private/confidential requirements!

## 10.1 Software Architecture & Codebase Map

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

| Folder / File | Plain-English Purpose |
| :--- | :--- |
| **`frontend/`** | Upgraded 3-tier framed **ModelHarness Studio** web interface (React 19 + TypeScript + `CommandPalette` + `ExplorerDock` + `ElementInspector` + `DiagramsTab` + `SysmlCodeViewer`). Built static bundle in `dist/` runs directly from `cli.py serve`. |
| **`service/`** | Local web backend (`api.py` stdlib server with `10 MB` DoS cap; `studio_ops.py` AST snapshots, What-If simulator, report downloads, folder watcher). |
| **`core/`** | 100% deterministic compiler core (`schemas.py`, `pack_loader.py`, `assembler.py`, `baseline_merger.py`, `emitter.py`, `parser_adapter.py` wrapping Open-MBEE `sysml-sdk 0.3.1`). |
| **`pipeline/`** | Layer 0 quality screening & ReqIF loader, Layer 1 3-Store RAG + SQLite cache + dual-provider AI adapter + firewall, Gate 1 review tables, Layer 2 YAML → Rust `zen-engine` Decision Tables. |
| **`validation/`** | Rules `MH-01`–`MH-14` (`rules.py`), 10-bucket diff (`semantic_diff.py`), BFS Blast Radius (`blast_radius.py`), 4-sheet Excel/HTML reports (`reports.py`), and Cameo SVGs (`svg_views.py`). |
| **`packs/` & `libraries/`** | YAML Governance Packs (`ears_incose_default/`, `structured_slot_profile/`) and reusable SysML v2 base libraries (`AvionicsLibrary.sysml`, `TraceabilityLibrary.sysml`, `ConceptProfileLibrary.sysml`). |
| **`integrations/` & `cli.py`** | Cameo Model Context Protocol push bridge (`cameo_mcp_push.py`), turnkey PowerShell runner (`run_cameo_mcp_workflow.ps1`), and unified command-line tool (`cli.py`). |

## 10.2 The Complete 9-Stage Systems Engineering Lifecycle Process
ModelHarness is **100% generic and runs completely offline**—ideal for confidential or private company projects:

| Stage | Milestone | What Happens | Tool / Action | Exit Criteria |
| :---: | :--- | :--- | :--- | :--- |
| **0** | **Allocation** | Engineers derive subsystem & interface specs from customer needs. | Human SE Review | Derived specs with owners & numbers. |
| **1** | **Spec Prep** | Convert confidential docs into ModelHarness CSV + optional custom `glossary.yaml` using your private/local AI. | **Prompt #1** *(Section 10.4)* | All `[NEEDS_SME_INPUT]` resolved by SME. |
| **2** | **Layer 0 (SRR)** | Pure-Python quality screening (`shall`, EARS, vague words, verification methods). | `cli.py screen` or Studio **Specs** | **0 Quarantined rows.** |
| **3** | **Layer 1 (AI)** | Bounded extraction via 3-Store RAG → strict JSON (`IntentBundle`). Never writes `.sysml`. | Studio **Specs → Extract** | Grounded JSON + grounding check. |
| **4** | **Gate 1 (PDR)** | Human reviews 4 spreadsheets, documents edits, and seals `SHA-256`. | Studio **Allocate → Approve** | Immutable `SignedBaseline`. |
| **5** | **Layers 2–5 (CDR)** | Deterministic YAML/Rust Decision Tables → Assembler → canonical `.sysml` + Excel/HTML. | `cli.py compile --bundle --reports` | **10/10 identical** `.sysml` build. |
| **6** | **Layer 4 (SVR)** | Real `sysml-sdk` parse + Deep Reference Walker + Rules `MH-01`–`MH-14`. | `cli.py check --profile strict` | **0 Blocking Errors (`PASS`).** |
| **7** | **Cameo Push** | Insert into an isolated Cameo package via MCP script or `.sysml` file import. | `run_cameo_mcp_workflow.ps1` / **Prompt #2** | Dry-run checked → pushed cleanly. |
| **8** | **Day-2 Ops** | Monitor Cameo exports, test What-If changes, compute diffs/blast radius, lossless merge. | Studio **Audit & ECR** / `cli.py watch` | Suspect Links caught; Cameo intact. |

## 10.3 Connecting to CATIA Magic / Cameo & Turnkey PowerShell Script
- **CATIA Magic Community Edition (`MSOSA 2026x CE`, 500-element cap, plugins disabled):** Create `File > New Project > SysML v2 Project` → import `*_bundled.sysml` via `File > Import From > SysML v2 Textual File...`. Export edits into a folder watched by `cli.py watch`.
- **Standard / Academic / DESE / Commercial Cameo (2024x–2026x) via Open-Source Model Context Protocol (MCP) Plugin:** Compatible with `millserd/Cameo-mcp-full` and `ajhcs/cameo-mcp-bridge` running on `http://127.0.0.1:18740/mcp`. Keep private files in `private_work/` (automatically git-ignored!) and run:
```powershell
# 1. Safe DRY-RUN (Screens CSV -> Audits .sysml -> Discovers Cameo MCP -> Saves Plan JSON)
.\integrations\run_cameo_mcp_workflow.ps1 `
    -ReqsFile .\private_work\my_private_reqs.csv `
    -SysmlFile .\private_work\MySystem_bundled.sysml `
    -Pack ears_incose_default `
    -TargetPackage "PrivateDemo_Imported" `
    -McpUrl "http://127.0.0.1:18740/mcp" -Mode auto

# 2. LIVE PUSH into your open Cameo project (add -Execute after verifying the dry-run plan)
.\integrations\run_cameo_mcp_workflow.ps1 `
    -ReqsFile .\private_work\my_private_reqs.csv `
    -SysmlFile .\private_work\MySystem_bundled.sysml `
    -Pack ears_incose_default `
    -TargetPackage "PrivateDemo_Imported" `
    -McpUrl "http://127.0.0.1:18740/mcp" -Mode auto -Execute
```

## 10.4 Copy-Paste AI Prompts for Private Requirements & Cameo MCP Automation
*(Full unabridged prompt pack is also saved in [`docs/PRIVATE_SE_AND_CAMEO_MCP_PROMPTS.md`](docs/PRIVATE_SE_AND_CAMEO_MCP_PROMPTS.md).)*

### Prompt #1 — Convert Private Requirements Into ModelHarness CSV + Custom Glossary (Run Offline/Locally)
```text
You are a Senior Systems Engineer converting derived system/interface requirements for ModelHarness v2.1.
RULES:
1. NEVER invent numbers, hardware, thresholds, or signal names not in the source. If a metric or field is vague/missing, insert `[NEEDS_SME_INPUT: <detail>]` and list it under "SME Clarifications Required".
2. NEVER output SysML v2 code. Output ONLY:
   - Part A: RFC-4180 CSV with exact header:
     req_id,parent_req_id,text,dal,verification_method,owner,category,spec_level,doc_section,rationale_note
   - Part B: Matching `glossary.yaml` defining every `soi`, `internal`, and `external` entity (`canonical_id`, `full_name`, `aliases`, `library_type`, `role`, `default_dal`, `description`).
   - Part C: "SME Clarifications Required" list.
3. Rewrite `text` in strict EARS syntax using mandatory `"shall"`, explicit units (`ms, s, kg, W, degC, K, h, pct, Mbps`), `dal` (`DAL-A..E, QM`), and `verification_method` (`Inspection, Analysis, Demonstration, Test`).

Convert these private requirements:
[PASTE YOUR PRIVATE REQUIREMENTS HERE]
```

### Prompt #2 — Governed AI Agent Prompt for ModelHarness + Cameo MCP Push
```text
You are an SE Automation Agent operating ModelHarness v2.1 with an open CATIA Magic / Cameo project via Model Context Protocol (`http://127.0.0.1:18740/mcp`).
GUARDRAILS:
1. NEVER hand-write raw `.sysml` text—compile deterministically via `cli.py`.
2. NEVER overwrite existing Cameo packages/diagrams—insert ONLY into `<TARGET_PACKAGE>`.
3. STOP immediately if `cli.py screen` quarantines rows or `cli.py check` reports any `MH-01..MH-14` error.

STEPS:
1. Run `.\.venv\Scripts\python.exe cli.py screen "<REQS_CSV>" --pack <PACK>` (confirm 0 quarantined).
2. If compiling from a Gate-1 signed JSON, run `.\.venv\Scripts\python.exe cli.py compile "<SIGNED_JSON>" --out "<OUT_DIR>" --pack <PACK> --projection metadata_tags --bundle --reqs "<REQS_CSV>" --reports`.
3. Run `.\.venv\Scripts\python.exe cli.py check "<BUNDLED_SYSML>" --profile strict --reqs "<REQS_CSV>"` (confirm PASS, 0 errors).
4. Discover live Cameo MCP tools: `.\.venv\Scripts\python.exe cli.py push-cameo --discover --mcp-url http://127.0.0.1:18740/mcp`.
5. Run SAFE DRY-RUN first: `.\.venv\Scripts\python.exe cli.py push-cameo "<BUNDLED_SYSML>" --mcp-url http://127.0.0.1:18740/mcp --target-package "<TARGET_PACKAGE>" --mode auto --profile strict --reqs "<REQS_CSV>" --out-plan "<OUT_DIR>\cameo_mcp_plan.json"`. Show me planned steps before live writes.
6. After approval, re-run with `--execute` and summarize inserted elements, traceability links, and receipt JSON path.
```

### Prompt #3 — Read-Only Post-Push Cameo Verification Prompt
```text
Inspect `<TARGET_PACKAGE>` inside my open CATIA Magic / Cameo project using read-only MCP query tools ONLY (modify nothing):
1. Confirm `Requirements`, `Logical`, `Physical`, and `Verification` sub-packages exist.
2. Report counts of inserted `Requirement`, `Block`, `ProxyPort` (noting `isConjugated = true`), and `testCase` elements.
3. Verify traceability closure (`DeriveReqt`, `Satisfy`, `Verify`) and confirm zero packages outside `<TARGET_PACKAGE>` changed.
```

## 10.5 All Command-Line Commands at a Glance
```powershell
# 1. Start ModelHarness Studio (Web Interface + Local REST API)
.\.venv\Scripts\python.exe cli.py serve --host 127.0.0.1 --port 8091

# 2. Screen requirements (.csv, .xlsx, .reqif, .reqifz) at Layer 0 Quality Gate
.\.venv\Scripts\python.exe cli.py screen tests\inputs\pilot3_ccs_reqs.csv --pack structured_slot_profile --slot-profile strict

# 3. Compile Gate-1 signed baseline into Cameo bundle + 4-sheet Excel + HTML + owner shards
.\.venv\Scripts\python.exe cli.py compile tests\inputs\pilot3_ccs_signed.json --out outputs\pilot3_ccs --pack structured_slot_profile --projection metadata_tags --partition-by owner --bundle --reqs tests\inputs\pilot3_ccs_reqs.csv --reports

# 4. Read-only Day-2 audit + Blast Radius on any Cameo .sysml export
.\.venv\Scripts\python.exe cli.py check outputs\pilot3_ccs\Pilot3_ModularAvionics_CCS_bundled.sysml --profile strict --pack structured_slot_profile --reqs tests\inputs\pilot3_ccs_reqs.csv --blast-radius L2-CCS-005

# 5. Plain-English 10-bucket semantic diff between two model revisions
.\.venv\Scripts\python.exe cli.py diff tests\golden\pilot1_fmc_cas.sysml tests\broken_models\broken_mh03_backwards_conjugation.sysml

# 6. Watch a local CATIA Magic / Cameo export folder read-only
.\.venv\Scripts\python.exe cli.py watch outputs --profile general

# 7. Run the full automated qualification test suite
.\.venv\Scripts\pytest.exe -v -rs
```

---

# Chapter 11: Lesson 11 — The Master Live Demo Playbook (Upgraded Interface)

> **What You'll Learn in Lesson 11**
>
> Ready-to-run **5-Minute Executive** and **15-Minute Deep-Dive** live demo scripts matched click-by-click to every button, mode, and keyboard shortcut in the upgraded 3-Tier Framed ModelHarness Studio interface.

## Version A: The 5-Minute Executive Demo (High Impact, Zero Waiting)
*Pre-open `http://127.0.0.1:8091` in **Light** mode with **Common Core Avionics (8 LRUs) ★** loaded on **Diagrams → IBD Diagram**.*

1. **0:00–0:50 — Instant Visual Hook (`Diagrams → IBD Diagram`):**
   - State the core rule: *"Artificial Intelligence only reads English into structured review tables; it never writes SysML. Everything after human sign-off is 100% deterministic."*
   - Point out the clean 3-tier workbench: `MODEL EXPLORER` top-left, `PROPERTIES INSPECTOR` bottom-left, live Cameo-styled Internal Block Diagram in the center with live hardware attributes (`latency`, `mass`, `power`) inside every box, and `PASS 14/14` in Row 2.
   - **Click directly on `gpmFlight : GpmFlight` inside the diagram** → show `PROPERTIES INSPECTOR` update (`30 ms`, `6 kg`, `55 W`), then click **`Trace (15)`** and **`SysML v2`**!
   - Click **`N² Matrix`** in the canvas header (and toggle **`Dark`** briefly!) to show the framed Obsidian Dark interaction grid.
2. **0:50–1:35 — Lifecycle Gates & Physical Budgets (`Overview`, press `2`):**
   - Show the 4 green review gates, `100% / 100%` bidirectional traceability, `225 / 500` Cameo Community cap, and click the amber **`TIGHT`** `guidanceLoopLatencyBudget` bar (`67 <= 70 ms`, only `+3 ms` margin!).
   - Point to one-click `.sysml`, `Excel`, and `HTML` exports right in Row 2.
3. **1:35–2:30 — Quarantine Firewall (`Specs`, select `Incoming Draft Specs`):**
   - Switch **`Model:`** in Row 2 to **`Incoming Draft Specs (Quarantine Demo)`**.
   - Show `REQ-BAD-001` (*"quickly and safely"*) and `REQ-BAD-002` blocked in red **before Artificial Intelligence ever touches them**, with guided dropdown fixes and **`Fill Valid Example`**.
   - Click **`Preview 3-Store RAG`** to show instant offline grounding citations.
4. **2:30–3:20 — Human Sign-Off & 5/5 Repeatability (`Allocate`, press `4`):**
   - Switch **`Model:`** back to **`Common Core Avionics (8 LRUs) ★`** → press **`4`** (`Allocate`).
   - Show **`SHA-256 Locked`**, editable allocation spreadsheets, dark syntax-highlighted SysML v2, and click **`5x Determinism Proof`** → highlight **5/5 identical digital fingerprints**!
5. **3:20–5:00 — The Showstopper (`Audit & ECR`, press `5`):**
   - Under **`Read-Only 14-Rule Audit`**, audit **`Fault Sample: broken_mh03_backwards_conjugation.sysml`** → Row 2 turns red (`FAIL (2)`), catching plug-to-plug `out → out` wiring with zero regex!
   - Reload **`Common Core Avionics (8 LRUs) ★`**, open **`What-If ECR & SPOF Lab`**, pick **`L2-CCS-005`**, click **`Preset: Tighten to 40 ms`**, and click **`Simulate ECR Impact`** → point to: (1) Red/Green Word Diff, (2) **`BUDGET EXCEEDED (-15 ms)`**, (3) **`43` Impacted Elements & `3` Laboratory Tests to Re-Run**, and (4) **`MH-12` Suspect Link**!
   - *(Optional 15-second grand finale)*: Click **`Simulate Switch Outage`** on `ACS_B` → watch **`MH-09`** catch the Single Point of Failure on critical `DAL-A` links while leaving minor `DAL-D` maintenance traffic exempt!

## Version B: Extended 15-Minute Deep-Dive Demo (For Architects & Review Boards)
Run Version A above, plus these 4 live deep-dives:
1. **Live Notation Projection Switch (1 min):** In Row 2, switch **`Notation:`** from `@metadata_tags` → **`#semantic_dsl`** → press `4` (`Allocate`) to show `#resourceArtifact part ...` emitted from the exact same model and still passing `14/14` rules.
2. **Live Quarantine Repair (2 min):** On `Incoming Draft Specs`, click **`Fill Valid Example`** on both blocked rows → click **`Apply Fixes & Re-Screen`** → watch Quarantine drop from **`2` → `0`**.
3. **Quick Jump & Inspector Docking (1 min):** Press **`Ctrl+K`**, type `rdcAirData`, press `Enter` → press **`]`** to dock `PROPERTIES INSPECTOR` onto the right side, inspecting its `-60 degC` cold-soak survival rating.
4. **Live Local Ollama Extraction & 10-Bucket Diff (3 min):** Switch to `Flight Alert (FMC → CAS)` → `Specs` → click **`Extract Architecture`** to show local Ollama extracting structured JSON + SQLite caching, then run **`Audit & ECR → 10-Bucket AST Diff`** comparing `Pilot 1` vs. `broken_mh03`.

---

# Chapter 12: Lesson 12 — Answers to the 20 Toughest Questions Engineers, Managers & Professors Ask

> **What You'll Learn in Lesson 12**
>
> Battle-tested, concise plain-English answers to the 20 hardest technical and governance questions asked during engineering design reviews, thesis defenses, and executive briefings.

1. **Q: Why not just prompt ChatGPT / Claude / Llama to write `.sysml` directly?**
   *A:* Language models hallucinate syntax, forget `~` port conjugation, invent broken links, and are non-deterministic—making them uncertifiable under aviation standards (DO-178C / ARP4754A). Caging Artificial Intelligence strictly to structured JSON extraction in Layer 1 while keeping Layers 2–5 100% deterministic guarantees repeatability and formal validity.
2. **Q: How do you stop the language model from outputting SysML anyway or inventing component names?**
   *A:* Three defenses: (1) strict JSON Schema decoding at `temperature=0`, (2) hard firewall `RAW_SYSML_LEAK_RE` raising `SysMLBoundaryViolationError`, and (3) deterministic `verify_slot_grounding()` flagging any ungrounded word as `UNGROUNDED_SLOT` for human review.
3. **Q: What proves Layers 2–5 are truly deterministic?**
   *A:* Automated tests (`test_10_of_10_bit_for_bit_determinism_sha256`) plus the live **`5x Determinism Proof`** button in Studio assert 100% identical 64-character `SHA-256` fingerprints on canonical UTF-8 `LF` bytes.
4. **Q: What happens if a requirement is vague or incomplete?**
   *A:* Layer 0 blocks it in the **Quarantine Hold Queue** before Artificial Intelligence ever sees it, lists plain-English remediation hints, and provides guided dropdown fixes in the interface.
5. **Q: What happens if a requirement doesn't match any rule in the YAML Architecture Decision Tables?**
   *A:* Rust `zen-engine` returns `{}` and Layer 2 routes it to `UNMAPPED_PATTERN` Quarantine—it never guesses.
6. **Q: Are you parsing Systems Modeling Language v2 with text-search regular expressions?**
   *A:* Zero regex parsing. Every audit, diff, report, and diagram reads the real typed **Abstract Syntax Tree** built by open-source **Open-MBEE `sysml-sdk 0.3.1`** plus a Stage 2 Deep Reference Walker.
7. **Q: Why do you need a "Stage 2 Deep Reference Walker" if you use a real parser?**
   *A:* Preflight testing showed `sysml-sdk 0.3.1` catches grammar errors immediately on load, but silently tolerates missing/unresolved type names until you actively walk AST pointers (`UnresolvedReference`). Stage 2 walks every relationship so `MH-02` catches 100% of broken links.
8. **Q: Will ModelHarness overwrite our CATIA Magic / Cameo diagrams or manual work?**
   *A:* Never. Audit Mode is 100% read-only, and `--baseline` Day-2 merging preserves unmanaged Cameo packages verbatim across Windows `CRLF` and Linux `LF` files.
9. **Q: What if our team wrote a `.sysml` model by hand in Cameo without `@Provenance` tags?**
   *A:* Run Audit Mode with `--profile general`! It cleanly skips `MH-12` provenance checks while still auditing grammar, deep links, port conjugation, system boundaries, safety redundancy, and scientific unit math.
10. **Q: Does redundancy check `MH-09` throw false alarms on minor non-critical links?**
    *A:* No—redundancy is **safety-level gated**. Catastrophic/Hazardous (`DAL-A`/`B`) flows require parallel switch-disjoint paths (catching series-switch bottlenecks too), while minor (`DAL-C`/`D`/`E`/`QM`) single-switch flows pass cleanly.
11. **Q: How does unit conversion work for temperatures like `-55 degrees Celsius`?**
    *A:* Unlike mass or latency, Celsius-to-Kelvin is **affine** (`Kelvin = Celsius + 273.15`), not simple scaling. `core/parser_adapter.py` handles both linear unit conversions (`ms/s`, `kg/lb`, `W/kW`, `MBps/Mbps`) and affine thermal offsets, plus bilateral ranges and `pct × pct` availability products.
12. **Q: What prevents engineers from sneaking in unrequested "gold-plated" hardware or actions?**
    *A:* Rule `MH-05` checks both **Forward Traceability** (every requirement satisfied) and **Backward Traceability** (every hardware block and action traces back to an approved requirement).
13. **Q: Can this work outside aerospace (satellites, electric vehicles, robotics, medical devices)?**
    *A:* Yes—create a declarative YAML **Governance Pack** under `packs/<domain>/`. Zero-code portability is proven by an automated **Spacecraft Thermal & Electrical Power** pack test.
14. **Q: Can we replace local Ollama with our company's private enterprise AI server?**
    *A:* Yes—set `LLM_PROVIDER=openai_compat`, `LLM_BASE_URL`, and `LLM_API_KEY` in `.env` with zero code changes.
15. **Q: Does ModelHarness run 100% air-gapped with zero internet access?**
    *A:* Yes. Local Ollama + offline `rank-bm25` retrieval + local Python/Rust engine + loopback `127.0.0.1` server require zero internet access.
16. **Q: What if our DOORS or Polarion spreadsheet uses custom column names?**
    *A:* Layer 0 automatically maps standard DOORS/Polarion aliases (`Object Identifier`, `Derived From`, `Safety Level`, `Subsystem`) and natively parses **OMG Requirements Interchange Format (`.reqif` / `.reqifz`)**.
17. **Q: Why does ModelHarness track a 500-element cap?**
    *A:* Free CATIA Magic / MSOSA 2026x Community Edition caps projects at 500 elements. Rule `MH-11` tracks exact element counts (and Logical/Physical hygiene avoids fake duplicate boxes) so models stay importable.
18. **Q: How does `cli.py push-cameo` connect to an open Cameo project?**
    *A:* `integrations/cameo_mcp_push.py` speaks standard **Model Context Protocol (MCP)** JSON-RPC 2.0 Streamable HTTP to open-source Cameo MCP plugins on port `18740`, running Layer 4 validation and a safe dry-run plan before writing anything.
19. **Q: Why build ModelHarness Studio as a local web app instead of a Windows `.exe` installer?**
    *A:* Zero workstation IT install friction, crisp 3-tier framed Light & Dark desktop interface, live interactive Cameo-styled vector diagrams, `Ctrl+K` quick navigation, and one-command local startup (`cli.py serve`).
20. **Q: What happens if someone secretly edits a Gate-1 `SignedBaseline` JSON file after approval?**
    *A:* `SignedBaseline.assert_valid_signature()` recomputes the canonical `SHA-256` fingerprint and immediately rejects the tampered file with `BaselineSignatureError` before Layer 2 runs.
