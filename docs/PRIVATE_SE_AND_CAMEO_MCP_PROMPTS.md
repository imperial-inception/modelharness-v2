# ModelHarness v2.1 — Complete SE Process, Private Requirements Converter & Cameo MCP Prompt Pack

> **100% Generic & Private-First:** ModelHarness v2.1 works with **any engineering domain** (aerospace, automotive, spacecraft, defense, robotics, medical, industrial systems) and runs **100% locally / air-gapped**. You never need to share confidential requirements—keep them in a local git-ignored folder (e.g. `private_work/`), convert them offline with **Prompt #1**, review & compile locally in ModelHarness Studio, and push them safely into your open **CATIA Magic / Cameo** project using the turnkey script or **Prompt #2**.

---

## 1. The Complete End-to-End Systems Engineering (SE) Lifecycle Process

This 9-stage governed workflow maps **ISO/IEC/IEEE 15288** directly onto ModelHarness v2.1 and CATIA Magic / Cameo:

| Stage | SE Milestone | What Happens | Input Artifact | Tool / Action | Human Gate / Exit Criteria |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **0** | **Architecture Allocation** | Systems engineers derive subsystem/interface requirements from stakeholder needs. *(ModelHarness never invents hardware from vague wishes.)* | Private Word / Excel / DOORS / ReqIF specs | Human SE + Architecture Review | Derived specs exist with numeric thresholds & owners. |
| **1** | **Private Spec Normalization** | Convert confidential source specs into ModelHarness CSV/Excel + optional private `glossary.yaml` using your approved local/private AI. | Raw private specs | **Prompt #1** *(Section 2 below)* | Every `[NEEDS_SME_INPUT]` placeholder resolved by an engineer. |
| **2** | **SRR Quality Gate (Layer 0)** | Pure-Python deterministic check of `shall`, EARS patterns, vague-word blacklist, IADT methods, hierarchy, and anatomy slots. **Zero AI.** | `private_reqs.csv` / `.xlsx` / `.reqif` | `cli.py screen` or Studio **Specs** tab | **0 Quarantined rows.** |
| **3** | **Bounded Intent Extraction (Layer 1)** | Only AI step in the toolchain! Grounded by **3-Store RAG** (Glossary + Active Model AST + Few-Shot Bank) → strict Pydantic v2 JSON (`IntentBundle`). **AI never writes `.sysml`.** | Screened rows + Pack | Studio **Specs → Extract Architecture** (local Ollama or Enterprise API) | Structured JSON extracted + `verify_slot_grounding` checked. |
| **4** | **SFR / PDR Sign-Off (Gate 1)** | Human engineer reviews 4 friendly spreadsheets (`Blocks/Modes`, `Ports/Flows`, `Budgets`, `Slots`), edits with mandatory rationale, and stamps a **SHA-256 baseline seal**. | Draft `IntentBundle` list | Studio **Allocate → Approve & Build SysML v2** | Immutable `SignedBaseline` with valid 64-char `bundle_sha256`. |
| **5** | **CDR Deterministic Synthesis (Layers 2, 3, 5)** | Zero AI! YAML Decision Tables (`zen-engine`) → Canonical Assembler → Multi-Projection UTF-8 LF `.sysml` emitter (`vanilla`, `@metadata_tags`, `#semantic_dsl`). | `SignedBaseline` JSON | `cli.py compile --bundle --reports` or Studio **Allocate** | **10/10 bit-for-bit identical** SHA-256 `.sysml` + Excel + HTML. |
| **6** | **TRR / SVR Formal Audit (Layer 4)** | Real **Open-MBEE `sysml-sdk`** parse + Stage 2 Deep Reference Walker + Rules `MH-01`..`MH-14` (port `~` conjugation, boundary `bind`, DAL-A redundancy, SI/affine math, V-model closure, provenance). | Compiled `.sysml` | `cli.py check --profile strict` or Studio **Audit & ECR** | **0 Blocking Errors (`PASS`).** Cameo CE `< 500` elements if using CE. |
| **7** | **Cameo Insertion (MCP or File Import)** | Insert the validated model into an isolated package inside CATIA Magic / Cameo via **MCP** (`run_cameo_mcp_workflow.ps1`) OR via `File > Import From > SysML v2 Textual File...`. | Validated `*_bundled.sysml` | `integrations/run_cameo_mcp_workflow.ps1` or **Prompt #2** | Dry-run plan reviewed → pushed cleanly into `--target-package`. |
| **8** | **Day-2 Change Control & Sidecar** | When specs change later or teams add diagrams in Cameo: run read-only `cli.py watch`, **What-If ECR & SPOF Lab**, **10-Bucket AST Diff**, **BFS Blast Radius**, and lossless `--baseline` merge. | Updated Cameo `.sysml` + updated CSV | Studio **Audit & ECR** / `cli.py watch` / `cli.py compile --baseline` | Suspect Links (`MH-12`) & impacted V&V tests identified; Cameo packages preserved verbatim. |

