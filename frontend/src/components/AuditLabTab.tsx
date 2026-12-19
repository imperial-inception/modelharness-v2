import React, { useEffect, useRef, useState } from "react";
import { AlertTriangle, FileUp, Flame, FolderSync, GitCompare, Play, RotateCcw, ShieldAlert, ShieldCheck, Zap } from "lucide-react";
import type { DiffResponse, FaultSample, ModelSnapshot, WhatIfResponse } from "../types";

type SubMode = "audit" | "whatif" | "diff" | "watch";

interface Props {
  snapshot: ModelSnapshot | null;
  activeCsvText: string;
  faultSamples: FaultSample[];
  whatIfResult: WhatIfResponse | null;
  diffResult: DiffResponse | null;
  busyAction: string | null;
  onRunAudit: (opts: { model_key?: string; sysml_text?: string; profile: "general" | "strict" }) => void;
  onRunWhatIf: (opts: { edited_req_id?: string; edited_req_text?: string; disable_switch?: string }) => void;
  onRunDiff: (oldKey: string, newKey: string) => void;
  onScanWatchDir: (directory: string, profile: "general" | "strict") => Promise<{ latestName?: string; count: number }>;
  onSelectElement: (id: string) => void;
}

export const AuditLabTab: React.FC<Props> = ({
  snapshot,
  faultSamples,
  whatIfResult,
  diffResult,
  busyAction,
  onRunAudit,
  onRunWhatIf,
  onRunDiff,
  onScanWatchDir,
  onSelectElement,
}) => {
  const [sub, setSub] = useState<SubMode>("audit");
  const [targetKey, setTargetKey] = useState<string>("fault:broken_mh03_backwards_conjugation.sysml");
  const [profile, setProfile] = useState<"general" | "strict">("general");
  const uploadRef = useRef<HTMLInputElement>(null);

  // What-If ECR state
  const reqs = snapshot?.tree.requirements ?? [];
  const switches = (snapshot?.tree.physical ?? []).filter((p) => p.is_switch);
  const [ecrReqId, setEcrReqId] = useState<string>("");
  const [ecrText, setEcrText] = useState<string>("");
  const [disableSw, setDisableSw] = useState<string>("ACS_B");

  // Sync ECR editor when model or requirement changes
  const activeEcrReq = reqs.find((r) => r.id === ecrReqId) ?? reqs[0] ?? null;
  useEffect(() => {
    if (activeEcrReq && activeEcrReq.id !== ecrReqId) {
      setEcrReqId(activeEcrReq.id);
      setEcrText(activeEcrReq.doc_text);
    } else if (activeEcrReq && !ecrText) {
      setEcrText(activeEcrReq.doc_text);
    }
  }, [activeEcrReq?.id]);

  // Diff state
  const [diffOld, setDiffOld] = useState("pilot1");
  const [diffNew, setDiffNew] = useState("fault:broken_mh03_backwards_conjugation.sysml");

  // Cameo Watch state
  const [watchDir, setWatchDir] = useState("outputs");
  const [autoWatch, setAutoWatch] = useState(false);
  const [watchInfo, setWatchInfo] = useState<string>("");

  useEffect(() => {
    if (!autoWatch || !watchDir.trim()) return;
    const timer = setInterval(async () => {
      try {
        const res = await onScanWatchDir(watchDir, profile);
        setWatchInfo(`Auto-synced (${new Date().toLocaleTimeString()}): ${res.latestName || "no .sysml found"} (${res.count} files)`);
      } catch {
        // ignore transient polling error
      }
    }, 4000);
    return () => clearInterval(timer);
  }, [autoWatch, watchDir, profile]);

  const modelChoices = [
    { key: "pilot3", label: "Pilot 3 — Common Core Avionics (8 LRUs)" },
    { key: "pilot2", label: "Pilot 2 — ARINC 664 IMA Platform" },
    { key: "pilot1", label: "Pilot 1 — Flight Alert (FMC -> CAS)" },
    ...faultSamples.map((f) => ({ key: f.key, label: `Fault Sample: ${f.name}` })),
  ];

  const applyTightenLatencyPreset = () => {
    if (!activeEcrReq) return;
    const next = activeEcrReq.doc_text.replace(/\b\d+(\.\d+)?\s*ms\b/i, "40 ms");
    setEcrText(next !== activeEcrReq.doc_text ? next : `${activeEcrReq.doc_text} (tightened to 40 ms)`);
  };

  return (
    <div className="stack">
      <div className="sub-pills" role="tablist" aria-label="Audit and ECR Lab Modes">
        <button type="button" role="tab" aria-selected={sub === "audit"} className={`sub-pill ${sub === "audit" ? "active" : ""}`} onClick={() => setSub("audit")}>
          Read-Only 14-Rule Audit
        </button>
        <button type="button" role="tab" aria-selected={sub === "whatif"} className={`sub-pill ${sub === "whatif" ? "active" : ""}`} onClick={() => setSub("whatif")}>
          What-If ECR &amp; SPOF Lab
        </button>
        <button type="button" role="tab" aria-selected={sub === "diff"} className={`sub-pill ${sub === "diff" ? "active" : ""}`} onClick={() => setSub("diff")}>
          10-Bucket AST Diff
        </button>
        <button type="button" role="tab" aria-selected={sub === "watch"} className={`sub-pill ${sub === "watch" ? "active" : ""}`} onClick={() => setSub("watch")}>
          Cameo Folder Watch
        </button>
      </div>

      {/* 1. READ-ONLY AUDIT */}
      {sub === "audit" && (
        <>
          <div className="card" style={{ padding: "14px 16px" }}>
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 10 }}>
              <select className="field-select" aria-label="Target model or fault sample" style={{ flex: 1, minWidth: 260 }} value={targetKey} onChange={(e) => setTargetKey(e.target.value)}>
                {modelChoices.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
              </select>
              <select className="field-select" aria-label="Validation profile" style={{ width: 170 }} value={profile} onChange={(e) => setProfile(e.target.value as "general" | "strict")}>
                <option value="general">General (Any Cameo)</option>
                <option value="strict">Strict (+ Provenance)</option>
              </select>
              <button type="button" className="btn btn-primary" disabled={!!busyAction} onClick={() => onRunAudit({ model_key: targetKey, profile })}>
                <Play size={14} /> {busyAction === "audit" ? "Auditing…" : "Run Validation"}
              </button>
              <input
                ref={uploadRef}
                type="file"
                accept=".sysml"
                style={{ display: "none" }}
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  if (f) onRunAudit({ sysml_text: await f.text(), profile });
                  e.target.value = "";
                }}
              />
              <button type="button" className="btn" onClick={() => uploadRef.current?.click()}>
                <FileUp size={14} /> Upload Cameo .sysml
              </button>
            </div>
          </div>

          {snapshot && (
            <>
              {snapshot.validation.findings.length > 0 && (
                <div className="card" style={{ borderColor: "var(--fail-bd)" }}>
                  <div className="card-hdr">
                    <span className="card-title" style={{ color: "var(--fail-fg)" }}>
                      <ShieldAlert size={16} color="var(--fail-fg)" /> Active Diagnostics ({snapshot.validation.findings.length})
                    </span>
                    <span className="card-subtitle">Click a finding to inspect the element</span>
                  </div>
                  <div className="table-wrap">
                    <table className="se-table">
                      <thead>
                        <tr>
                          <th style={{ width: 105 }}>Severity</th>
                          <th style={{ width: 80 }}>Rule</th>
                          <th style={{ width: 220 }}>Element</th>
                          <th>Diagnostic Details</th>
                        </tr>
                      </thead>
                      <tbody>
                        {snapshot.validation.findings.map((f, idx) => (
                          <tr
                            key={idx}
                            className="clickable"
                            onClick={() => {
                              const shortEl = f.element.split("::").pop() || f.element;
                              if (snapshot.elements[shortEl]) onSelectElement(shortEl);
                            }}
                          >
                            <td><span className={`chip ${f.severity === "WARNING" ? "chip-warn" : "chip-fail"}`}>{f.severity}</span></td>
                            <td className="mono" style={{ fontWeight: 700 }}>{f.rule_id}</td>
                            <td className="mono" style={{ overflowWrap: "anywhere" }}>{f.element}</td>
                            <td>{f.message}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <div className="card">
                <div className="card-hdr">
                  <span className="card-title">
                    <ShieldCheck size={16} color={snapshot.validation.passed ? "#16a34a" : "#dc2626"} />
                    Rule Verification Matrix — {snapshot.package_name}
                  </span>
                  <span className="chip">{snapshot.validation.profile} profile</span>
                </div>
                <div className="table-wrap">
                  <table className="se-table">
                    <thead>
                      <tr>
                        <th style={{ width: 78 }}>Rule</th>
                        <th style={{ width: 260 }}>Engineering Verification Check</th>
                        <th style={{ width: 92 }}>Status</th>
                        <th style={{ width: 65 }}>Err</th>
                        <th style={{ width: 65 }}>Warn</th>
                        <th>Notes</th>
                      </tr>
                    </thead>
                    <tbody>
                      {snapshot.validation.rule_summaries.map((r) => (
                        <tr key={r.rule_id}>
                          <td className="mono" style={{ fontWeight: 700 }}>{r.rule_id}</td>
                          <td>{r.name}</td>
                          <td>
                            <span className={`chip ${r.status === "PASS" ? "chip-ok" : r.status === "FAIL" ? "chip-fail" : "chip-warn"}`}>
                              {r.status}
                            </span>
                          </td>
                          <td className="mono">{r.error_count}</td>
                          <td className="mono">{r.warning_count}</td>
                          <td style={{ color: "var(--text-secondary)" }}>{r.notes || "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </>
      )}

      {/* 2. INTERACTIVE WHAT-IF ECR & SPOF SIMULATOR */}
      {sub === "whatif" && (
        <div className="stack">
          <div className="split-2">
            {/* Spec Drift ECR */}
            <div className="card">
              <div className="card-hdr">
                <span className="card-title"><Zap size={16} color="#d97706" /> Engineering Change Request (ECR) What-If</span>
              </div>
              <p style={{ margin: "0 0 12px", fontSize: 12.2, color: "var(--text-secondary)", lineHeight: 1.55 }}>
                Test a requirement threshold change to preview <strong>Suspect Links</strong>, <strong>Word Diff</strong>, <strong>Proposed Budget Margin</strong>, and <strong>V&amp;V Re-Test Blast Radius</strong> safely before touching Cameo.
              </p>
              <label className="field-label">Requirement to Modify</label>
              <select
                className="field-select mono"
                style={{ marginBottom: 10 }}
                value={activeEcrReq?.id ?? ""}
                onChange={(e) => {
                  setEcrReqId(e.target.value);
                  const found = reqs.find((r) => r.id === e.target.value);
                  if (found) setEcrText(found.doc_text);
                }}
              >
                {reqs.map((r) => <option key={r.id} value={r.id}>{r.id} — {r.name}</option>)}
              </select>

              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 4 }}>
                <label className="field-label" style={{ marginBottom: 0 }}>Proposed Revised Specification Text</label>
                <div style={{ display: "flex", gap: 6 }}>
                  <button type="button" className="btn btn-ghost btn-sm" style={{ padding: "2px 7px", fontSize: 11 }} onClick={applyTightenLatencyPreset}>
                    Preset: Tighten to 40 ms
                  </button>
                  {activeEcrReq && ecrText !== activeEcrReq.doc_text && (
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      style={{ padding: "2px 7px", fontSize: 11 }}
                      onClick={() => setEcrText(activeEcrReq.doc_text)}
                    >
                      <RotateCcw size={11} /> Reset
                    </button>
                  )}
                </div>
              </div>
              <textarea className="field-textarea" value={ecrText} onChange={(e) => setEcrText(e.target.value)} />
              <div style={{ marginTop: 12, display: "flex", gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={!activeEcrReq || !!busyAction}
                  onClick={() => onRunWhatIf({ edited_req_id: activeEcrReq?.id, edited_req_text: ecrText })}
                >
                  <Zap size={14} /> {busyAction === "whatif" ? "Simulating…" : "Simulate ECR Impact"}
                </button>
              </div>
            </div>

            {/* Switch Failure SPOF Drill */}
            <div className="card">
              <div className="card-hdr">
                <span className="card-title"><Flame size={16} color="#dc2626" /> DAL-A Switch Outage Drill (MH-09)</span>
              </div>
              <p style={{ margin: "0 0 12px", fontSize: 12.2, color: "var(--text-secondary)", lineHeight: 1.55 }}>
                Simulate losing a redundant network switch in an isolated model copy to verify <strong>MH-09</strong> flags single-point-of-failure collapse on DAL-A/B flows while leaving DAL-D traffic exempt.
              </p>
              <label className="field-label">Switch to Fail / Remove</label>
              <select className="field-select mono" style={{ marginBottom: 14 }} value={disableSw} onChange={(e) => setDisableSw(e.target.value)}>
                {switches.length > 0 ? (
                  switches.map((sw) => <option key={sw.id} value={sw.switch_id || sw.name}>{sw.switch_id || sw.name} ({sw.name})</option>)
                ) : (
                  <>
                    <option value="ACS_B">ACS_B</option>
                    <option value="ACS_A">ACS_A</option>
                  </>
                )}
              </select>
              <button
                type="button"
                className="btn btn-danger"
                disabled={!snapshot || !!busyAction}
                onClick={() => onRunWhatIf({ disable_switch: disableSw })}
              >
                <Flame size={14} /> Simulate Switch Outage
              </button>
            </div>
          </div>

          {whatIfResult && (
            <div className="card" style={{ borderLeft: `4px solid ${whatIfResult.validation.passed ? "#16a34a" : "#dc2626"}` }}>
              <div className="card-hdr">
                <span className="card-title">
                  <AlertTriangle size={16} color={whatIfResult.validation.passed ? "#16a34a" : "#dc2626"} />
                  What-If Simulation Results — {whatIfResult.validation.passed ? "PASS" : `IMPACT DETECTED (${whatIfResult.validation.findings.length} Findings)`}
                </span>
              </div>

              {whatIfResult.switch_drill_note && (
                <div className="toast-bar toast-fail">{whatIfResult.switch_drill_note}</div>
              )}

              {whatIfResult.word_diff.length > 0 && (
                <div style={{ padding: 12, background: "var(--bg-subtle)", border: "1px solid var(--border-soft)", borderRadius: 8, marginBottom: 12, lineHeight: 1.75 }}>
                  <div className="field-label">Requirement Word Diff</div>
                  {whatIfResult.word_diff.map((tok, i) => (
                    <span key={i} className={tok.op === "del" ? "diff-del" : tok.op === "add" ? "diff-add" : ""}>
                      {tok.text}{" "}
                    </span>
                  ))}
                </div>
              )}

              {whatIfResult.proposed_budget_impact.length > 0 && (
                <div style={{ marginBottom: 12 }}>
                  <div className="field-label">Proposed Budget Margin Preview</div>
                  {whatIfResult.proposed_budget_impact.map((pb, i) => (
                    <div key={i} className={`toast-bar ${pb.passed ? "toast-ok" : "toast-fail"}`} style={{ marginBottom: 6 }}>
                      <span className="mono">
                        <strong>{pb.constraint}</strong>: Actual {pb.actual} vs. Proposed {pb.new_limit} (was {pb.old_limit}) → New Margin: <strong>{pb.new_margin}</strong>
                      </span>
                      <span className={`chip ${pb.passed ? "chip-ok" : "chip-fail"}`}>{pb.passed ? "PASS" : "BUDGET EXCEEDED"}</span>
                    </div>
                  ))}
                </div>
              )}

              {whatIfResult.blast_radius && (
                <div style={{ padding: 12, background: "var(--warn-bg)", border: "1px solid var(--warn-bd)", borderRadius: 8, marginBottom: 12 }}>
                  <div style={{ fontWeight: 700, color: "var(--warn-fg)", fontSize: 12.4, marginBottom: 6 }}>
                    Transitive Downstream V&amp;V Blast Radius ({whatIfResult.blast_radius.total_impacted_items} Impacted Elements)
                  </div>
                  <div style={{ fontSize: 12.2, lineHeight: 1.7, color: "var(--text-primary)" }}>
                    <strong>Impacted Requirements:</strong> <span className="mono">{whatIfResult.blast_radius.impacted_requirements.join(", ") || "None"}</span><br />
                    <strong>Impacted LRUs / Blocks:</strong> <span className="mono">{whatIfResult.blast_radius.impacted_parts.join(", ") || "None"}</span><br />
                    <strong>V&amp;V Cases to Re-Run ({whatIfResult.blast_radius.verification_cases_to_rerun.length}):</strong>{" "}
                    <span className="mono">
                      {whatIfResult.blast_radius.verification_cases_to_rerun.map((v) => `${v.verifier} [${v.req_id}/${v.method}]`).join(", ") || "None"}
                    </span>
                  </div>
                </div>
              )}

              {whatIfResult.validation.findings.length > 0 && (
                <div className="table-wrap">
                  <table className="se-table">
                    <thead><tr><th style={{ width: 90 }}>Rule</th><th style={{ width: 200 }}>Element</th><th>Finding</th></tr></thead>
                    <tbody>
                      {whatIfResult.validation.findings.map((f, i) => (
                        <tr key={i}>
                          <td className="mono" style={{ fontWeight: 700 }}>{f.rule_id}</td>
                          <td className="mono">{f.element}</td>
                          <td>{f.message}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* 3. 10-BUCKET SEMANTIC DIFF */}
      {sub === "diff" && (
        <div className="card">
          <div className="card-hdr"><span className="card-title"><GitCompare size={16} color="var(--accent)" /> 10-Bucket Plain-English AST Semantic Diff</span></div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center", marginBottom: 14 }}>
            <select className="field-select" aria-label="Baseline model" style={{ flex: 1, minWidth: 230 }} value={diffOld} onChange={(e) => setDiffOld(e.target.value)}>
              {modelChoices.map((m) => <option key={m.key} value={m.key}>Baseline: {m.label}</option>)}
            </select>
            <select className="field-select" aria-label="Revised model" style={{ flex: 1, minWidth: 230 }} value={diffNew} onChange={(e) => setDiffNew(e.target.value)}>
              {modelChoices.map((m) => <option key={m.key} value={m.key}>Revised: {m.label}</option>)}
            </select>
            <button type="button" className="btn btn-primary" disabled={!!busyAction} onClick={() => onRunDiff(diffOld, diffNew)}>
              <GitCompare size={14} /> Compare Models
            </button>
          </div>
          {diffResult && (
            !diffResult.diff.has_changes ? (
              <div className="toast-bar toast-ok">No semantic differences detected between the two SysML v2 ASTs.</div>
            ) : (
              <div className="table-wrap">
                <table className="se-table">
                  <thead><tr><th style={{ width: 115 }}>Change</th><th style={{ width: 145 }}>Category</th><th>Plain-English Engineering Summary</th></tr></thead>
                  <tbody>
                    {diffResult.diff.changes.map((c, idx) => (
                      <tr key={idx}>
                        <td>
                          <span className={`chip ${c.change_type.includes("add") ? "chip-ok" : c.change_type.includes("rem") ? "chip-fail" : "chip-warn"}`}>
                            {c.change_type.toUpperCase()}
                          </span>
                        </td>
                        <td className="mono">{c.category}</td>
                        <td>{c.summary}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          )}
        </div>
      )}

      {/* 4. CAMEO FOLDER WATCH SIDECAR */}
      {sub === "watch" && (
        <div className="card">
          <div className="card-hdr"><span className="card-title"><FolderSync size={16} color="var(--accent)" /> CATIA Magic / Cameo Export Folder Sidecar</span></div>
          <p style={{ margin: "0 0 12px", fontSize: 12.3, color: "var(--text-secondary)", lineHeight: 1.6 }}>
            Point to any local folder where you save <code>File &gt; Export &gt; SysML v2 Textual File</code> from CATIA Magic 2026x. ModelHarness automatically audits the newest <code>.sysml</code> file read-only without touching Cameo diagrams.
          </p>
          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            <input className="field-input mono" style={{ flex: 1, minWidth: 260 }} value={watchDir} onChange={(e) => setWatchDir(e.target.value)} placeholder="e.g., outputs or C:\CameoExports" />
            <button
              type="button"
              className="btn btn-primary"
              onClick={async () => {
                const res = await onScanWatchDir(watchDir, profile);
                setWatchInfo(`Scanned: ${res.latestName || "no .sysml found"} (${res.count} files)`);
              }}
            >
              <FolderSync size={14} /> Scan Now
            </button>
            <button type="button" className={`btn ${autoWatch ? "btn-danger" : ""}`} onClick={() => setAutoWatch((w) => !w)}>
              {autoWatch ? "Stop Auto-Watch (4s)" : "Start Live Auto-Watch"}
            </button>
          </div>
          {watchInfo && <div className="toast-bar toast-info" style={{ marginTop: 12, marginBottom: 0 }}>{watchInfo}</div>}
        </div>
      )}
    </div>
  );
};
