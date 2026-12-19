<#
.SYNOPSIS
    ModelHarness v2.1 — Turnkey End-to-End SE Pipeline & CATIA Magic / Cameo MCP Push Runner.

.DESCRIPTION
    Executes the governed Systems Engineering workflow locally (zero cloud upload):
      Stage 1 (SRR):       Screen requirements (.csv / .xlsx / .reqif / .reqifz) via Layer 0 Quality Gate.
      Stage 2 (CDR):       Compile Gate-1 signed JSON into canonical SysML v2 + 4-sheet Excel + HTML (optional if -SysmlFile supplied).
      Stage 3 (TRR/SVR):   Audit .sysml via Open-MBEE sysml-sdk (MH-01..MH-14) before touching Cameo.
      Stage 4 (Discover):  Query running Cameo MCP server (`tools/list`) to confirm connectivity.
      Stage 5 (MCP Push):  Generate safe dry-run plan (default) or execute live insertion into `-TargetPackage` when `-Execute` is passed.

.EXAMPLE
    # 1. Dry-run push of an already compiled .sysml model (e.g., from ModelHarness Studio) into Cameo:
    .\integrations\run_cameo_mcp_workflow.ps1 -SysmlFile .\private_work\MySystem_bundled.sysml -ReqsFile .\private_work\my_reqs.csv -TargetPackage "MyPrivateDemo_Imported"

.EXAMPLE
    # 2. Full compile + audit + LIVE push from a Gate-1 signed JSON baseline into an open Cameo project:
    .\integrations\run_cameo_mcp_workflow.ps1 -ReqsFile .\private_work\my_reqs.csv -SignedJson .\private_work\my_signed.json -OutDir .\private_work\out -Pack ears_incose_default -TargetPackage "MyPrivateDemo_Imported" -Mode auto -Execute

.EXAMPLE
    # 3. Built-in Pilot 3 dry-run offline plan (works even before Cameo MCP plugin is started):
    .\integrations\run_cameo_mcp_workflow.ps1 -SysmlFile .\outputs\pilot3_ccs\Pilot3_ModularAvionics_CCS_bundled.sysml -ReqsFile .\tests\inputs\pilot3_ccs_reqs.csv -Pack structured_slot_profile -OfflinePlan
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$ReqsFile = "",

    [Parameter(Mandatory = $false)]
    [string]$SignedJson = "",

    [Parameter(Mandatory = $false)]
    [string]$SysmlFile = "",

    [Parameter(Mandatory = $false)]
    [string]$OutDir = "outputs\cameo_workflow",

    [Parameter(Mandatory = $false)]
    [string]$Pack = "ears_incose_default",

    [Parameter(Mandatory = $false)]
    [ValidateSet("vanilla", "metadata_tags", "semantic_dsl")]
    [string]$Projection = "metadata_tags",

    [Parameter(Mandatory = $false)]
    [ValidateSet("standard", "strict")]
    [string]$SlotProfile = "standard",

    [Parameter(Mandatory = $false)]
    [ValidateSet("general", "strict")]
    [string]$AuditProfile = "strict",

    [Parameter(Mandatory = $false)]
    [string]$McpUrl = "http://127.0.0.1:18740/mcp",

    [Parameter(Mandatory = $false)]
    [string]$Token = "",

    [Parameter(Mandatory = $false)]
    [string]$TargetPackage = "ModelHarness_Imported_Baseline",

    [Parameter(Mandatory = $false)]
    [ValidateSet("auto", "sysml2", "sysml1")]
    [string]$Mode = "auto",

    [Parameter(Mandatory = $false)]
    [string]$ToolOverride = "",

    [switch]$OfflinePlan,
    [switch]$Execute,
    [switch]$SkipDiscover
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$CliPy = Join-Path $RepoRoot "cli.py"

if (-not (Test-Path $PythonExe)) {
    throw "Project virtualenv Python not found at '$PythonExe'. Activate or create .venv first."
}

function Invoke-Step {
    param(
        [string]$Title,
        [string[]]$CmdArgs
    )
    Write-Host "`n======================================================================" -ForegroundColor Cyan
    Write-Host " $Title" -ForegroundColor Cyan
    Write-Host "======================================================================" -ForegroundColor Cyan
    Write-Host "Command: $PythonExe $($CmdArgs -join ' ')" -ForegroundColor DarkGray
    & $PythonExe @CmdArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Step failed with exit code ${LASTEXITCODE}: $Title"
    }
}