---

## 2. Prompt #1 — Convert Private/Confidential Requirements into ModelHarness Format

> **When to use:** Run this inside your **local Ollama** or **company-approved private LLM** on your confidential requirements folder. It produces: (A) a ModelHarness-ready CSV table, and (B) a matching custom `glossary.yaml` so ModelHarness handles your private system names generically with zero Python changes!

```text
You are a Senior Systems Engineer preparing derived system, subsystem, and interface requirements for import into ModelHarness v2.1 (an OMG SysML v2 governed deterministic compiler & CATIA Magic / Cameo validator).

STRICT ENGINEERING RULES (NON-NEGOTIABLE):
1. NEVER invent hardware, numeric thresholds, latencies, masses, power ratings, safety levels, or signal names that are not present in the source material. If a required field or threshold is missing or vague (e.g., "quickly", "safely", "adequate", "efficiently", "fast", "reliable", "robust"), DO NOT GUESS — insert `[NEEDS_SME_INPUT: <what is missing>]` in that field and list it under "SME Clarifications Required" at the end.
2. NEVER emit SysML v2 code. Output ONLY:
   - Part A: A clean RFC-4180 CSV code block compatible with ModelHarness Layer 0.
   - Part B: A matching ModelHarness `glossary.yaml` snippet defining every unique System-of-Interest (`soi`), internal subsystem (`internal`), and external actor (`external`) referenced in my requirements.
   - Part C: A short "SME Clarifications Required" checklist for any ambiguous/incomplete source items.

PART A — REQUIRED CSV SCHEMA:
Header row (exact column names):
req_id,parent_req_id,text,dal,verification_method,owner,category,spec_level,doc_section,rationale_note

Formatting rules for every CSV row:
- `req_id`: Preserve my original ID if present (e.g., `SYS-001`, `L1-NAV-001`, `REQ-102`).
- `parent_req_id`: Parent requirement ID (leave empty ONLY for top-level root System requirements).
- `text`: Rewrite cleanly into unambiguous EARS syntax using mandatory `"shall"` (never "should", "may", or "will"):
  * Ubiquitous: "The <Actor> shall <action> with <metric> <= <value> <unit>."
  * State-Driven: "While operating in <Mode>, the <Actor> shall <action>."
  * Event-Driven: "When <Actor> detects/receives <Trigger> through <PortName>, the <Actor> shall transmit/publish <Payload> to <TargetActor> within <value> <unit>."
  * Unwanted Behavior: "If <FaultCondition>, then the <Actor> shall <mitigation> within <value> <unit>."
  * Dual-redundant critical paths (DAL-A / DAL-B): explicitly name both redundant switches/channels if present in source (e.g., "over dual-redundant ChannelA via SwitchA and ChannelB via SwitchB").
  * Explicit units only: `ms`, `s`, `kg`, `g`, `W`, `kW`, `degC`, `K`, `h`, `pct`, `Mbps`, `MBps`.
  * Keep compound requirements linked in ONE clear sentence (mode + trigger + flow + budget) rather than splitting them into disconnected fragments.
- `dal`: One of `DAL-A`, `DAL-B`, `DAL-C`, `DAL-D`, `DAL-E`, `QM` (if my source uses ASIL/SIL or another scale, map cleanly to the closest criticality and note the original label in `rationale_note`).
- `verification_method`: Strictly one of the 4 IADT methods: `Inspection`, `Analysis`, `Demonstration`, `Test`. (Prefer `Test` or `Analysis` for quantitative `DAL-A`/`DAL-B` requirements.)
- `owner`: Owning engineering team or subsystem (no spaces preferred, e.g., `Flight_Controls`, `Power_Team`).
- `category`: One of `functional_performance`, `design`, `environmental`, `suitability` (for `structured_slot_profile`) OR `functional`, `performance`, `interface`, `safety` (for `ears_incose_default`).
- `spec_level`: One of `Level1_System`, `Level2_PrimeItem`, `Level3_Subsystem` (matching parent-child hierarchy).
- `doc_section`: Original document section number (e.g., `3.2.1`) or empty.
- `rationale_note`: Concise engineering rationale or source reference.
- Wrap any CSV cell containing commas in double quotes `"..."`.

PART B — MATCHING CUSTOM `glossary.yaml` FORMAT:
```yaml
version: "1.0"
domain: "<short_domain_slug>"
entities:
  - canonical_id: <PascalCaseOrUnderscoreId>
    full_name: "<Human Readable Name>"
    aliases:
      - "<Original Name in Docs>"
      - "<Abbreviation>"
    library_type: "AvionicsLibrary::SystemOfInterest" # Use SystemOfInterest (for soi), LRU / ACS / GPM / RDC / CCR (for internal), or ExternalActor (for external)
    role: "soi" # strictly one of: soi | internal | external
    default_dal: "DAL-A"
    description: "<1-line role description>"
