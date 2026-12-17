import React, { useRef, useState } from "react";
import { AlertCircle, BookOpen, CheckCircle2, FileUp, Plus, RefreshCw, Sparkles } from "lucide-react";
import type { PackSummary, RequirementRow, ScreeningSummary } from "../types";

interface Props {
  rows: RequirementRow[];
  screening: ScreeningSummary | null;
  columnMapping: Record<string, string>;
  activePack: PackSummary | undefined;
  slotProfile: "standard" | "strict";
  llmInfo: { provider: string; model: string } | undefined;
  ragPreview: { req_id: string; mode: string; citations: string[] }[] | null;
  busyAction: string | null;
  onChangeSlotProfile: (mode: "standard" | "strict") => void;
  onUploadFile: (file: File) => void;
  onUpdateRowsAndRescreen: (updated: RequirementRow[]) => void;
  onRagPreview: () => void;
  onExtractAI: (pkgName: string, soiName: string) => void;
  onSelectElement: (id: string) => void;
}

export const SpecsTab: React.FC<Props> = ({
  rows,
  screening,
  columnMapping,
  activePack,
  slotProfile,
  llmInfo,
  ragPreview,
  busyAction,
  onChangeSlotProfile,
  onUploadFile,
  onUpdateRowsAndRescreen,
  onRagPreview,
  onExtractAI,
  onSelectElement,
}) => {
  const fileRef = useRef<HTMLInputElement>(null);
  const [pkgName, setPkgName] = useState("ModelHarness_Build");
  const [soiName, setSoiName] = useState("CommonCoreSystem");
  const [showAddForm, setShowAddForm] = useState(false);
  const [newRow, setNewRow] = useState<RequirementRow>({
    req_id: "REQ-NEW-001",
    parent_req_id: null,
    text: "While operating in FlightMode, when the FMC detects a sensor failure through FaultPort, the FMC shall transmit a Failure Alert to the CAS within 200 ms.",
    dal: "DAL-A",
    verification_method: "Test",
    owner: "Avionics_SE",
    category: "functional_performance",
    spec_level: "Level2_PrimeItem",
    doc_section: "",
    rationale_note: "",
  });

  // Track local inline edits to quarantined requirements
  const [draftEdits, setDraftEdits] = useState<Record<string, RequirementRow>>({});

  const dals = activePack?.assurance_levels ?? ["DAL-A", "DAL-B", "DAL-C", "DAL-D", "DAL-E", "QM"];
  const methods = activePack?.verification_methods ?? ["Test", "Analysis", "Demonstration", "Inspection"];

  const getDraft = (rid: string): RequirementRow => {
    if (draftEdits[rid]) return draftEdits[rid];
    return rows.find((r) => r.req_id === rid) ?? {
      req_id: rid, parent_req_id: null, text: "", dal: "", verification_method: "", owner: "",
      category: "", spec_level: "", doc_section: "", rationale_note: "",
    };
  };

  const patchDraft = (rid: string, patch: Partial<RequirementRow>) => {
    const cur = getDraft(rid);
    setDraftEdits((prev) => ({ ...prev, [rid]: { ...cur, ...patch } }));
  };

  const applyQuarantineEdits = () => {
    const merged = rows.map((r) => (draftEdits[r.req_id] ? draftEdits[r.req_id] : r));
    setDraftEdits({});
    onUpdateRowsAndRescreen(merged);
  };

  const handleAddRow = () => {
    const next = [...rows, { ...newRow, parent_req_id: newRow.parent_req_id || null }];
    setShowAddForm(false);
    onUpdateRowsAndRescreen(next);
  };

  const quarantined = screening?.quarantined ?? [];
  const passed = screening?.passed ?? [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      {/* Top Toolbar */}
      <div className="card" style={{ padding: "10px 14px" }}>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 10 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <input
              ref={fileRef}
              type="file"
              accept=".csv,.xlsx,.xlsm,.reqif,.reqifz"
              style={{ display: "none" }}
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) onUploadFile(f);
                e.target.value = "";
              }}
            />
            <button className="btn" onClick={() => fileRef.current?.click()}>
              <FileUp size={14} /> Import DOORS / Excel / ReqIF
            </button>
            <button className="btn" onClick={() => setShowAddForm((v) => !v)}>
              <Plus size={14} /> Add Requirement
            </button>
            <div style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 11.8, color: "#475569", marginLeft: 4 }}>
              <span>Screening Mode:</span>
              <select
                className="field-select"
                style={{ width: "auto", padding: "4px 8px", fontSize: 11.8 }}
                value={slotProfile}
                onChange={(e) => onChangeSlotProfile(e.target.value as "standard" | "strict")}
              >
                <option value="standard">Standard (Advisory Slots)</option>
                <option value="strict">Strict (Mandatory Slots &amp; Triads)</option>
              </select>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <button className="btn" disabled={passed.length === 0 || !!busyAction} onClick={onRagPreview}>
              <BookOpen size={14} /> Preview 3-Store RAG
            </button>
            <button
              className="btn btn-primary"
              disabled={passed.length === 0 || !!busyAction}
              onClick={() => onExtractAI(pkgName, soiName)}
              title={`Layer 1 Bounded AI (${llmInfo?.provider}: ${llmInfo?.model})`}
            >
              <Sparkles size={14} />
              {busyAction === "extract" ? "Extracting via Layer 1 AI..." : `Extract Architecture (${passed.length})`}
            </button>
          </div>
        </div>

        {/* Auto-detected column mapping badges + target package */}
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 8, marginTop: 9, paddingTop: 8, borderTop: "1px solid #e6ecf3", fontSize: 11.5 }}>
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 5 }}>
            <span style={{ color: "#64748b", fontWeight: 700 }}>Detected Columns:</span>
            {Object.entries(columnMapping).slice(0, 7).map(([k, v]) => (
              <span key={k} className="chip">{k} ← {v}</span>
            ))}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span style={{ color: "#64748b" }}>Target Pkg:</span>
            <input className="field-input" style={{ width: 150, padding: "3px 7px", fontSize: 11.5 }} value={pkgName} onChange={(e) => setPkgName(e.target.value)} />
            <span style={{ color: "#64748b" }}>SoI:</span>
            <input className="field-input" style={{ width: 140, padding: "3px 7px", fontSize: 11.5 }} value={soiName} onChange={(e) => setSoiName(e.target.value)} />
          </div>
        </div>
      </div>

      {/* Add New Requirement Drawer */}
      {showAddForm && (
        <div className="card" style={{ borderLeft: "4px solid #005b94" }}>
          <div className="card-hdr">
            <span className="card-title"><Plus size={14} /> Author New Requirement</span>
            <button className="btn btn-sm" onClick={() => setShowAddForm(false)}>Cancel</button>
          </div>
          <div className="form-grid">
            <div>
              <label className="field-label">Req ID</label>
              <input className="field-input" value={newRow.req_id} onChange={(e) => setNewRow({ ...newRow, req_id: e.target.value })} />
            </div>
            <div>
              <label className="field-label">Assurance (DAL)</label>
              <select className="field-select" value={newRow.dal} onChange={(e) => setNewRow({ ...newRow, dal: e.target.value })}>
                {dals.map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>
            <div>
              <label className="field-label">Verification (IADT)</label>
              <select className="field-select" value={newRow.verification_method} onChange={(e) => setNewRow({ ...newRow, verification_method: e.target.value })}>
                {methods.map((m) => <option key={m} value={m}>{m}</option>)}
              </select>
            </div>
            <div>
              <label className="field-label">Owner</label>
              <input className="field-input" value={newRow.owner} onChange={(e) => setNewRow({ ...newRow, owner: e.target.value })} />
            </div>
          </div>
          <div style={{ marginTop: 8 }}>
            <label className="field-label">Specification Statement (EARS Pattern)</label>
            <textarea className="field-textarea" value={newRow.text} onChange={(e) => setNewRow({ ...newRow, text: e.target.value })} />
          </div>
          <div style={{ marginTop: 8, display: "flex", justifyContent: "flex-end" }}>
            <button className="btn btn-primary" onClick={handleAddRow}>Add &amp; Screen Specification</button>
          </div>
        </div>
      )}

      {/* Guided Quarantine Remediation Queue (Structured Dropdowns, Zero Truncation) */}
      {quarantined.length > 0 && (
        <div className="card" style={{ borderColor: "#fecaca", background: "#fffafa" }}>
          <div className="card-hdr">
            <span className="card-title" style={{ color: "#991b1b" }}>
              <AlertCircle size={15} color="#dc2626" /> Quarantine Hold Queue ({quarantined.length} Blocked Before AI)
            </span>
            <button className="btn btn-primary btn-sm" onClick={applyQuarantineEdits}>
              <RefreshCw size={13} /> Apply Fixes &amp; Re-Screen
            </button>
          </div>

          {quarantined.map((q) => {
            const draft = getDraft(q.req_id);
            return (
              <div key={q.req_id} className="quarantine-card">
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span className="mono" style={{ fontWeight: 800, color: "#991b1b" }}>{q.req_id}</span>
                    {q.vague_terms.map((vt) => (
                      <span key={vt} className="chip chip-fail">Vague: &ldquo;{vt}&rdquo;</span>
                    ))}
                    {q.missing_fields.map((mf) => (
                      <span key={mf} className="chip chip-warn">Missing: {mf}</span>
                    ))}
                  </div>
                  <span style={{ fontSize: 11, color: "#7f1d1d" }}>Category: <strong>{q.inferred_category}</strong></span>
                </div>

                <ul style={{ margin: "6px 0 8px 18px", padding: 0, fontSize: 11.8, color: "#7f1d1d", lineHeight: 1.5 }}>
                  {(q.remediation_hints.length > 0 ? q.remediation_hints : q.quarantine_reasons).map((hint, idx) => (
                    <li key={idx}>{hint}</li>
                  ))}
                </ul>

                <div className="form-grid">
                  <div>
                    <label className="field-label">Assurance (DAL)</label>
                    <select className="field-select" value={draft.dal} onChange={(e) => patchDraft(q.req_id, { dal: e.target.value })}>
                      <option value="">-- Select DAL --</option>
                      {dals.map((d) => <option key={d} value={d}>{d}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="field-label">Verification (IADT)</label>
                    <select className="field-select" value={draft.verification_method} onChange={(e) => patchDraft(q.req_id, { verification_method: e.target.value })}>
                      <option value="">-- Select IADT --</option>
                      {methods.map((m) => <option key={m} value={m}>{m}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="field-label">Owner / Team</label>
                    <input className="field-input" value={draft.owner} placeholder="e.g., Avionics_SE" onChange={(e) => patchDraft(q.req_id, { owner: e.target.value })} />
                  </div>
                  <div>
                    <label className="field-label">Parent Req ID</label>
                    <input className="field-input" value={draft.parent_req_id ?? ""} onChange={(e) => patchDraft(q.req_id, { parent_req_id: e.target.value || null })} />
                  </div>
                </div>
                <div style={{ marginTop: 8 }}>
                  <label className="field-label">Specification Text (replace vague terms with measurable units)</label>
                  <textarea className="field-textarea" value={draft.text} onChange={(e) => patchDraft(q.req_id, { text: e.target.value })} />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Offline 3-Store RAG Grounding Preview */}
      {ragPreview && ragPreview.length > 0 && (
        <div className="card">
          <div className="card-hdr">
            <span className="card-title"><BookOpen size={14} /> Offline 3-Store RAG Citations Preview (Glossary + Active Model + Examples)</span>
          </div>
          <div className="table-wrap">
            <table className="se-table">
              <thead>
                <tr>
                  <th style={{ width: 130 }}>Req ID</th>
                  <th style={{ width: 120 }}>Engine</th>
                  <th>Retrieved Grounding Snippets</th>
                </tr>
              </thead>
              <tbody>
                {ragPreview.map((it) => (
                  <tr key={it.req_id}>
                    <td className="mono" style={{ fontWeight: 700 }}>{it.req_id}</td>
                    <td><span className="chip">{it.mode}</span></td>
                    <td>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                        {it.citations.map((c) => <span key={c} className="chip">{c}</span>)}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* DOORS-Style Full-Wrap Cleared Requirements Table */}
      <div className="card">
        <div className="card-hdr">
          <span className="card-title">
            <CheckCircle2 size={14} color="#16a34a" /> Cleared Specifications Ready for Architecture ({passed.length})
          </span>
          <span style={{ fontSize: 11.5, color: "#64748b" }}>Click a row to inspect its linked architecture &amp; SysML</span>
        </div>
        <div className="table-wrap">
          <table className="se-table">
            <thead>
              <tr>
                <th style={{ width: 120 }}>Req ID</th>
                <th style={{ width: 105 }}>Parent</th>
                <th>Specification Text (Full)</th>
                <th style={{ width: 125 }}>Category / EARS</th>
                <th style={{ width: 78 }}>DAL</th>
                <th style={{ width: 95 }}>Verify</th>
                <th style={{ width: 115 }}>Owner</th>
              </tr>
            </thead>
            <tbody>
              {passed.map((p) => {
                const indent = p.spec_level.includes("Level3") ? 20 : p.spec_level.includes("Level2") || p.parent_req_id ? 10 : 0;
                return (
                  <tr key={p.req_id} className="clickable" onClick={() => onSelectElement(p.req_id)}>
                    <td className="mono" style={{ fontWeight: 700, paddingLeft: 10 + indent, whiteSpace: "nowrap" }}>
                      {indent > 0 && <span style={{ color: "#94a3b8", marginRight: 4 }}>↳</span>}
                      {p.req_id}
                    </td>
                    <td className="mono" style={{ color: "#64748b" }}>{p.parent_req_id || "—"}</td>
                    <td>
                      <div>{p.raw_text}</div>
                      {p.advisories.length > 0 && (
                        <div style={{ marginTop: 4 }}>
                          {p.advisories.map((adv, idx) => (
                            <span key={idx} className="chip chip-warn">SE-6 Advisory: {adv}</span>
                          ))}
                        </div>
                      )}
                    </td>
                    <td>
                      <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                        <span className="chip">{p.inferred_category || p.ears_pattern}</span>
                        {p.spec_level && <span style={{ fontSize: 10.5, color: "#64748b" }}>{p.spec_level}</span>}
                      </div>
                    </td>
                    <td><span className={`chip ${p.dal === "DAL-A" || p.dal === "DAL-B" ? "chip-warn" : ""}`}>{p.dal}</span></td>
                    <td>{p.verification_method}</td>
                    <td style={{ color: "#475569" }}>{p.owner}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
