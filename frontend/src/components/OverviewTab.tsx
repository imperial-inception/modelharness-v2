import React from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Gauge,
  ShieldCheck,
} from "lucide-react";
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

  const gates: {
    code: string;
    name: string;
    stat: string;
    tone: string;
    tab: MainTab;
    num: string;
  }[] = [
    {
      code: "SRR",
      name: "Requirements Baseline",
      stat: heldCount > 0 ? `${passedCount} ready · ${heldCount} on hold` : `${passedCount} specs cleared`,
      tone: srrTone,
      tab: "specs",
      num: "1",
    },
    {
      code: "SFR / PDR",
      name: "Allocation & CCB Seal",
      stat: isApproved ? "SHA-256 baseline locked" : hasGate ? "Draft awaiting sign-off" : "Open Specs to extract",
      tone: sfrTone,
      tab: "allocate",
      num: "2",
    },
    {
      code: "CDR",
      name: "SysML v2 Synthesis",
      stat: val ? `${semCount} semantic · ${bndCount} bundled` : "Build deterministic SysML",
      tone: cdrTone,
      tab: "diagrams",
      num: "3",
    },
    {
      code: "TRR / SVR",
      name: "Formal V&V Closure",
      stat: val
        ? val.passed
          ? `${val.rule_summaries.length}/${val.rule_summaries.length} rules verified`
          : `${errCount} blocking error(s)`
        : "Awaiting model",
      tone: trrTone,
      tab: "audit",
      num: "4",
    },
  ];

  return (
    <div className="stack">
      {/* Unified ISO/IEC/IEEE 15288 Lifecycle Gate Stepper */}
      <nav className="stepper-bar" aria-label="ISO 15288 Technical Review Gates">
        {gates.map((g) => (
          <button
            key={g.code}
            type="button"
            className={`stepper-step ${g.tone}`}
            onClick={() => onJumpTab(g.tab)}
            title={`Jump to ${g.name}`}
          >
            <span className="stepper-badge">
              {g.tone === "ok" ? <Check size={14} strokeWidth={2.6} /> : g.num}
            </span>
            <span className="stepper-meta">
              <div className="stepper-kicker">GATE {g.num} · {g.code}</div>
              <div className="stepper-name">{g.name}</div>
              <div className="stepper-stat">{g.stat}</div>
            </span>
          </button>
        ))}
      </nav>

      {!snapshot ? (
        <div className="card">
          <div className="card-hdr">
            <span className="card-title"><Activity size={15} color="var(--accent)" /> Active Draft Workspace</span>
          </div>
          <p style={{ margin: "0 0 14px", color: "var(--text-secondary)", lineHeight: 1.6 }}>
            A draft specification table is loaded ({passedCount} cleared, {heldCount} quarantined). Resolve quarantined items in <strong>Specs &amp; Quality</strong> before extraction, or select the flagship <strong>Common Core Avionics</strong> project on the left for a full architecture walkthrough.
          </p>
          <button type="button" className="btn btn-primary" onClick={() => onJumpTab("specs")}>
            Open Specs &amp; Quality Gate <ArrowRight size={14} />
          </button>
        </div>
      ) : (
        <>
          {/* 4 High-Contrast Executive KPI Cards */}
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
              <div className="kpi-sub">Forward Req · Reverse Anti-Gold-Plate</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">TPM Budgets</div>
              <div className={`kpi-value ${snapshot.tpm_budgets.every((b) => b.passed) ? "tone-ok" : "tone-fail"}`}>
                {snapshot.tpm_budgets.filter((b) => b.passed).length} / {snapshot.tpm_budgets.length}
              </div>
              <div className="kpi-sub">Unit-aware SI &amp; affine rollups (MH-10)</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Cameo 2026x Cap</div>
              <div className={`kpi-value ${semCount <= 500 ? "tone-ok" : "tone-fail"}`}>
                {semCount} <span style={{ fontSize: 15, fontWeight: 600, color: "var(--text-muted)" }}>/ 500</span>
              </div>
              <div className="kpi-sub">Bundled estimate: {bndCount} elements</div>
            </div>
          </div>

          {/* Interactive TPM Budget & Margin Rollups */}
          <div className="card">
            <div className="card-hdr">
              <span className="card-title"><Gauge size={16} color="var(--accent)" /> Technical Performance Measures (TPM)</span>
              <span className="card-subtitle">Select any budget bar to inspect its constraint &amp; trace</span>
            </div>
            {snapshot.tpm_budgets.length === 0 ? (
              <div style={{ color: "var(--text-muted)", fontSize: 12.4 }}>No quantitative bound constraints in this model.</div>
            ) : (
              <div className="tpm-list">
                {snapshot.tpm_budgets.map((b) => {
                  const pct = b.utilization_pct !== null ? Math.min(100, Math.max(8, b.utilization_pct)) : b.passed ? 75 : 100;
                  return (
                    <div
                      key={b.id}
                      className="tpm-item"
                      role="button"
                      tabIndex={0}
                      onClick={() => onSelectElement(b.id)}
                      onKeyDown={(e) => e.key === "Enter" && onSelectElement(b.id)}
                    >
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
                        <span>Margin: <strong style={{ color: "var(--text-primary)" }}>{b.margin}</strong> {b.traced_req_id ? `· ${b.traced_req_id}` : ""}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Readiness & Deliverables */}
          <div className="split-2">
            <div className="card">
              <div className="card-hdr">
                <span className="card-title">
                  {val!.findings.length > 0 ? <AlertTriangle size={16} color="#dc2626" /> : <ShieldCheck size={16} color="#16a34a" />}
                  {val!.findings.length > 0 ? `Open Diagnostics (${val!.findings.length})` : "Verification Gate Status"}
                </span>
                <button type="button" className="btn btn-sm" onClick={() => onJumpTab("audit")}>
                  Audit &amp; ECR Lab <ArrowRight size={13} />
                </button>
              </div>
              {val!.findings.length === 0 ? (
                <div style={{ display: "flex", alignItems: "flex-start", gap: 11, color: "var(--ok-fg)", fontSize: 12.6, lineHeight: 1.55 }}>
                  <CheckCircle2 size={20} style={{ flexShrink: 0, marginTop: 1 }} />
                  <span>
                    All {val!.rule_summaries.length} OMG SysML v2 syntax, deep reference, port conjugation, DAL-A redundancy, unit-aware math, and traceability checks passed with zero defects.
                  </span>
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
                  {val!.findings.slice(0, 6).map((f, idx) => (
                    <div
                      key={idx}
                      role="button"
                      tabIndex={0}
                      style={{
                        padding: "9px 11px",
                        background: "var(--fail-bg)",
                        border: "1px solid var(--fail-bd)",
                        borderRadius: 7,
                        fontSize: 12.2,
                        color: "var(--fail-fg)",
                        cursor: "pointer",
                      }}
                      onClick={() => {
                        const shortEl = f.element.split("::").pop() || f.element;
                        if (snapshot.elements[shortEl]) onSelectElement(shortEl);
                      }}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          const shortEl = f.element.split("::").pop() || f.element;
                          if (snapshot.elements[shortEl]) onSelectElement(shortEl);
                        }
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
                <span className="card-title"><Download size={16} color="var(--accent)" /> Engineering Deliverables</span>
              </div>
              <p style={{ margin: "0 0 14px", fontSize: 12.3, color: "var(--text-secondary)", lineHeight: 1.55 }}>
                Deterministic exports generated directly from the validated Open-MBEE SysML v2 AST for CATIA Magic 2026x import or CCB review packages.
              </p>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(175px, 1fr))", gap: 9 }}>
                <button type="button" className="btn btn-primary" onClick={() => onDownload("bundled_sysml")}>
                  <Download size={14} /> Cameo Bundle (.sysml)
                </button>
                <button type="button" className="btn" onClick={() => onDownload("xlsx")}>
                  <FileSpreadsheet size={14} /> 4-Sheet Excel (.xlsx)
                </button>
                <button type="button" className="btn" onClick={() => onDownload("html")}>
                  <Download size={14} /> Standalone HTML
                </button>
                <button type="button" className="btn" onClick={() => onDownload("libraries_zip")}>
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