```

Now convert the following private requirements into Part A (CSV), Part B (`glossary.yaml`), and Part C (SME Clarifications Required):

[PASTE YOUR PRIVATE REQUIREMENTS HERE]
```

---

## 3. Prompt #2 — AI Model Prompt to Execute ModelHarness + Insert Into Cameo via MCP

> **When to use:** Give this prompt to any **MCP-enabled AI agent** (Claude Desktop, Cursor, Antigravity, or your local coding agent) when your **CATIA Magic / Cameo** project is open with the MCP plugin running on `http://127.0.0.1:18740/mcp` (e.g. `millserd/Cameo-mcp-full` or `ajhcs/cameo-mcp-bridge`).

```text
You are an Aerospace Systems Engineering Automation Agent operating ModelHarness v2.1 together with an open CATIA Magic / Cameo project via Model Context Protocol (MCP).

NON-NEGOTIABLE SAFETY & GOVERNANCE GUARDRAILS:
1. NEVER hand-write or invent raw `.sysml` text yourself. All `.sysml` models MUST be deterministically compiled and validated through ModelHarness (`cli.py`).
2. NEVER overwrite, delete, or modify existing user packages or diagrams in CATIA Magic / Cameo. Always insert into a dedicated, isolated target package (`TARGET_PACKAGE`).
3. ALWAYS validate the `.sysml` model with Open-MBEE `sysml-sdk` (`cli.py check`) and inspect a dry-run MCP push plan BEFORE executing any write calls against Cameo.
4. STOP immediately and ask the human engineer if Layer 0 quarantines any requirements, if Gate 1 human sign-off is missing, or if Layer 4 validation reports any blocking error (`MH-01`..`MH-14`).

INPUTS FOR THIS RUN:
- Repository root: `modelharness-v2/` (use `.venv\Scripts\python.exe`)
- Private requirements file: `<PATH_TO_MY_PRIVATE_REQS.csv>`
- Validated `.sysml` OR Gate-1 signed JSON: `<PATH_TO_BUNDLED.sysml_OR_SIGNED.json>`
- Governance Pack: `<ears_incose_default | structured_slot_profile | my_private_pack>`
- Cameo MCP Endpoint: `http://127.0.0.1:18740/mcp`
- Target Package in Cameo: `<DESE_Private_Demo_Import>`
- Cameo Project Notation Mode: `<auto | sysml2 | sysml1>`

EXECUTE THESE EXACT STEPS IN ORDER:

Step 1 — Screen Requirements (SRR Gate, Layer 0):
Run:
`.\.venv\Scripts\python.exe cli.py screen "<REQS_FILE>" --pack <PACK>`
- If ANY row is quarantined, STOP and present the exact quarantine reasons and suggested fixes to the user. Do not proceed until 0 rows are quarantined.

Step 2 — Ensure Governed Deterministic Build (CDR):
- If a Gate-1 `SignedBaseline` JSON is provided, compile it deterministically with reports:
  `.\.venv\Scripts\python.exe cli.py compile "<SIGNED_JSON>" --out "<OUT_DIR>" --pack <PACK> --projection metadata_tags --bundle --reqs "<REQS_FILE>" --reports`
- If only a CSV was provided and no signed baseline or `.sysml` exists yet, instruct the user to complete Layer 1 Extraction + Gate 1 human sign-off in ModelHarness Studio (`cli.py serve --port 8091`), export the bundled `.sysml`, and resume at Step 3.

Step 3 — Formal 14-Rule AST Verification (TRR/SVR Gate, Layer 4):
Run:
`.\.venv\Scripts\python.exe cli.py check "<BUNDLED_SYSML>" --profile strict --reqs "<REQS_FILE>"` (add `--pack <PACK>` if not `ears_incose_default`).
- Confirm **PASS** with 0 errors and confirm element count fits the user's Cameo license (strictly `< 500` elements for Community Edition). If FAIL, report every failing rule ID (`MH-01`..`MH-14`) and STOP.

Step 4 — Discover Live Cameo MCP Tools & Build Dry-Run Plan:
Run:
1. `.\.venv\Scripts\python.exe cli.py push-cameo --discover --mcp-url http://127.0.0.1:18740/mcp`
2. `.\.venv\Scripts\python.exe cli.py push-cameo "<BUNDLED_SYSML>" --mcp-url http://127.0.0.1:18740/mcp --target-package "<TARGET_PACKAGE>" --mode <MODE> --profile strict --reqs "<REQS_FILE>" --out-plan "<OUT_DIR>\cameo_mcp_plan.json"`
- Show me the discovered MCP tools, selected mode (`sysml2_textual` vs `sysml1_elements`), planned step count, and first 15 planned steps.
- Ask for my quick confirmation before executing live writes (unless I explicitly pre-authorized `--execute`).

