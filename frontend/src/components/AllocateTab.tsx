import React, { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Download, Hammer, Lock, Plus, Repeat, ShieldCheck } from "lucide-react";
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
  onUpdateGateItems: (items: GateItem[], markDirty: boolean) => void;
  onSealAndCompile: (reviewer: string, rationale: string, verifyRepeatability: boolean) => void;
  onDownload: (fmt: "bundled_sysml" | "modular_sysml" | "libraries_zip") => void;
}

export const AllocateTab: React.FC<Props> = ({
  gate,
  snapshot,
  selectedElementId,
  busyAction,
  onUpdateGateItems,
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

  const isDirty = items.some((i) => i.edited);

  if (!gate || !activeItem) {
    return (
      <div className="card">
        <div className="card-hdr"><span className="card-title"><Hammer size={14} /> Architecture Allocation Studio</span></div>
        <p style={{ margin: 0, color: "#475569", lineHeight: 1.55 }}>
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
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      {/* CCB Governance & Deterministic Synthesis Ribbon */}
      <div className="card" style={{ padding: "11px 14px" }}>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 10 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <span className="mono" style={{ fontWeight: 800, color: "#091e36" }}>{gate.package_name}</span>
            {gate.bundle_sha256 && !isDirty ? (
              <span className="chip chip-ok"><Lock size={11} /> SHA-256 Locked ({gate.bundle_sha256.slice(0, 12)}…)</span>
            ) : (
              <span className="chip chip-warn"><AlertTriangle size={11} /> Modified / Draft — Re-Approve &amp; Build</span>
            )}
            {snapshot && (
              <span className={`chip ${snapshot.validation.passed ? "chip-ok" : "chip-fail"}`}>
                <ShieldCheck size={11} /> {snapshot.validation.passed ? "PASS" : "FAIL"} ({snapshot.validation.rule_summaries.length} rules)
              </span>
            )}
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 7, flexWrap: "wrap" }}>
            <button
              className="btn btn-primary"
              disabled={!!busyAction}
              onClick={() => onSealAndCompile(reviewer, approvalNote, false)}
            >
              <Hammer size={14} /> {busyAction === "compile" ? "Building..." : "Approve & Build SysML v2"}
            </button>
            <button
              className="btn"
              disabled={!!busyAction}
              onClick={() => onSealAndCompile(reviewer, approvalNote, true)}
              title="Runs deterministic compiler 5x to prove 5/5 identical SHA-256 hashes"
            >
              <Repeat size={14} /> 5x Determinism Proof
            </button>
            <button className="btn" disabled={!gate.bundled_sysml} onClick={() => onDownload("bundled_sysml")}>
              <Download size={14} /> Cameo (.sysml)
            </button>
            <button className="btn btn-sm" disabled={!gate.standard_sysml} onClick={() => onDownload("modular_sysml")}>
              Modular
            </button>
          </div>
        </div>

        {gate.repeatability_hashes && gate.repeatability_hashes.length === 5 && new Set(gate.repeatability_hashes).size === 1 && (
          <div className="toast-bar toast-ok" style={{ marginTop: 9, marginBottom: 0 }}>
            <span style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <CheckCircle2 size={15} /> Determinism Verified: 5/5 bit-for-bit identical builds (SHA-256: <code className="mono">{gate.repeatability_hashes[0].slice(0, 20)}…</code>)
            </span>
          </div>
        )}
      </div>

      {/* 2-Column Split Studio: Left Allocation Editor | Right Live SysML v2 */}
      <div className="split-2">
        <div className="card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span className="field-label" style={{ marginBottom: 0 }}>Requirement:</span>
              <select
                className="field-select mono"
                style={{ width: 170, fontWeight: 700 }}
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
            <button className="btn btn-sm" onClick={addEmptyRow}><Plus size={13} /> Add Row</button>
          </div>

          {/* Requirement Context Card with RAG Citations & Ambiguity Flags */}
          <div style={{ background: "#f8fafc", border: "1px solid #d7dfe9", borderLeft: "3.5px solid #005b94", borderRadius: 7, padding: "10px 12px" }}>
            <div style={{ fontWeight: 700, color: "#091e36", lineHeight: 1.45, marginBottom: 6 }}>
              <span className="mono">{activeItem.req_id}</span> — {activeItem.bundle.raw_text}
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
              <span className="chip">{activeItem.bundle.dal}</span>
              <span className="chip">V&amp;V: {activeItem.bundle.verification_method}</span>
              <span className="chip chip-ok">Confidence: {((activeItem.bundle.confidence ?? 0) * 100).toFixed(0)}%</span>
              {activeItem.bundle.rag_citations.slice(0, 4).map((c) => (
                <span key={c} className="chip">RAG: {c}</span>
              ))}
            </div>
            {activeItem.bundle.ambiguity_flags.length > 0 && (
              <div style={{ marginTop: 6, display: "flex", flexWrap: "wrap", gap: 5 }}>
                {activeItem.bundle.ambiguity_flags.map((fl) => (
                  <span key={fl} className="chip chip-warn"><AlertTriangle size={11} /> {fl}</span>
                ))}
              </div>
            )}
          </div>

          {/* Sub-group Pills */}
          <div className="sub-pills" style={{ marginBottom: 0 }}>
            {(Object.keys(SCHEMAS) as TableGroup[]).map((k) => (
              <button key={k} className={`sub-pill ${group === k ? "active" : ""}`} onClick={() => setGroup(k)}>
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
                    <td colSpan={schema.cols.length} style={{ color: "#64748b", textAlign: "center", padding: 16 }}>
                      No {schema.label.toLowerCase()} allocated for {activeItem.req_id}. Click <strong>+ Add Row</strong> to assign one.
                    </td>
                  </tr>
                ) : (
                  activeRows.map((row, rIdx) => (
                    <tr key={rIdx}>
                      {schema.cols.map((col) => (
                        <td key={col} style={{ padding: "5px 6px" }}>
                          <input
                            className="field-input mono"
                            style={{ padding: "4px 6px", fontSize: 11.3, minWidth: col.includes("Text") || col.includes("Value") || col.includes("Elements") ? 160 : 88 }}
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
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1.6fr", gap: 8, paddingTop: 6, borderTop: "1px solid #e6ecf3" }}>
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
                placeholder="Engineering justification for CM provenance..."
              />
            </div>
          </div>
        </div>

        {/* Right Pane: Live Syntax-Highlighted OMG SysML v2 */}
        <div className="card">
          <div className="card-hdr">
            <span className="card-title">OMG SysML v2 Textual Notation (Deterministic)</span>
            <span className="mono" style={{ fontSize: 11, color: "#64748b" }}>
              {gate.standard_sha256 ? `SHA: ${gate.standard_sha256.slice(0, 12)}…` : "Not built"}
            </span>
          </div>
          <SysmlCodeViewer
            code={gate.standard_sysml || snapshot?.sysml_text || ""}
            height={520}
            highlightToken={selectedElementId}
          />
        </div>
      </div>
    </div>
  );
};
