import React, { useEffect, useMemo, useState } from "react";
import {
  Activity,
  FileText,
  Hammer,
  Network,
  PanelRight,
  ShieldCheck,
  X,
} from "lucide-react";
import { api } from "./api";
import { AllocateTab } from "./components/AllocateTab";
import { AuditLabTab } from "./components/AuditLabTab";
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

interface Toast {
  tone: "ok" | "warn" | "fail" | "info";
  text: string;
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

export const App: React.FC = () => {
  const [catalog, setCatalog] = useState<PresetsCatalog | null>(null);
  const [activeTab, setActiveTab] = useState<MainTab>("overview");
  const [activeProjectId, setActiveProjectId] = useState<string>("pilot3");
  const [activePackId, setActivePackId] = useState<string>("structured_slot_profile");
  const [projection, setProjection] = useState<ProjectionMode>("metadata_tags");
  const [slotProfile, setSlotProfile] = useState<"standard" | "strict">("standard");

  const [rawRows, setRawRows] = useState<RequirementRow[]>([]);
  const [csvText, setCsvText] = useState<string>("");
  const [colMap, setColMap] = useState<Record<string, string>>({});
  const [screening, setScreening] = useState<ScreeningSummary | null>(null);
  const [ragPreview, setRagPreview] = useState<{ req_id: string; mode: string; citations: string[] }[] | null>(null);

  const [gate, setGate] = useState<GateState | null>(null);
  const [snapshot, setSnapshot] = useState<ModelSnapshot | null>(null);
  const [selectedElementId, setSelectedElementId] = useState<string | null>(null);
  const [showInspector, setShowInspector] = useState<boolean>(true);

  const [whatIfResult, setWhatIfResult] = useState<WhatIfResponse | null>(null);
  const [diffResult, setDiffResult] = useState<DiffResponse | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [toast, setToast] = useState<Toast | null>(null);

  const notify = (tone: Toast["tone"], text: string) => setToast({ tone, text });

  const loadProject = async (presetId: string, overrideProj?: ProjectionMode) => {
    setBusyAction("load");
    try {
      const res = await api.loadPreset(presetId, overrideProj);
      setActiveProjectId(presetId);
      setActivePackId(res.pack_id);
      setProjection(res.projection_mode);
      setRawRows(res.raw_rows);
      setCsvText(res.csv_text);
      setColMap(res.column_mapping);
      setScreening(res.screening);
      setGate(res.gate);
      setSnapshot(res.snapshot);
      setRagPreview(null);
      setWhatIfResult(null);
      setDiffResult(null);
      if (res.snapshot) {
        const firstEl = res.snapshot.tree.requirements[0]?.id ?? res.snapshot.tree.physical[0]?.id ?? null;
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

  const selectedInspectorItem = selectedElementId && snapshot?.elements[selectedElementId]
    ? snapshot.elements[selectedElementId]
    : null;

  const handleSelectElement = (id: string) => {
    setSelectedElementId(id);
    setShowInspector(true);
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
      setActiveProjectId("");
      setRawRows(res.raw_rows);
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
      setActiveTab("allocate");
      notify(
        "ok",
        `Layer 1 AI (${res.model_used}) extracted ${res.items.length} requirement allocation(s) (${res.cache_hits_delta} cache hit). Review & click Approve & Build.`
      );
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Layer 1 AI extraction failed");
    } finally {
      setBusyAction(null);
    }
  };

  const handleUpdateGateItems = (items: GateItem[], markDirty: boolean) => {
    if (!gate) return;
    setGate({ ...gate, items, bundle_sha256: markDirty ? "" : gate.bundle_sha256 });
  };

  const handleSealAndCompile = async (reviewer: string, rationale: string, verifyRepeatability: boolean) => {
    if (!gate) return;
    setBusyAction("compile");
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
      setSnapshot(res.snapshot);
      notify(
        res.snapshot.validation.passed ? "ok" : "warn",
        `Compiled '${gate.package_name}' deterministically (SHA-256: ${res.bundled_sha256.slice(0, 12)}…) — ${res.snapshot.validation.passed ? "ALL RULES PASS" : "DIAGNOSTICS FLAGGED"}.`
      );
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Deterministic build halted");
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
      notify("fail", err instanceof Error ? err.message : "SVG refresh failed");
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
    } catch (err) {
      notify("fail", err instanceof Error ? err.message : "Download failed");
    }
  };

  const val = snapshot?.validation;
  const errCount = val ? val.findings.filter((f) => f.severity === "ERROR").length : 0;

  return (
    <div className="studio-shell">
      {/* Top Aerospace Command Bar */}
      <header className="topbar">
        <div className="topbar-left">
          <span className="brand-badge">SYSML v2</span>
          <span className="brand-title">ModelHarness Studio</span>
          <span className="topbar-sep">|</span>
          <span className="pkg-pill">
            {snapshot ? `${snapshot.package_name}.sysml` : "Draft_Specifications"}
          </span>
        </div>

        <div className="topbar-right">
          {catalog && (
            <>
              <select
                className="topbar-select"
                title="Active Governance Pack"
                value={activePackId}
                onChange={(e) => handleChangePack(e.target.value)}
              >
                {catalog.packs.map((p) => (
                  <option key={p.pack_id} value={p.pack_id}>Pack: {p.pack_id}</option>
                ))}
              </select>
              <select
                className="topbar-select"
                title="SysML v2 View Projection"
                value={projection}
                onChange={(e) => handleChangeProjection(e.target.value as ProjectionMode)}
              >
                <option value="vanilla">Notation: vanilla</option>
                <option value="metadata_tags">Notation: @metadata_tags</option>
                <option value="semantic_dsl">Notation: #semantic_dsl</option>
              </select>
            </>
          )}

          {val ? (
            <>
              <span className="status-pill pill-neutral">Elements: {val.element_counts?.semantic ?? 0} / 500</span>
              <span className={`status-pill ${val.passed ? "pill-ok" : "pill-fail"}`}>
                {val.passed ? "PASS" : `FAIL (${errCount})`}
              </span>
            </>
          ) : screening ? (
            <span className={`status-pill ${screening.quarantined_count > 0 ? "pill-warn" : "pill-neutral"}`}>
              Specs: {screening.passed_count} OK / {screening.quarantined_count} Hold
            </span>
          ) : null}

          <button
            className="btn btn-sm"
            style={{ background: "rgba(255,255,255,0.12)", color: "#fff", borderColor: "rgba(255,255,255,0.25)" }}
            onClick={() => setShowInspector((s) => !s)}
            title="Toggle Right Element Inspector"
          >
            <PanelRight size={14} />
          </button>
        </div>
      </header>

      {/* 3-Pane Body */}
      <div className="workspace-body">
        <ExplorerDock
          projects={catalog?.projects ?? []}
          activeProjectId={activeProjectId}
          loading={busyAction === "load"}
          snapshot={snapshot}
          selectedElementId={selectedElementId}
          onLoadProject={(id) => loadProject(id)}
          onSelectElement={handleSelectElement}
        />

        <main className="center-pane">
          <nav className="nav-tabs">
            <div className="nav-tab-list">
              {([
                ["overview", "Overview & TPMs", Activity],
                ["specs", "Specs & Quality", FileText],
                ["allocate", "Allocate & SysML", Hammer],
                ["diagrams", "Diagrams & Matrices", Network],
                ["audit", "Day-2 Audit & ECR Lab", ShieldCheck],
              ] as [MainTab, string, React.ElementType][]).map(([id, label, Icon]) => (
                <button
                  key={id}
                  className={`nav-tab ${activeTab === id ? "active" : ""}`}
                  onClick={() => setActiveTab(id)}
                >
                  <Icon size={14} /> {label}
                  {id === "specs" && (screening?.quarantined_count ?? 0) > 0 && (
                    <span className="chip chip-fail" style={{ padding: "0 6px", fontSize: 10 }}>
                      {screening?.quarantined_count}
                    </span>
                  )}
                  {id === "audit" && val && !val.passed && (
                    <span className="chip chip-fail" style={{ padding: "0 6px", fontSize: 10 }}>
                      {errCount}
                    </span>
                  )}
                </button>
              ))}
            </div>
            {busyAction && (
              <span className="chip" style={{ fontSize: 11 }}>Working ({busyAction})…</span>
            )}
          </nav>

          <div className="center-scroll">
            {toast && (
              <div className={`toast-bar toast-${toast.tone}`}>
                <span>{toast.text}</span>
                <button
                  style={{ background: "none", border: "none", cursor: "pointer", color: "inherit", padding: 2 }}
                  onClick={() => setToast(null)}
                >
                  <X size={14} />
                </button>
              </div>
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
                onUpdateGateItems={handleUpdateGateItems}
                onSealAndCompile={handleSealAndCompile}
                onDownload={handleDownload}
              />
            )}

            {activeTab === "diagrams" && (
              <DiagramsTab
                snapshot={snapshot}
                onSelectElement={handleSelectElement}
                onRefreshSvg={handleRefreshSvg}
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

        {showInspector && (
          <ElementInspector
            item={selectedInspectorItem}
            allElementIds={allElementIds}
            onNavigateElement={handleSelectElement}
            onClose={() => setShowInspector(false)}
          />
        )}
      </div>
    </div>
  );
};

export default App;