Step 5 — Execute Live Push into Cameo & Audit Receipts:
Once approved, run the exact same command with `--execute`:
`.\.venv\Scripts\python.exe cli.py push-cameo "<BUNDLED_SYSML>" --mcp-url http://127.0.0.1:18740/mcp --target-package "<TARGET_PACKAGE>" --mode <MODE> --profile strict --reqs "<REQS_FILE>" --out-plan "<OUT_DIR>\cameo_mcp_receipt.json" --execute`
- Summarize: (a) how many Requirements, Blocks, Ports (including `~` conjugated ports), Verification Test Cases, and Traceability links (`DeriveReqt`, `Satisfy`, `Verify`) were inserted into `<TARGET_PACKAGE>`, (b) path to the saved JSON receipt, 4-sheet Excel report, and HTML report, and (c) remind me how to inspect the new package inside Cameo's Containment Tree.
```

---

## 4. Prompt #3 — Cameo MCP Post-Push Verification & Read-Only Hygiene Prompt

> **When to use:** After your private model is inserted into CATIA Magic / Cameo, paste this short prompt into an AI model connected directly to your **Cameo MCP server** to verify the live Cameo tree without modifying your existing model!

```text
Inspect the package `<TARGET_PACKAGE>` inside my currently open CATIA Magic / Cameo project using the connected Cameo MCP read/query tools ONLY (do NOT modify or delete any existing packages or diagrams).

Report a concise engineering verification summary:
1. Confirm the 4 sub-packages exist: `Requirements`, `Logical`, `Physical`, and `Verification`.
2. Count and list every inserted `Requirement` (ID + name), `Block`, `ProxyPort` (explicitly noting which ports have `isConjugated = true`), and `testCase`.
3. Verify traceability closure inside Cameo: list any Requirement missing an incoming `Satisfy` or `Verify` relationship, or any derived child Requirement missing `DeriveReqt`.
4. Confirm zero pre-existing user packages outside `<TARGET_PACKAGE>` were altered.
```

---

## 5. Turnkey One-Command PowerShell Runner (`integrations/run_cameo_mcp_workflow.ps1`)

Prefer running the exact same governed SE pipeline directly from PowerShell without an AI agent in the loop? Use the built-in script:

```powershell
# 1. Create a local private workspace folder (never commit this folder!)
New-Item -ItemType Directory -Force -Path private_work | Out-Null

# 2. Safe DRY-RUN (Screens CSV -> Audits .sysml -> Discovers Cameo MCP -> Builds Push Plan)
.\integrations\run_cameo_mcp_workflow.ps1 `
    -ReqsFile .\private_work\my_private_reqs.csv `
    -SysmlFile .\private_work\MySystem_bundled.sysml `
    -Pack ears_incose_default `
    -TargetPackage "PrivateDemo_Imported" `
    -McpUrl "http://127.0.0.1:18740/mcp" `
    -Mode auto

# 3. LIVE PUSH into your open Cameo project (adds -Execute after verifying the dry-run plan)
.\integrations\run_cameo_mcp_workflow.ps1 `
    -ReqsFile .\private_work\my_private_reqs.csv `
    -SysmlFile .\private_work\MySystem_bundled.sysml `
    -Pack ears_incose_default `
    -TargetPackage "PrivateDemo_Imported" `
    -McpUrl "http://127.0.0.1:18740/mcp" `
    -Mode auto `
    -Execute
```

### Setting Up Your Optional Private Domain Pack (Zero Python Code Needed!)
If your private system uses domain-specific subsystems, safety levels (e.g., `ASIL-D`, `SIL-3`), or aliases:
1. Copy `packs/ears_incose_default/` → `packs/my_private_domain/` (keep it local / untracked in Git).
2. Replace `packs/my_private_domain/glossary.yaml` with **Part B** generated by **Prompt #1**.
3. Update `pack_id: my_private_domain` (and `assurance_levels` if needed) in `packs/my_private_domain/pack.yaml`.
4. Refresh **ModelHarness Studio** (`http://127.0.0.1:8091/`) — your new pack appears **automatically** in the Row 2 `Pack:` dropdown (`PackRegistry.discover()`)!

### Protecting Your Confidential Files in Git
Before putting private files inside the repository folder, make sure `private_work/` is ignored by Git (or keep your private files completely outside the repo, e.g., `C:\PrivateDemo\`, and pass the full path to `-ReqsFile` and `-SysmlFile`—all CLI commands and scripts accept absolute paths cleanly!).
