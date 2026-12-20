import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  FileText,
  Hammer,
  Info,
  Keyboard,
  Loader2,
  Moon,
  Network,
  PanelBottom,
  PanelLeft,
  PanelRight,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sun,
  X,
} from "lucide-react";
import { api } from "./api";
import { AllocateTab } from "./components/AllocateTab";
import { AuditLabTab } from "./components/AuditLabTab";
import { CommandPalette } from "./components/CommandPalette";
import { DiagramsTab } from "./components/DiagramsTab";
import { ElementInspector } from "./components/ElementInspector";
import { ExplorerDock } from "./components/ExplorerDock";
import { OverviewTab } from "./components/OverviewTab";
import { SpecsTab } from "./components/SpecsTab";
import type {
  DiffResponse,
  GateItem,
  GateState,
  MainTab,
  ModelSnapshot,
  PresetsCatalog,
  ProjectionMode,
  RequirementRow,
  ScreeningSummary,
  WhatIfResponse,
} from "./types";

interface StatusMsg {
  tone: "ok" | "warn" | "fail" | "info";
  text: string;
}

type ThemeMode = "light" | "dark";
type InspectorDock = "bottom" | "right" | "hidden";

const BUSY_LABELS: Record<string, string> = {
  load: "Loading reference model…",
  upload: "Importing requirements specification…",
  rag: "Retrieving offline 3-Store RAG citations…",
  extract: "Running Layer 1 bounded AI extraction…",
  compile: "Compiling deterministic OMG SysML v2…",
  audit: "Running 14-rule read-only SysML v2 audit…",
  whatif: "Simulating ECR & SPOF blast radius…",
  diff: "Computing 10-bucket AST semantic diff…",
};

const TAB_TITLES: Record<MainTab, string> = {
  diagrams: "Diagrams & Matrices",
  overview: "Lifecycle Overview & Technical Performance Measures (TPM)",
  specs: "Requirements Ingestion & SRR Quality Gate",
  allocate: "Functional-to-Physical Allocation & SysML v2 Synthesis",
  audit: "Day-2 Read-Only Audit, What-If ECR & Semantic Diff Lab",
};

function rowsToCsvText(rows: RequirementRow[]): string {
  const cols: (keyof RequirementRow)[] = [
    "req_id",
    "parent_req_id",
    "text",
    "dal",
    "verification_method",
    "owner",
    "category",
    "spec_level",
    "doc_section",
    "rationale_note",
  ];
  const esc = (v: unknown) => {
    const s = v == null ? "" : String(v);
    return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  return [cols.join(","), ...rows.map((r) => cols.map((c) => esc(r[c])).join(","))].join("\n") + "\n";
}

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const res = String(reader.result || "");
      resolve(res.includes(",") ? res.split(",")[1] : res);
    };
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

function readPref<T extends string>(key: string, fallback: T): T {
  try {
    return (localStorage.getItem(key) as T) || fallback;
  } catch {
    return fallback;
  }
}

