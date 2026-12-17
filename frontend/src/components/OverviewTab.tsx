import React from "react";
import { Activity, AlertTriangle, CheckCircle2, Download, FileSpreadsheet, Gauge, ShieldCheck } from "lucide-react";
import type { MainTab, ModelSnapshot, ScreeningSummary } from "../types";

interface Props {
  snapshot: ModelSnapshot | null;
  screening: ScreeningSummary | null;
  hasGate: boolean;
  isApproved: boolean;
  onSelectElement: (id: string) => void;
  onJumpTab: (tab: MainTab) => void;
  onDownload: (fmt: "xlsx" | "html" | "bundled_sysml" | "libraries_zip") => void;
}

export const OverviewTab: React.FC<Props> = ({
  snapshot,
  screening,
  hasGate,
  isApproved,
  onSelectElement,
  onJumpTab,
  onDownload,
}) => {
  const val = snapshot?.validation;
  const errCount = val ? (val.error_count ?? val.findings.filter((f) => f.severity === "ERROR").length) : 0;
  const warnCount = val ? (val.warning_count ?? val.findings.filter((f) => f.severity === "WARNING").length) : 0;
  const semCount = val?.element_counts?.semantic ?? 0;
  const bndCount = val?.element_counts?.cameo_bundle_estimate ?? semCount;
  const fwdPct = val?.traceability_metrics?.forward_coverage_pct ?? 100;
  const revPct = val?.traceability_metrics?.backward_traceability_pct ?? 100;
  const heldCount = screening?.quarantined_count ?? 0;
  const passedCount = screening?.passed_count ?? 0;

  const srrTone = heldCount > 0 ? "warn" : passedCount > 0 ? "ok" : "";
  const sfrTone = isApproved ? "ok" : hasGate ? "warn" : "";
  const cdrTone = val ? (val.passed ? "ok" : "fail") : "";
  const trrTone = val ? (val.passed && fwdPct >= 100 ? "ok" : "fail") : "";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      {/* ISO/IEC/IEEE 15288 Technical Review Readiness Strip */}
      <div className="gate-grid">
        <div className={`gate-card ${srrTone}`} style={{ cursor: "pointer" }} onClick={() => onJumpTab("specs")}>
          <div className="gate-code">GATE 1 · SRR</div>
          <div className="gate-name">Requirements Baseline</div>
          <div className="gate-stat">
            {heldCount > 0 ? `${passedCount} ready, ${heldCount} on hold` : `${passedCount} specs cleared`}
          </div>
        </div>
        <div className={`gate-card ${sfrTone}`} style={{ cursor: "pointer" }} onClick={() => onJumpTab("allocate")}>
          <div className="gate-code">GATE 2 · SFR / PDR</div>
          <div className="gate-name">Allocation &amp; CCB Seal</div>
          <div className="gate-stat">{isApproved ? "SHA-256 baseline locked" : hasGate ? "Draft awaiting sign-off" : "Open Specs to extract"}</div>
        </div>
        <div className={`gate-card ${cdrTone}`} style={{ cursor: "pointer" }} onClick={() => onJumpTab("diagrams")}>
          <div className="gate-code">GATE 3 · CDR</div>
          <div className="gate-name">SysML v2 Synthesis</div>
          <div className="gate-stat">
            {val ? `${semCount} / 500 Cameo elements` : "Build deterministic SysML"}
          </div>
        </div>
        <div className={`gate-card ${trrTone}`} style={{ cursor: "pointer" }} onClick={() => onJumpTab("audit")}>
          <div className="gate-code">GATE 4 · TRR / SVR</div>
          <div className="gate-name">Formal V&amp;V Closure</div>
          <div className="gate-stat">
            {val ? (val.passed ? `${val.rule_summaries.length}/${val.rule_summaries.length} rules PASS` : `${errCount} blocking error(s)`) : "Awaiting model"}
          </div>
        </div>
      </div>

      {!snapshot ? (
        <div className="card">
          <div className="card-hdr">
            <span className="card-title"><Activity size={14} /> Active Draft Workspace</span>
          </div>
          <p style={{ margin: "0 0 12px", color: "#475569", lineHeight: 1.55 }}>
            You currently have a draft specification table loaded ({passedCount} ready, {heldCount} quarantined). Review &amp; fix quarantined rows in <strong>Specs &amp; Quality</strong>, or pick a compiled Reference Project in the left Explorer for a live walkthrough of TPM budgets, interactive IBD diagrams, and Day-2 ECR impact analysis.
          </p>
          <button className="btn btn-primary" onClick={() => onJumpTab("specs")}>
            Open Specs &amp; Quality Gate →
          </button>
        </div>
      ) : (
        <>
          {/* 4 Executive Engineering KPI Cards */}
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Verification Verdict</div>
              <div className={`kpi-value ${val!.passed ? "tone-ok" : "tone-fail"}`}>
                {val!.passed ? "PASS" : "FAIL"}
              </div>
              <div className="kpi-sub">
                {errCount} errors · {warnCount} warnings ({val!.rule_summaries.length} rules)
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Bidirectional Trace</div>
              <div className="kpi-value tone-blue">
                {fwdPct.toFixed(0)}% / {revPct.toFixed(0)}%
              </div>
              <div className="kpi-sub">Forward Req / Reverse Anti-Gold-Plate</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">TPM Budgets</div>
              <div className={`kpi-value ${snapshot.tpm_budgets.every((b) => b.passed) ? "tone-ok" : "tone-fail"}`}>
                {snapshot.tpm_budgets.filter((b) => b.passed).length} / {snapshot.tpm_budgets.length}
              </div>
              <div className="kpi-sub">Unit-aware rollups verified (MH-10)</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Cameo 2026x Budget</div>
              <div className={`kpi-value ${semCount <= 500 ? "tone-ok" : "tone-fail"}`}>
                {semCount} / 500
              </div>
              <div className="kpi-sub">Bundled est. {bndCount} elements</div>
            </div>
          </div>

          {/* Interactive TPM Budget & Margin Dashboard */}
          <div className="card">
            <div className="card-hdr">
              <span className="card-title"><Gauge size={14} /> Technical Performance Measures (TPM) &amp; Margin Rollups</span>
              <span style={{ fontSize: 11.5, color: "#64748b" }}>Click any budget bar to inspect constraint &amp; trace</span>
            </div>
            {snapshot.tpm_budgets.length === 0 ? (
              <div style={{ color: "#64748b", fontSize: 12.2 }}>No quantitative bound constraints in this model.</div>
            ) : (
              <div className="tpm-list">
                {snapshot.tpm_budgets.map((b) => {
                  const pct = b.utilization_pct !== null ? Math.min(100, Math.max(8, b.utilization_pct)) : b.passed ? 75 : 100;
                  return (
                    <div key={b.id} className="tpm-item" onClick={() => onSelectElement(b.id)}>
                      <div className="tpm-row">
                        <span className="tpm-name">{b.constraint}</span>
                        <span className={`chip ${b.tone === "ok" ? "chip-ok" : b.tone === "warn" ? "chip-warn" : "chip-fail"}`}>
                          {b.passed ? (b.tone === "warn" ? "TIGHT" : "PASS") : "OVER"}
                        </span>
                      </div>
                      <div className="tpm-track">
                        <div className={`tpm-fill ${b.tone}`} style={{ width: `${pct}%` }} />
                      </div>
                      <div className="tpm-foot">
                        <span className="mono">{b.actual} {b.operator} {b.limit}</span>
                        <span>Margin: <strong>{b.margin}</strong> {b.traced_req_id ? `· ${b.traced_req_id}` : ""}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Active Diagnostics OR Clean Readiness + 1-Click Deliverables */}
          <div className="split-2">
            <div className="card">
              <div className="card-hdr">
                <span className="card-title">
                  {val!.findings.length > 0 ? <AlertTriangle size={14} color="#dc2626" /> : <ShieldCheck size={14} color="#16a34a" />}
                  {val!.findings.length > 0 ? `Open Diagnostics (${val!.findings.length})` : "Verification Gate Status"}
                </span>
                <button className="btn btn-sm" onClick={() => onJumpTab("audit")}>Open Audit &amp; ECR Lab →</button>
              </div>
              {val!.findings.length === 0 ? (
                <div style={{ display: "flex", alignItems: "center", gap: 10, color: "#15803d", fontSize: 12.5 }}>
                  <CheckCircle2 size={20} />
                  <span>
                    All {val!.rule_summaries.length} OMG SysML v2, port conjugation, DAL-A redundancy, math rollup, and traceability checks passed cleanly.
                  </span>
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  {val!.findings.slice(0, 6).map((f, idx) => (
                    <div
                      key={idx}
                      style={{ padding: "7px 10px", background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 6, fontSize: 12, color: "#7f1d1d", cursor: "pointer" }}
                      onClick={() => {
                        const shortEl = f.element.split("::").pop() || f.element;
                        if (snapshot.elements[shortEl]) onSelectElement(shortEl);
                      }}
                    >
                      <strong>[{f.rule_id}]</strong> {f.message}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="card">
              <div className="card-hdr">
                <span className="card-title"><Download size={14} /> Ready-to-Import Engineering Deliverables</span>
              </div>
              <p style={{ margin: "0 0 10px", fontSize: 12, color: "#475569", lineHeight: 1.5 }}>
                Export verified artifacts generated deterministically from the validated Open-MBEE SysML v2 AST for CATIA Magic 2026x import or engineering review boards.
              </p>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(175px, 1fr))", gap: 8 }}>
                <button className="btn btn-primary" onClick={() => onDownload("bundled_sysml")}>
                  <Download size={14} /> Cameo Bundle (.sysml)
                </button>
                <button className="btn" onClick={() => onDownload("xlsx")}>
                  <FileSpreadsheet size={14} /> 4-Sheet Excel (.xlsx)
                </button>
                <button className="btn" onClick={() => onDownload("html")}>
                  <Download size={14} /> Standalone HTML Report
                </button>
                <button className="btn" onClick={() => onDownload("libraries_zip")}>
                  <Download size={14} /> Shared Libraries (.zip)
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