Push-Location $RepoRoot
try {
    New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

    # STAGE 1: SRR Quality Screening Gate (Layer 0, Zero AI)
    if ($ReqsFile) {
        if (-not (Test-Path $ReqsFile)) {
            throw "Requirements file not found: $ReqsFile"
        }
        Invoke-Step -Title "STAGE 1 (SRR) — Layer 0 Requirements Quality & Quarantine Gate" -CmdArgs @(
            $CliPy, "screen", $ReqsFile,
            "--pack", $Pack,
            "--slot-profile", $SlotProfile
        )
    }

    # STAGE 2: Deterministic Compilation (Layers 2-5) if SignedJson provided
    $ResolvedSysml = $SysmlFile
    if ($SignedJson) {
        if (-not (Test-Path $SignedJson)) {
            throw "Gate-1 signed baseline JSON not found: $SignedJson"
        }
        $compileArgs = @(
            $CliPy, "compile", $SignedJson,
            "--out", $OutDir,
            "--pack", $Pack,
            "--projection", $Projection,
            "--bundle",
            "--reports"
        )
        if ($ReqsFile) {
            $compileArgs += @("--reqs", $ReqsFile)
        }
        Invoke-Step -Title "STAGE 2 (CDR) — Deterministic SysML v2 Compilation & Reports" -CmdArgs $compileArgs

        $bundled = Get-ChildItem -Path $OutDir -Filter "*_bundled.sysml" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if (-not $bundled) {
            throw "No *_bundled.sysml output was generated in '$OutDir'."
        }
        $ResolvedSysml = $bundled.FullName
        Write-Host "Compiled Cameo bundle: $ResolvedSysml" -ForegroundColor Green
    }

    if (-not $ResolvedSysml) {
        Write-Host "`n[INFO] Requirements cleared Stage 1 (SRR) cleanly!" -ForegroundColor Green
        Write-Host "Next step for Gate 1 human sign-off:" -ForegroundColor Yellow
        Write-Host "  1. Open ModelHarness Studio (`cli.py serve --port 8091`) -> Specs -> Import '$ReqsFile' -> Extract Architecture -> Allocate -> Approve & Build SysML v2 -> export .sysml"
        Write-Host "  2. Re-run this script passing `-SysmlFile <exported.sysml>` (or `-SignedJson <signed.json>`) to audit and push via Cameo MCP."
        exit 0
    }

    if (-not (Test-Path $ResolvedSysml)) {
        throw "SysML v2 model file not found: $ResolvedSysml"
    }

    # STAGE 3: TRR/SVR Formal 14-Rule AST Audit (Layer 4, Zero Regex)
    $checkArgs = @(
        $CliPy, "check", $ResolvedSysml,
        "--profile", $AuditProfile
    )
    if ($Pack -and $Pack -ne "ears_incose_default") {
        $checkArgs += @("--pack", $Pack)
    }
    if ($ReqsFile) {
        $checkArgs += @("--reqs", $ReqsFile)
    }
    Invoke-Step -Title "STAGE 3 (TRR/SVR) — 3-Stage Open-MBEE SysML v2 Audit" -CmdArgs $checkArgs

    # STAGE 4: Cameo MCP Server Discovery
    if (-not $OfflinePlan -and -not $SkipDiscover) {
        $discArgs = @(
            $CliPy, "push-cameo",
            "--discover",
            "--mcp-url", $McpUrl
        )
        if ($Token) {
            $discArgs += @("--token", $Token)
        }
        Invoke-Step -Title "STAGE 4 — Discover Live Cameo MCP Tools ($McpUrl)" -CmdArgs $discArgs
    }

    # STAGE 5: Cameo MCP Push (Dry-Run Plan by default; Live Insert with -Execute)
    $PlanPath = Join-Path $OutDir "cameo_mcp_push_receipt.json"
    $pushArgs = @(
        $CliPy, "push-cameo", $ResolvedSysml,
        "--mcp-url", $McpUrl,
        "--target-package", $TargetPackage,
        "--mode", $Mode,
        "--profile", $AuditProfile,
        "--out-plan", $PlanPath
    )
    if ($Pack -and $Pack -ne "ears_incose_default") {
        $pushArgs += @("--pack", $Pack)
    }
    if ($ReqsFile) {
        $pushArgs += @("--reqs", $ReqsFile)
    }
    if ($Token) {
        $pushArgs += @("--token", $Token)
    }
    if ($ToolOverride) {
        $pushArgs += @("--tool", $ToolOverride)
    }
    if ($OfflinePlan) {
        $pushArgs += "--offline-plan"
    }
    if ($Execute) {
        $pushArgs += "--execute"
    }

    $stageLabel = if ($Execute) {
        "STAGE 5 — LIVE PUSH to CATIA Magic / Cameo Package '$TargetPackage'"
    } else {
        "STAGE 5 — SAFE DRY-RUN MCP Push Plan (Add -Execute to Write to Cameo)"
    }
    Invoke-Step -Title $stageLabel -CmdArgs $pushArgs

    Write-Host "`n======================================================================" -ForegroundColor Green
    Write-Host " WORKFLOW COMPLETE!" -ForegroundColor Green
    Write-Host "  Model:        $ResolvedSysml" -ForegroundColor Green
    Write-Host "  MCP Plan/Log: $PlanPath" -ForegroundColor Green
    if (-not $Execute) {
        Write-Host "  Mode:         DRY-RUN ONLY (Cameo untouched; add -Execute to push live)" -ForegroundColor Yellow
    } else {
        Write-Host "  Mode:         EXECUTED LIVE into Cameo package '$TargetPackage'" -ForegroundColor Green
    }
    Write-Host "======================================================================" -ForegroundColor Green
}
finally {
    Pop-Location
}