export const App: React.FC = () => {
  const [catalog, setCatalog] = useState<PresetsCatalog | null>(null);
  const [activeTab, setActiveTab] = useState<MainTab>("diagrams");
  const [activeProjectId, setActiveProjectId] = useState<string>("pilot3");
  const [importedFileName, setImportedFileName] = useState<string>("");
  const [activePackId, setActivePackId] = useState<string>("structured_slot_profile");
  const [projection, setProjection] = useState<ProjectionMode>("metadata_tags");
  const [slotProfile, setSlotProfile] = useState<"standard" | "strict">("standard");

  const [rawRows, setRawRows] = useState<RequirementRow[]>([]);
  const [csvText, setCsvText] = useState<string>("");
  const [colMap, setColMap] = useState<Record<string, string>>({});
  const [screening, setScreening] = useState<ScreeningSummary | null>(null);
  const [ragPreview, setRagPreview] = useState<{ req_id: string; mode: string; citations: string[] }[] | null>(null);

  const [gate, setGate] = useState<GateState | null>(null);
  const [savedGateItems, setSavedGateItems] = useState<GateItem[] | null>(null);
  const [snapshot, setSnapshot] = useState<ModelSnapshot | null>(null);
  const [selectedElementId, setSelectedElementId] = useState<string | null>(null);

  const [theme, setTheme] = useState<ThemeMode>(() => readPref<ThemeMode>("mh_theme", "light"));
  const [showBrowser, setShowBrowser] = useState<boolean>(true);
  const [inspectorDock, setInspectorDock] = useState<InspectorDock>(() =>
    readPref<InspectorDock>("mh_prop_dock", "bottom")
  );
  const [showCmd, setShowCmd] = useState<boolean>(false);
  const [showShortcuts, setShowShortcuts] = useState<boolean>(false);

  const [whatIfResult, setWhatIfResult] = useState<WhatIfResponse | null>(null);
  const [diffResult, setDiffResult] = useState<DiffResponse | null>(null);
  const [compileError, setCompileError] = useState<string | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<StatusMsg>({
    tone: "info",
    text: "Ready — ModelHarness Studio 2.1 (Open-MBEE SysML v2 AST)",
  });
  const statusTimerRef = useRef<number | null>(null);

  const notify = (tone: StatusMsg["tone"], text: string) => {
    setStatusMsg({ tone, text });
    if (statusTimerRef.current) window.clearTimeout(statusTimerRef.current);
    statusTimerRef.current = null;
  };

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("mh_theme", theme);
      localStorage.setItem("mh_prop_dock", inspectorDock);
    } catch {
      // ignore storage restrictions
    }
  }, [theme, inspectorDock]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const isInput = Boolean(
        target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT" || target.isContentEditable)
      );

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setShowCmd((v) => !v);
        setShowShortcuts(false);
        return;
      }
      if (e.key === "Escape") {
        setShowCmd(false);
        setShowShortcuts(false);
        return;
      }
      if (isInput || showCmd) return;

      if (e.key === "1") setActiveTab("diagrams");
      else if (e.key === "2") setActiveTab("overview");
      else if (e.key === "3") setActiveTab("specs");
      else if (e.key === "4") setActiveTab("allocate");
      else if (e.key === "5") setActiveTab("audit");
      else if (e.key === "[") setShowBrowser((s) => !s);
      else if (e.key === "]") {
        setInspectorDock((d) => (d === "bottom" ? "right" : d === "right" ? "hidden" : "bottom"));
      } else if (e.key === "?") {
        e.preventDefault();
        setShowShortcuts((v) => !v);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [showCmd]);

  const loadProject = async (presetId: string, overrideProj?: ProjectionMode) => {
    setBusyAction("load");
    try {
      const res = await api.loadPreset(presetId, overrideProj);
      setActiveProjectId(presetId);
      setImportedFileName("");
      setActivePackId(res.pack_id);
      setProjection(res.projection_mode);
      setRawRows(res.raw_rows);
      setCsvText(res.csv_text);
      setColMap(res.column_mapping);
      setScreening(res.screening);
      setGate(res.gate);
      setSavedGateItems(res.gate ? JSON.parse(JSON.stringify(res.gate.items)) : null);
      setSnapshot(res.snapshot);
      setRagPreview(null);
      setWhatIfResult(null);
      setDiffResult(null);
      setCompileError(null);
      if (res.snapshot) {
        const firstEl = res.snapshot.tree.physical[0]?.id ?? res.snapshot.tree.requirements[0]?.id ?? null;
        setSelectedElementId(firstEl);
      } else {
        setSelectedElementId(null);
        setActiveTab("specs");
      }
      notify(
        res.screening.quarantined_count > 0 ? "warn" : "ok",
        `Loaded '${res.title}' (${res.screening.passed_count} cleared, ${res.screening.quarantined_count} on hold).`
      );
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Failed to load project");
    } finally {
      setBusyAction(null);
    }
  };

  useEffect(() => {
    (async () => {
      try {
        const cat = await api.getPresets();
        setCatalog(cat);
        await loadProject("pilot3");
      } catch (err) {
        notify("fail", `Backend unreachable: ${err instanceof Error ? err.message : String(err)}`);
      }
    })();
  }, []);

  const activePack = useMemo(
    () => catalog?.packs.find((p) => p.pack_id === activePackId),
    [catalog, activePackId]
  );

  const allElementIds = useMemo(
    () => new Set(Object.keys(snapshot?.elements ?? {})),
    [snapshot]
  );

  const selectedInspectorItem =
    selectedElementId && snapshot?.elements[selectedElementId]
      ? snapshot.elements[selectedElementId]
      : null;

  const handleSelectElement = (id: string) => {
    setSelectedElementId(id);
    if (inspectorDock === "hidden") {
      setInspectorDock(showBrowser ? "bottom" : "right");
    }
  };

  const handleChangePack = async (newPackId: string) => {
    setActivePackId(newPackId);
    if (rawRows.length > 0) {
      try {
        const res = await api.screenRows(rawRows, newPackId, slotProfile);
        setScreening(res);
      } catch (err) {
        notify("fail", err instanceof Error ? err.message : "Re-screening failed");
      }
    }
  };

  const handleChangeProjection = async (newProj: ProjectionMode) => {
    setProjection(newProj);
    if (gate && gate.items.length > 0) {
      setBusyAction("compile");
      try {
        const res = await api.sealAndCompile({
          package_name: gate.package_name,
          soi_name: gate.soi_name,
          items: gate.items,
          reviewer_id: "lead_systems_eng",
          rationale: `Switched SysML v2 notation projection to ${newProj}.`,
          pack_id: activePackId,
          projection_mode: newProj,
          reqs_csv_text: csvText,
        });
        setGate({
          ...gate,
          bundle_sha256: res.bundle_sha256,
          standard_sha256: res.standard_sha256,
          bundled_sha256: res.bundled_sha256,
          standard_sysml: res.standard_sysml,
          bundled_sysml: res.bundled_sysml,
          items: res.items,
        });
        setSavedGateItems(JSON.parse(JSON.stringify(res.items)));
        setSnapshot(res.snapshot);
        notify("ok", `Re-projected SysML v2 using '${newProj}' notation (${res.snapshot.validation.passed ? "PASS" : "FAIL"}).`);
      } catch (err) {
        notify("fail", err instanceof Error ? err.message : "Projection switch failed");
      } finally {
        setBusyAction(null);
      }
    }
  };

  const handleRescreen = async (updatedRows: RequirementRow[], nextSlotProfile?: "standard" | "strict") => {
    const sp = nextSlotProfile ?? slotProfile;
    setRawRows(updatedRows);
    setCsvText(rowsToCsvText(updatedRows));
    setSlotProfile(sp);
    try {
      const res = await api.screenRows(updatedRows, activePackId, sp);
      setScreening(res);
      notify(
        res.quarantined_count === 0 ? "ok" : "warn",
        `Screened ${res.total} requirement(s): ${res.passed_count} cleared, ${res.quarantined_count} on hold.`
      );
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Screening failed");
    }
  };

  const handleUploadSpecFile = async (file: File) => {
    setBusyAction("upload");
    try {
      const b64 = await fileToBase64(file);
      const res = await api.parseFile({
        filename: file.name,
        content_base64: b64,
        pack_id: activePackId,
        slot_profile: slotProfile,
      });
      // Starting a fresh uploaded spec project: clear any previously loaded baseline/snapshot so old projects never linger!
      setActiveProjectId("");
      setImportedFileName(file.name);
      setSnapshot(null);
      setGate(null);
      setSavedGateItems(null);
      setSelectedElementId(null);
      setWhatIfResult(null);
      setDiffResult(null);
      setCompileError(null);
      setRawRows(res.raw_rows);
      setCsvText(rowsToCsvText(res.raw_rows));
      setColMap(res.column_mapping);
      setScreening(res.screening);
      setRagPreview(null);
      notify(
        res.screening.quarantined_count === 0 ? "ok" : "warn",
        `Imported '${file.name}' (${res.screening.total} rows → ${res.screening.passed_count} cleared, ${res.screening.quarantined_count} quarantined).`
      );
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "File import failed");
    } finally {
      setBusyAction(null);
    }
  };

  const handleRagPreview = async () => {
    setBusyAction("rag");
    try {
      const res = await api.ragPreview(rawRows, activePackId);
      setRagPreview(res.items);
      notify("info", `Offline 3-Store BM25 RAG retrieved citations for ${res.items.length} requirement(s).`);
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "RAG preview failed");
    } finally {
      setBusyAction(null);
    }
  };

  const handleExtractAI = async (packageName: string, soiName: string) => {
    setBusyAction("extract");
    try {
      const res = await api.extractBatch({
        rows: rawRows,
        pack_id: activePackId,
        package_name: packageName,
        soi_name: soiName,
        slot_profile: slotProfile,
      });
      setSnapshot(null);
      setSelectedElementId(null);
      setGate({
        package_name: res.package_name,
        soi_name: res.soi_name,
        bundle_sha256: "",
        standard_sha256: "",
        bundled_sha256: "",
        standard_sysml: "",
        bundled_sysml: "",
        items: res.items,
      });
      setSavedGateItems(JSON.parse(JSON.stringify(res.items)));
      setActiveTab("allocate");
      notify(
        "ok",
        `Layer 1 AI (${res.model_used}) extracted ${res.items.length} requirement allocation(s) (${res.cache_hits_delta} cache hit).`
      );
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Layer 1 AI extraction failed");
    } finally {
      setBusyAction(null);
    }
  };

  const handleUpdateGateItems = (items: GateItem[], markDirty: boolean) => {
    if (!gate) return;
    setCompileError(null);
    setGate({ ...gate, items, bundle_sha256: markDirty ? "" : gate.bundle_sha256 });
  };

  const handleRevertGateItems = () => {
    if (!gate || !savedGateItems) return;
    setCompileError(null);
    setGate({ ...gate, items: JSON.parse(JSON.stringify(savedGateItems)) });
    notify("info", "Reverted unsaved allocation table edits.");
  };

  const handleSealAndCompile = async (reviewer: string, rationale: string, verifyRepeatability: boolean) => {
    if (!gate) return;
    setBusyAction("compile");
    setCompileError(null);
    try {
      const res = await api.sealAndCompile({
        package_name: gate.package_name,
        soi_name: gate.soi_name,
        items: gate.items,
        reviewer_id: reviewer,
        rationale,
        pack_id: activePackId,
        projection_mode: projection,
        reqs_csv_text: csvText,
        verify_repeatability: verifyRepeatability,
      });
      setGate({
        ...gate,
        bundle_sha256: res.bundle_sha256,
        standard_sha256: res.standard_sha256,
        bundled_sha256: res.bundled_sha256,
        standard_sysml: res.standard_sysml,
        bundled_sysml: res.bundled_sysml,
        items: res.items,
        repeatability_hashes: res.repeatability_hashes,
      });
      setSavedGateItems(JSON.parse(JSON.stringify(res.items)));
      setSnapshot(res.snapshot);
      notify(
        res.snapshot.validation.passed ? "ok" : "warn",
        `Compiled '${gate.package_name}' deterministically (SHA-256: ${res.bundled_sha256.slice(0, 12)}…) — ${res.snapshot.validation.passed ? "ALL RULES PASS" : "DIAGNOSTICS FLAGGED"}.`
      );
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Deterministic build halted";
      setCompileError(msg);
      notify("fail", msg);
    } finally {
      setBusyAction(null);
    }
  };

  const handleRefreshSvg = async (opts: { focus_req_id?: string; ibd_filter?: string }) => {
    if (!snapshot) return;
    try {
      const updated = await api.inspectModel({
        sysml_text: gate?.bundled_sysml || snapshot.sysml_text,
        profile: snapshot.validation.profile === "strict" ? "strict" : "general",
        pack_id: activePackId === "ears_incose_default" ? null : activePackId,
        reqs_csv_text: csvText || undefined,
        focus_req_id: opts.focus_req_id ?? snapshot.focus_req_id ?? undefined,
        ibd_filter: opts.ibd_filter,
      });
      setSnapshot(updated);
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Diagram refresh failed");
    }
  };

  const handleRunAudit = async (opts: { model_key?: string; sysml_text?: string; profile: "general" | "strict" }) => {
    setBusyAction("audit");
    try {
      const res = await api.inspectModel({
        model_key: opts.model_key,
        sysml_text: opts.sysml_text,
        profile: opts.profile,
        pack_id: opts.model_key?.startsWith("fault:") ? null : activePackId === "ears_incose_default" ? null : activePackId,
      });
      setSnapshot(res);
      const firstErrEl = res.validation.findings[0]?.element.split("::").pop();
      setSelectedElementId(
        (firstErrEl && res.elements[firstErrEl] ? firstErrEl : null) ??
          res.tree.requirements[0]?.id ??
          res.tree.physical[0]?.id ??
          null
      );
      notify(
        res.validation.passed ? "ok" : "fail",
        `Read-only audit of '${res.package_name}': ${res.validation.passed ? "PASS" : `FAIL (${res.validation.findings.length} finding(s))`}.`
      );
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Audit failed");
    } finally {
      setBusyAction(null);
    }
  };

  const handleRunWhatIf = async (opts: { edited_req_id?: string; edited_req_text?: string; disable_switch?: string }) => {
    if (!snapshot) return;
    setBusyAction("whatif");
    try {
      const res = await api.whatIfEcr({
        sysml_text: gate?.bundled_sysml || snapshot.sysml_text,
        reqs_csv_text: csvText || undefined,
        pack_id: activePackId === "ears_incose_default" ? null : activePackId,
        edited_req_id: opts.edited_req_id,
        edited_req_text: opts.edited_req_text,
        disable_switch: opts.disable_switch,
      });
      setWhatIfResult(res);
      notify(
        res.validation.passed ? "ok" : "warn",
        `What-If simulation complete: ${res.validation.findings.length} finding(s), ${res.blast_radius?.verification_cases_to_rerun.length ?? 0} V&V test(s) impacted.`
      );
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "What-If simulation failed");
    } finally {
      setBusyAction(null);
    }
  };

  const handleRunDiff = async (oldKey: string, newKey: string) => {
    setBusyAction("diff");
    try {
      const [m1, m2] = await Promise.all([
        api.inspectModel({ model_key: oldKey, profile: "general" }),
        api.inspectModel({ model_key: newKey, profile: "general" }),
      ]);
      const diff = await api.diffModels(m1.sysml_text, m2.sysml_text);
      setDiffResult(diff);
      notify("info", `AST Semantic Diff complete: ${diff.diff.changes.length} engineering change(s) detected.`);
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Diff failed");
    } finally {
      setBusyAction(null);
    }
  };

  const handleScanWatchDir = async (directory: string, prof: "general" | "strict") => {
    const res = await api.watchScan({
      directory,
      profile: prof,
      pack_id: activePackId === "ears_incose_default" ? null : activePackId,
    });
    if (res.snapshot) {
      setSnapshot(res.snapshot);
    }
    return { latestName: res.latest?.name, count: res.files.length };
  };

  const handleDownload = async (fmt: "xlsx" | "html" | "bundled_sysml" | "modular_sysml" | "libraries_zip") => {
    try {
      const srcText =
        fmt === "modular_sysml"
          ? gate?.standard_sysml || snapshot?.sysml_text
          : gate?.bundled_sysml || snapshot?.sysml_text;
      await api.downloadReport({
        format: fmt,
        sysml_text: fmt === "libraries_zip" ? undefined : srcText,
        reqs_csv_text: csvText || undefined,
        pack_id: activePackId === "ears_incose_default" ? null : activePackId,
        profile: "strict",
        filenameOverride:
          fmt === "bundled_sysml"
            ? `${snapshot?.package_name || "ModelHarness"}_bundled.sysml`
            : fmt === "modular_sysml"
            ? `${snapshot?.package_name || "ModelHarness"}.sysml`
            : undefined,
      });
      notify("ok", `Exported ${fmt.replace(/_/g, " ")} deliverable.`);
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Download failed");
    }
  };

  const val = snapshot?.validation;
  const errCount = val ? val.findings.filter((f) => f.severity === "ERROR").length : 0;
  const semCount = val?.element_counts?.semantic ?? 0;
  const fwdPct = val?.traceability_metrics?.forward_coverage_pct ?? 100;
  const revPct = val?.traceability_metrics?.backward_traceability_pct ?? 100;
  const passedBudgets = snapshot ? snapshot.tpm_budgets.filter((b) => b.passed).length : 0;
  const totalBudgets = snapshot ? snapshot.tpm_budgets.length : 0;

  const showBottomProperties = showBrowser && inspectorDock === "bottom";
  const showRightProperties = inspectorDock === "right" || (!showBrowser && inspectorDock === "bottom");

  return (
    <div className="studio-shell" data-theme={theme}>
      {/* ROW 1: Unified Global App Bar (Brand | Primary 5 Modes | Search & Theme) */}
      <header className="app-topbar" role="banner">
        <div className="topbar-brand">
          <span className="cameo-logo" aria-hidden="true">MH</span>
          <span className="brand-name">ModelHarness Studio</span>
          <span className="brand-ver">v2.1</span>
        </div>

        <nav className="mode-nav" role="tablist" aria-label="Primary Workspace Modes">
          {([
            ["diagrams", "Diagrams", Network, "1"],
            ["overview", "Overview", Activity, "2"],
            ["specs", "Specs", FileText, "3"],
            ["allocate", "Allocate", Hammer, "4"],
            ["audit", "Audit & ECR", ShieldCheck, "5"],
          ] as [MainTab, string, React.ElementType, string][]).map(([id, label, Icon, keyHint]) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={activeTab === id}
              className={`mode-tab ${activeTab === id ? "active" : ""}`}
              onClick={() => setActiveTab(id)}
              title={`${TAB_TITLES[id]} (Press ${keyHint})`}
            >
              <Icon size={13.5} />
              <span>{label}</span>
              {id === "specs" && (screening?.quarantined_count ?? 0) > 0 && (
                <span className="chip chip-fail" style={{ padding: "0 5px", fontSize: 9.5 }}>
                  {screening?.quarantined_count}
                </span>
              )}
              {id === "audit" && val && !val.passed && (
                <span className="chip chip-fail" style={{ padding: "0 5px", fontSize: 9.5 }}>
                  {errCount}
                </span>
              )}
            </button>
          ))}
        </nav>

        <div className="topbar-actions">
          <button
            type="button"
            className="tb-search-btn"
            onClick={() => setShowCmd(true)}
            title="Quick Jump across views, projects, blocks & requirements (Ctrl+K)"
          >
            <Search size={12} />
            <span>Quick Jump</span>
            <span className="kbd-mini">Ctrl+K</span>
          </button>

          <button
            type="button"
            className="tb-btn"
            onClick={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
            title={theme === "light" ? "Switch to Obsidian Dark Theme" : "Switch to Architectural Light Theme"}
          >
            {theme === "light" ? <Moon size={13} /> : <Sun size={13} />}
            <span>{theme === "light" ? "Dark" : "Light"}</span>
          </button>

          <button
            type="button"
            className="tb-btn"
            onClick={() => setShowShortcuts(true)}
            title="Keyboard Shortcuts (?)"
            aria-label="Keyboard Shortcuts"
          >
            <Keyboard size={13} />
          </button>
        </div>
      </header>

      {/* ROW 2: Model Context, Governance Pack, Exports & Panel Layout */}
      <div className="context-bar" role="toolbar" aria-label="Model context and exports">
        <div className="tb-group">
          <span className="tb-label">Model:</span>
          <select
            className="tb-select"
            style={{ maxWidth: 250 }}
            aria-label="Active Reference Project"
            value={activeProjectId}
            disabled={busyAction === "load"}
            onChange={(e) => e.target.value && loadProject(e.target.value)}
          >
            {!activeProjectId && (
              <option value="">{importedFileName ? `Draft: ${importedFileName}` : "Imported Spec File"}</option>
            )}
            {(catalog?.projects ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.title}{p.id === "pilot3" ? " ★" : ""}
              </option>
            ))}
          </select>

          {val ? (
            <span className={`chip ${val.passed ? "chip-ok" : "chip-fail"}`} title="Live AST validation verdict">
              {val.passed ? `PASS ${val.rule_summaries.length}/${val.rule_summaries.length}` : `FAIL (${errCount})`}
            </span>
          ) : screening ? (
            <span className={`chip ${screening.quarantined_count > 0 ? "chip-warn" : "chip-ok"}`}>
              {screening.passed_count} OK · {screening.quarantined_count} Hold
            </span>
          ) : null}

          {catalog && (
            <>
              <span className="tb-sep" />
              <span className="tb-label">Pack:</span>
              <select
                className="tb-select"
                style={{ maxWidth: 165 }}
                aria-label="Active Governance Pack"
                value={activePackId}
                onChange={(e) => handleChangePack(e.target.value)}
              >
                {catalog.packs.map((p) => (
                  <option key={p.pack_id} value={p.pack_id}>{p.pack_id}</option>
                ))}
              </select>

              <span className="tb-label">Notation:</span>
              <select
                className="tb-select"
                aria-label="SysML v2 Notation Projection"
                value={projection}
                onChange={(e) => handleChangeProjection(e.target.value as ProjectionMode)}
              >
                <option value="vanilla">vanilla</option>
                <option value="metadata_tags">@metadata_tags</option>
                <option value="semantic_dsl">#semantic_dsl</option>
              </select>
            </>
          )}
        </div>

        <div className="tb-group">
          <button
            type="button"
            className="tb-btn"
            disabled={!snapshot}
            onClick={() => handleDownload("bundled_sysml")}
            title="Export Cameo 2026x Self-Contained Bundle (.sysml)"
          >
            <Download size={12.5} /> .sysml
          </button>
          <button
            type="button"
            className="tb-btn"
            disabled={!snapshot}
            onClick={() => handleDownload("xlsx")}
            title="Export 4-Sheet Excel Engineering Report (.xlsx)"
          >
            <FileSpreadsheet size={12.5} /> Excel
          </button>
          <button
            type="button"
            className="tb-btn"
            disabled={!snapshot}
            onClick={() => handleDownload("html")}
            title="Export Standalone HTML Review Report"
          >
            <FileText size={12.5} /> HTML
          </button>

          <span className="tb-sep" />

          <button
            type="button"
            className={`tb-btn ${showBrowser ? "active" : ""}`}
            onClick={() => setShowBrowser((s) => !s)}
            title="Toggle Model Explorer Panel ([)"
            aria-pressed={showBrowser}
          >
            <PanelLeft size={12.5} /> Explorer
          </button>
          <button
            type="button"
            className={`tb-btn ${inspectorDock !== "hidden" ? "active" : ""}`}
            onClick={() =>
              setInspectorDock((d) => (d === "bottom" ? "right" : d === "right" ? "hidden" : "bottom"))
            }
            title="Cycle Properties Inspector Position: Bottom-Left → Right → Off (])"
          >
            {inspectorDock === "right" ? <PanelRight size={12.5} /> : <PanelBottom size={12.5} />}
            <span>
              Inspector: {inspectorDock === "bottom" ? "Left" : inspectorDock === "right" ? "Right" : "Off"}
            </span>
          </button>
        </div>
      </div>

      {/* Slim Non-Blocking Progress Rail */}
      <div className={`progress-rail ${busyAction ? "active" : ""}`} aria-hidden={!busyAction}>
        {busyAction && <div className="progress-bar-indet" />}
      </div>

      {/* FRAMED WORKSPACE WELL — Clearly Separated Tool Windows */}
      <div className="workspace-well">
        {showBrowser && (
          <div className={`left-col ${showBottomProperties ? "" : "tree-only"}`}>
            <ExplorerDock
              projects={catalog?.projects ?? []}
              activeProjectId={activeProjectId}
              loading={busyAction === "load"}
              snapshot={snapshot}
              selectedElementId={selectedElementId}
              onLoadProject={(id) => loadProject(id)}
              onSelectElement={handleSelectElement}
              onClose={() => setShowBrowser(false)}
            />
            {showBottomProperties && (
              <ElementInspector
                item={selectedInspectorItem}
                allElementIds={allElementIds}
                dockPosition="bottom"
                onToggleDock={() => setInspectorDock("right")}
                onNavigateElement={handleSelectElement}
                onClose={() => setInspectorDock("hidden")}
              />
            )}
          </div>
        )}

        {/* MAIN ELEVATED DOCUMENT WINDOW */}
        <main className="tool-window main-canvas" role="main">
          {activeTab !== "diagrams" && (
            <div className="win-header">
              <span className="win-title">{TAB_TITLES[activeTab]}</span>
              <span className="mono" style={{ fontSize: 11, color: "var(--text-muted)" }}>
                {snapshot ? `${snapshot.package_name}.sysml` : "Draft Workspace"}
              </span>
            </div>
          )}

          <div className={`center-scroll ${activeTab === "diagrams" ? "flush" : ""}`}>
            {activeTab === "diagrams" && (
              <DiagramsTab
                snapshot={snapshot}
                onSelectElement={handleSelectElement}
                onRefreshSvg={handleRefreshSvg}
              />
            )}

            {activeTab === "overview" && (
              <OverviewTab
                snapshot={snapshot}
                screening={screening}
                hasGate={Boolean(gate && gate.items.length > 0)}
                isApproved={Boolean(gate?.bundle_sha256 && !gate.items.some((i) => i.edited))}
                onSelectElement={handleSelectElement}
                onJumpTab={setActiveTab}
                onDownload={handleDownload}
              />
            )}

            {activeTab === "specs" && (
              <SpecsTab
                rows={rawRows}
                screening={screening}
                columnMapping={colMap}
                activePack={activePack}
                slotProfile={slotProfile}
                llmInfo={catalog?.llm}
                ragPreview={ragPreview}
                busyAction={busyAction}
                onChangeSlotProfile={(sp) => handleRescreen(rawRows, sp)}
                onUploadFile={handleUploadSpecFile}
                onUpdateRowsAndRescreen={(r) => handleRescreen(r)}
                onRagPreview={handleRagPreview}
                onExtractAI={handleExtractAI}
                onSelectElement={handleSelectElement}
              />
            )}

            {activeTab === "allocate" && (
              <AllocateTab
                gate={gate}
                snapshot={snapshot}
                selectedElementId={selectedElementId}
                busyAction={busyAction}
                compileError={compileError}
                canRevert={Boolean(savedGateItems)}
                onClearCompileError={() => setCompileError(null)}
                onUpdateGateItems={handleUpdateGateItems}
                onRevertGateItems={handleRevertGateItems}
                onSealAndCompile={handleSealAndCompile}
                onDownload={handleDownload}
              />
            )}

            {activeTab === "audit" && (
              <AuditLabTab
                snapshot={snapshot}
                activeCsvText={csvText}
                faultSamples={catalog?.fault_samples ?? []}
                whatIfResult={whatIfResult}
                diffResult={diffResult}
                busyAction={busyAction}
                onRunAudit={handleRunAudit}
                onRunWhatIf={handleRunWhatIf}
                onRunDiff={handleRunDiff}
                onScanWatchDir={handleScanWatchDir}
                onSelectElement={handleSelectElement}
              />
            )}
          </div>
        </main>

        {showRightProperties && (
          <ElementInspector
            item={selectedInspectorItem}
            allElementIds={allElementIds}
            dockPosition="right"
            onToggleDock={() => {
              setShowBrowser(true);
              setInspectorDock("bottom");
            }}
            onNavigateElement={handleSelectElement}
            onClose={() => setInspectorDock("hidden")}
          />
        )}
      </div>

      {/* Bottom Status Bar */}
      <footer className="cameo-statusbar" role="contentinfo">
        <div className="sb-left" role="status" aria-live="polite">
          {busyAction ? (
            <>
              <Loader2 size={12} className="spin" color="var(--accent)" />
              <span style={{ fontWeight: 600, color: "var(--accent)" }}>
                {BUSY_LABELS[busyAction] ?? `Working (${busyAction})…`}
              </span>
            </>
          ) : (
            <>
              {statusMsg.tone === "ok" && <CheckCircle2 size={12} color="var(--ok-fg)" />}
              {statusMsg.tone === "warn" && <ShieldAlert size={12} color="var(--warn-fg)" />}
              {statusMsg.tone === "fail" && <ShieldAlert size={12} color="var(--fail-fg)" />}
              {statusMsg.tone === "info" && <Info size={12} color="var(--accent)" />}
              <span
                style={{
                  color:
                    statusMsg.tone === "fail"
                      ? "var(--fail-fg)"
                      : statusMsg.tone === "warn"
                      ? "var(--warn-fg)"
                      : "var(--text-primary)",
                }}
              >
                {statusMsg.text}
              </span>
            </>
          )}
        </div>

        <div className="sb-right">
          {val ? (
            <>
              <span>Elements: <strong>{semCount}/500</strong></span>
              <span className="sb-sep" />
              <span>Trace: <strong>{fwdPct.toFixed(0)}%/{revPct.toFixed(0)}%</strong></span>
              <span className="sb-sep" />
              <span>TPM: <strong>{passedBudgets}/{totalBudgets}</strong></span>
              <span className="sb-sep" />
              <span style={{ color: val.passed ? "var(--ok-fg)" : "var(--fail-fg)", fontWeight: 700 }}>
                {val.passed ? `${val.rule_summaries.length}/${val.rule_summaries.length} Rules PASS` : `${errCount} Blocking Error(s)`}
              </span>
            </>
          ) : (
            <span>Open-MBEE SysML v2 AST Engine</span>
          )}
        </div>
      </footer>

      {/* Command Palette (Ctrl+K) */}
      <CommandPalette
        open={showCmd}
        onClose={() => setShowCmd(false)}
        projects={catalog?.projects ?? []}
        snapshot={snapshot}
        onJumpTab={setActiveTab}
        onLoadProject={(id) => loadProject(id)}
        onSelectElement={handleSelectElement}
      />

      {/* Keyboard Shortcuts Reference Modal (?) */}
      {showShortcuts && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label="Keyboard Shortcuts"
          onClick={() => setShowShortcuts(false)}
        >
          <div className="cmd-modal" style={{ maxWidth: 420 }} onClick={(e) => e.stopPropagation()}>
            <div className="cmd-input-row" style={{ justifyContent: "space-between" }}>
              <span style={{ fontWeight: 700, display: "flex", alignItems: "center", gap: 8 }}>
                <Keyboard size={14} color="var(--accent)" /> Keyboard Shortcuts
              </span>
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setShowShortcuts(false)} aria-label="Close">
                <X size={13} />
              </button>
            </div>
            <div style={{ padding: "10px 14px", display: "flex", flexDirection: "column", gap: 8, fontSize: 12 }}>
              {[
                ["Ctrl + K", "Open Quick Jump Command Palette"],
                ["1 – 5", "Switch between the 5 Primary Modes"],
                ["[", "Toggle Model Explorer Panel"],
                ["]", "Cycle Properties Inspector (Left / Right / Off)"],
                ["?", "Show / hide Keyboard Shortcuts"],
                ["Esc", "Close active modal"],
              ].map(([key, desc]) => (
                <div key={key} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ color: "var(--text-secondary)" }}>{desc}</span>
                  <span className="kbd-mini">{key}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default App;
