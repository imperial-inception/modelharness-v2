import React, { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Download, Hammer, Lock, Plus, Repeat, RotateCcw, ShieldCheck } from "lucide-react";
import type { GateItem, GateState, GateTables, ModelSnapshot } from "../types";
import { SysmlCodeViewer } from "./SysmlCodeViewer";

type TableGroup = "architecture_rows" | "interface_rows" | "budget_rows" | "anatomy_rows";

const SCHEMAS: Record<TableGroup, { label: string; cols: string[] }> = {
  architecture_rows: {
    label: "Blocks, Functions & Modes",
    cols: ["Element Kind", "Name", "Boundary Role", "Base Type", "Hosted In / Allocated To", "Latency (ms)", "Mass (kg)", "Power (W)"],
  },
  interface_rows: {
    label: "Ports & Redundancy Fabric",
    cols: ["Flow ID", "Source (Base Port)", "Target (~Conjugated Port)", "Signal / Payload", "Port Type", "Assurance", "Switch A", "Switch B"],
  },
  budget_rows: {
    label: "Parametric Budgets",
    cols: ["Budget Name", "Metric", "Operator", "Limit", "Unit", "Contributing Elements"],
  },
  anatomy_rows: {
    label: "Anatomy Slots",
    cols: ["Category", "Spec Tier", "Anatomy Slot", "Extracted Value"],
  },
};

interface Props {
  gate: GateState | null;
  snapshot: ModelSnapshot | null;
  selectedElementId: string | null;
  busyAction: string | null;
  compileError?: string | null;
  canRevert?: boolean;
  onClearCompileError?: () => void;
  onUpdateGateItems: (items: GateItem[], markDirty: boolean) => void;
  onRevertGateItems?: () => void;
  onSealAndCompile: (reviewer: string, rationale: string, verifyRepeatability: boolean) => void;
  onDownload: (fmt: "bundled_sysml" | "modular_sysml" | "libraries_zip") => void;
}

export const AllocateTab: React.FC<Props> = ({
  gate,
  snapshot,
  selectedElementId,
  busyAction,
  compileError,
  canRevert,
  onClearCompileError,
  onUpdateGateItems,
  onRevertGateItems,
  onSealAndCompile,
  onDownload,
}) => {
  const [selectedRid, setSelectedRid] = useState<string>("");
  const [group, setGroup] = useState<TableGroup>("architecture_rows");
  const [reviewer, setReviewer] = useState("lead_systems_eng");
  const [approvalNote, setApprovalNote] = useState("Verified functional-to-physical allocations, ~port conjugation & TPM budgets.");

  const items = gate?.items ?? [];
  const activeItem = useMemo(() => {
    if (!items.length) return null;
    return items.find((i) => i.req_id === selectedRid) ?? items[0];
  }, [items, selectedRid]);

  const editedCount = items.filter((i) => i.edited).length;
  const isDirty = editedCount > 0;

  if (!gate || !activeItem) {
    return (
      <div className="card">
        <div className="card-hdr"><span className="card-title"><Hammer size={15} color="var(--accent)" /> Architecture Allocation Studio</span></div>
        <p style={{ margin: 0, color: "var(--text-secondary)", lineHeight: 1.6 }}>
          Select a Reference Project from the left Explorer, or run <strong>Extract Architecture</strong> from <strong>Specs &amp; Quality</strong> to review and edit functional-to-physical allocations before deterministic SysML v2 synthesis.
        </p>
      </div>
    );
  }

  const schema = SCHEMAS[group];
  const activeRows = (activeItem.tables[group] ?? []) as Record<string, unknown>[];

  const updateCell = (rowIdx: number, col: string, value: string) => {
    const nextItems = items.map((it) => {
      if (it.req_id !== activeItem.req_id) return it;
      const nextRows = [...(it.tables[group] ?? [])];
      nextRows[rowIdx] = { ...nextRows[rowIdx], [col]: col === "Limit" ? Number(value) || 0 : value };
      return {
        ...it,
        edited: true,
        override_rationale: it.override_rationale || "Updated allocation in ModelHarness Studio",
        tables: { ...it.tables, [group]: nextRows } as GateTables,
      };
    });
    onUpdateGateItems(nextItems, true);
  };

  const addEmptyRow = () => {
    const blank: Record<string, unknown> = {};
    schema.cols.forEach((c) => (blank[c] = c === "Limit" ? 0 : ""));
    if (group === "architecture_rows") {
      blank["Element Kind"] = "Physical Subsystem / Actor";
      blank["Boundary Role"] = "internal";
      blank["Base Type"] = "LRU";
    } else if (group === "budget_rows") {
      blank["Operator"] = "<=";
      blank["Unit"] = "ms";
    }
    const nextItems = items.map((it) =>
      it.req_id !== activeItem.req_id
        ? it
        : {
            ...it,
            edited: true,
            override_rationale: it.override_rationale || "Added row in ModelHarness Studio",
            tables: { ...it.tables, [group]: [...(it.tables[group] ?? []), blank] } as GateTables,
          }
    );
    onUpdateGateItems(nextItems, true);
  };

  const updateRationale = (val: string) => {
    const nextItems = items.map((it) => (it.req_id === activeItem.req_id ? { ...it, override_rationale: val } : it));
    onUpdateGateItems(nextItems, isDirty);
  };

  return (
    <div className="stack">
      {/* CCB Governance & Deterministic Synthesis Ribbon */}
      <div className="card" style={{ padding: "14px 16px" }}>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <span className="mono" style={{ fontWeight: 800, color: "var(--text-primary)", fontSize: 13 }}>{gate.package_name}</span>
            {gate.bundle_sha256 && !isDirty ? (
              <span className="chip chip-ok"><Lock size={11} /> SHA-256 Locked ({gate.bundle_sha256.slice(0, 12)}…)</span>
            ) : (
              <span className="chip chip-warn"><AlertTriangle size={11} /> {editedCount} Unsaved Edit{editedCount === 1 ? "" : "s"} — Re-Seal</span>
            )}
            {snapshot && (
              <span className={`chip ${snapshot.validation.passed ? "chip-ok" : "chip-fail"}`}>
                <ShieldCheck size={11} /> {snapshot.validation.passed ? "PASS" : "FAIL"} ({snapshot.validation.rule_summaries.length} rules)
              </span>
            )}
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            {isDirty && canRevert && onRevertGateItems && (
              <button type="button" className="btn btn-ghost btn-sm" onClick={onRevertGateItems}>
                <RotateCcw size={13} /> Revert Edits
              </button>
            )}
            <button
              type="button"
              className="btn btn-primary"
              disabled={!!busyAction}
              onClick={() => onSealAndCompile(reviewer, approvalNote, false)}
            >
              <Hammer size={14} /> {busyAction === "compile" ? "Compiling…" : "Approve & Build SysML v2"}
            </button>
            <button
              type="button"
              className="btn"
              disabled={!!busyAction}
              onClick={() => onSealAndCompile(reviewer, approvalNote, true)}
              title="Runs the deterministic compiler 5 times to prove 5/5 identical SHA-256 hashes"
            >
              <Repeat size={14} /> 5x Determinism Proof
            </button>
            <button type="button" className="btn" disabled={!gate.bundled_sysml} onClick={() => onDownload("bundled_sysml")}>
              <Download size={14} /> Cameo (.sysml)
            </button>
            <button type="button" className="btn btn-ghost btn-sm" disabled={!gate.standard_sysml} onClick={() => onDownload("modular_sysml")}>
              Modular
            </button>
          </div>
        </div>

        {compileError && (() => {
          const matchedReq = items.find((i) => compileError.includes(i.req_id));
          return (
            <div
              role="alert"
              style={{
                marginTop: 12,
                padding: "11px 14px",
                borderRadius: 5,
                background: "var(--fail-bg)",
                border: "1px solid var(--fail-bd)",
                color: "var(--fail-fg)",
                display: "flex",
                flexDirection: "column",
                gap: 6,
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                <span style={{ display: "flex", alignItems: "center", gap: 7, fontWeight: 700, fontSize: 12.2 }}>
                  <AlertTriangle size={14} /> Build Halted by Deterministic Gate (Refused to Guess)
                </span>
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  {matchedReq && (
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => {
                        setSelectedRid(matchedReq.req_id);
                        setGroup("architecture_rows");
                      }}
                    >
                      Jump to {matchedReq.req_id} →
                    </button>
                  )}
                  {onClearCompileError && (
                    <button type="button" className="btn btn-ghost btn-sm" onClick={onClearCompileError}>
                      Dismiss
                    </button>
                  )}
                </div>
              </div>
              <div className="mono" style={{ fontSize: 11.2, wordBreak: "break-word" }}>
                {compileError}
              </div>
              <div style={{ fontSize: 11.4, color: "var(--text-secondary)" }}>
                Fix the flagged row in the editable table below (for example: set <code>Boundary Role</code> to <code>soi</code> for a <code>SystemOfInterest</code>, or set <code>Base Type</code> to an approved library type like <code>LRU</code> / <code>GPM</code> / <code>RDC</code> / <code>ACS</code>), add a short Edit Rationale, and click <strong>Approve &amp; Build SysML v2</strong> again.
              </div>
            </div>
          );
        })()}

        {gate.repeatability_hashes && gate.repeatability_hashes.length === 5 && new Set(gate.repeatability_hashes).size === 1 && (
          <div className="toast-bar toast-ok" style={{ marginTop: 12, marginBottom: 0 }}>
            <span style={{ display: "flex", alignItems: "center", gap: 7 }}>
              <CheckCircle2 size={15} /> Determinism Verified: 5/5 bit-for-bit identical builds (SHA-256: <code className="mono">{gate.repeatability_hashes[0].slice(0, 20)}…</code>)
            </span>
          </div>
        )}
      </div>

      {/* 2-Column Split Studio: Left Allocation Editor | Right Live SysML v2 */}
      <div className="split-2">
        <div className="card" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <label className="field-label" style={{ marginBottom: 0 }}>Requirement</label>
              <select
                className="field-select mono"
                style={{ width: 175, fontWeight: 700 }}
                value={activeItem.req_id}
                onChange={(e) => setSelectedRid(e.target.value)}
              >
                {items.map((it) => (
                  <option key={it.req_id} value={it.req_id}>
                    {it.req_id}{it.edited ? " *" : ""}
                  </option>
                ))}
              </select>
            </div>
            <button type="button" className="btn btn-sm" onClick={addEmptyRow}><Plus size={13} /> Add Row</button>
          </div>

          {/* Requirement Context Card */}
          <div style={{ background: "var(--bg-subtle)", border: "1px solid var(--border)", borderLeft: "3.5px solid var(--accent)", borderRadius: 8, padding: "12px 14px" }}>
            <div style={{ fontWeight: 600, color: "var(--text-primary)", lineHeight: 1.5, marginBottom: 8 }}>
              <span className="mono" style={{ fontWeight: 800, color: "var(--accent)" }}>{activeItem.req_id}</span> — {activeItem.bundle.raw_text}
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              <span className={`chip ${activeItem.bundle.dal === "DAL-A" || activeItem.bundle.dal === "DAL-B" ? "chip-warn" : ""}`}>{activeItem.bundle.dal}</span>
              <span className="chip">V&amp;V: {activeItem.bundle.verification_method}</span>
              <span className="chip chip-ok">Confidence: {((activeItem.bundle.confidence ?? 0) * 100).toFixed(0)}%</span>
              {activeItem.bundle.rag_citations.slice(0, 3).map((c) => (
                <span key={c} className="chip">RAG: {c}</span>
              ))}
            </div>
            {activeItem.bundle.ambiguity_flags.length > 0 && (
              <div style={{ marginTop: 7, display: "flex", flexWrap: "wrap", gap: 6 }}>
                {activeItem.bundle.ambiguity_flags.map((fl) => (
                  <span key={fl} className="chip chip-warn"><AlertTriangle size={11} /> {fl}</span>
                ))}
              </div>
            )}
          </div>

          {/* Segmented Sub-group Switcher */}
          <div className="sub-pills">
            {(Object.keys(SCHEMAS) as TableGroup[]).map((k) => (
              <button key={k} type="button" className={`sub-pill ${group === k ? "active" : ""}`} onClick={() => setGroup(k)}>
                {SCHEMAS[k].label} ({(activeItem.tables[k] ?? []).length})
              </button>
            ))}
          </div>

          {/* Editable Allocation Grid */}
          <div className="table-wrap" style={{ maxHeight: 310 }}>
            <table className="se-table">
              <thead>
                <tr>
                  {schema.cols.map((c) => <th key={c}>{c}</th>)}
                </tr>
              </thead>
              <tbody>
                {activeRows.length === 0 ? (
                  <tr>
                    <td colSpan={schema.cols.length} style={{ color: "var(--text-muted)", textAlign: "center", padding: 20 }}>
                      No {schema.label.toLowerCase()} allocated for {activeItem.req_id}. Click <strong>Add Row</strong> to assign one.
                    </td>
                  </tr>
                ) : (
                  activeRows.map((row, rIdx) => (
                    <tr key={rIdx}>
                      {schema.cols.map((col) => (
                        <td key={col} style={{ padding: "6px 7px" }}>
                          <input
                            className="field-input mono"
                            style={{ padding: "5px 7px", fontSize: 11.3, minWidth: col.includes("Text") || col.includes("Value") || col.includes("Elements") ? 165 : 90 }}
                            value={String(row[col] ?? "")}
                            onChange={(e) => updateCell(rIdx, col, e.target.value)}
                          />
                        </td>
                      ))}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* Mandatory CCB Override Rationale + Approver */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1.6fr", gap: 10, paddingTop: 10, borderTop: "1px solid var(--border-soft)" }}>
            <div>
              <label className="field-label">CCB Approver ID</label>
              <input className="field-input" value={reviewer} onChange={(e) => setReviewer(e.target.value)} />
            </div>
            <div>
              <label className="field-label">{activeItem.edited ? "Mandatory Edit Rationale *" : "Approval Note"}</label>
              <input
                className="field-input"
                value={activeItem.edited ? (activeItem.override_rationale ?? "") : approvalNote}
                onChange={(e) => (activeItem.edited ? updateRationale(e.target.value) : setApprovalNote(e.target.value))}
                placeholder="Engineering justification for CM provenance…"
              />
            </div>
          </div>
        </div>

        {/* Right Pane: Live Syntax-Highlighted OMG SysML v2 */}
        <div className="card">
          <div className="card-hdr">
            <span className="card-title">OMG SysML v2 Textual Notation</span>
            <span className="mono" style={{ fontSize: 11, color: "var(--text-muted)" }}>
              {gate.standard_sha256 ? `SHA: ${gate.standard_sha256.slice(0, 12)}…` : "Pending Gate-1 Approval"}
            </span>
          </div>
          {gate.standard_sysml ? (
            <SysmlCodeViewer
              code={gate.standard_sysml}
              height={520}
              highlightToken={selectedElementId}
            />
          ) : (
            <div
              style={{
                padding: "36px 24px",
                textAlign: "center",
                border: "1px dashed var(--border-strong)",
                borderRadius: 6,
                background: "var(--bg-subtle)",
                color: "var(--text-secondary)",
                lineHeight: 1.65,
              }}
            >
              <div style={{ fontWeight: 700, color: "var(--text-primary)", marginBottom: 6, fontSize: 13 }}>
                Not Compiled Yet — Waiting for Human Sign-Off
              </div>
              <p style={{ margin: "0 auto 10px", maxWidth: 460, fontSize: 12 }}>
                Layer 1 AI only populated the editable allocation tables above (AI never writes raw <code>.sysml</code> code).
              </p>
              <p style={{ margin: 0, fontSize: 12 }}>
                Review your allocations for <strong>{gate.package_name}</strong>, then click{" "}
                <strong>Approve &amp; Build SysML v2</strong> to seal with <code>SHA-256</code> and compile deterministically.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
