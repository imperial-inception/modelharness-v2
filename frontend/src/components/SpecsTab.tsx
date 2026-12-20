import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  FileUp,
  Plus,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Wand2,
} from "lucide-react";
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
  const [showColMap, setShowColMap] = useState(false);

  // Keep default SoI aligned with active pack when user hasn't entered a custom SoI name
  useEffect(() => {
    if (!activePack) return;
    setSoiName((prev) => {
      if (prev === "CommonCoreSystem" || prev === "IMAPlatform" || !prev.trim()) {
        return activePack.pack_id === "ears_incose_default" ? "IMAPlatform" : "CommonCoreSystem";
      }
      return prev;
    });
  }, [activePack]);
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

  const fillValidSample = (rid: string) => {
    patchDraft(rid, {
      dal: getDraft(rid).dal || "DAL-A",
      verification_method: methods.includes(getDraft(rid).verification_method) ? getDraft(rid).verification_method : "Test",
      owner: getDraft(rid).owner || "Avionics_SE",
      text: "When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 100 ms.",
    });
  };

  const handleAddRow = () => {
    const next = [...rows, { ...newRow, parent_req_id: newRow.parent_req_id || null }];
    setShowAddForm(false);
    onUpdateRowsAndRescreen(next);
  };

  const quarantined = screening?.quarantined ?? [];
  const passed = screening?.passed ?? [];
  const colEntries = Object.entries(columnMapping);
  const hasDraftEdits = Object.keys(draftEdits).length > 0;

  return (
    <div className="stack">
      {/* Clean Action Toolbar */}
      <div className="card" style={{ padding: "14px 16px" }}>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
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
            <button type="button" className="btn" onClick={() => fileRef.current?.click()}>
              <FileUp size={14} /> Import DOORS / Excel / ReqIF
            </button>
            <button type="button" className="btn" onClick={() => setShowAddForm((v) => !v)}>
              <Plus size={14} /> Add Requirement
            </button>
            <select
              className="field-select"
              aria-label="Screening strictness mode"
              style={{ width: "auto", padding: "6px 10px", fontSize: 12 }}
              value={slotProfile}
              onChange={(e) => onChangeSlotProfile(e.target.value as "standard" | "strict")}
            >
              <option value="standard">Screening: Standard</option>
              <option value="strict">Screening: Strict Slots &amp; Triads</option>
            </select>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <button type="button" className="btn" disabled={passed.length === 0 || !!busyAction} onClick={onRagPreview}>
              <BookOpen size={14} /> Preview 3-Store RAG
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={passed.length === 0 || !!busyAction}
              onClick={() => onExtractAI(pkgName, soiName)}
              title={`Layer 1 Bounded AI (${llmInfo?.provider}: ${llmInfo?.model})`}
            >
              <Sparkles size={14} />
              {busyAction === "extract" ? "Extracting via Layer 1 AI…" : `Extract Architecture (${passed.length})`}
            </button>
          </div>
        </div>

        {/* Tidy Collapsible Metadata Bar (Decluttered from chip wall!) */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 10,
            marginTop: 12,
            paddingTop: 10,
            borderTop: "1px solid var(--border-soft)",
            fontSize: 11.8,
          }}
        >
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => setShowColMap((v) => !v)}
            style={{ padding: "3px 6px" }}
          >
            {showColMap ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
            <span>{colEntries.length} columns auto-mapped</span>
          </button>

          <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "var(--text-muted)" }}>
              <span>Target Pkg</span>
              <input className="field-input mono" style={{ width: 155, padding: "4px 8px", fontSize: 11.4 }} value={pkgName} onChange={(e) => setPkgName(e.target.value)} />
            </label>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "var(--text-muted)" }}>
              <span>SoI</span>
              <input className="field-input mono" style={{ width: 145, padding: "4px 8px", fontSize: 11.4 }} value={soiName} onChange={(e) => setSoiName(e.target.value)} />
            </label>
          </div>
        </div>

        {showColMap && colEntries.length > 0 && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 10 }}>
            {colEntries.map(([k, v]) => (
              <span key={k} className="chip">{k} ← {v}</span>
            ))}
          </div>
        )}
      </div>

      {/* Add New Requirement Drawer */}
      {showAddForm && (
        <div className="card" style={{ borderLeft: "4px solid var(--accent)" }}>
          <div className="card-hdr">
            <span className="card-title"><Plus size={15} color="var(--accent)" /> Author New Requirement</span>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setShowAddForm(false)}>Cancel</button>
          </div>
          <div className="form-grid">
            <div>
              <label className="field-label">Req ID</label>
              <input className="field-input mono" value={newRow.req_id} onChange={(e) => setNewRow({ ...newRow, req_id: e.target.value })} />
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
          <div style={{ marginTop: 10 }}>
            <label className="field-label">Specification Statement (EARS Pattern)</label>
            <textarea className="field-textarea" value={newRow.text} onChange={(e) => setNewRow({ ...newRow, text: e.target.value })} />
          </div>
          <div style={{ marginTop: 12, display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <button type="button" className="btn btn-ghost" onClick={() => setShowAddForm(false)}>Cancel</button>
            <button type="button" className="btn btn-primary" onClick={handleAddRow}>Add &amp; Screen Specification</button>
          </div>
        </div>
      )}

      {/* Guided Quarantine Remediation Queue (Forgiving inline repair + Reset + Valid Example helper) */}
      {quarantined.length > 0 && (
        <div className="card" style={{ borderColor: "var(--fail-bd)", background: "var(--fail-bg)" }}>
          <div className="card-hdr">
            <span className="card-title" style={{ color: "var(--fail-fg)" }}>
              <AlertCircle size={16} color="var(--fail-fg)" /> Quarantine Hold Queue ({quarantined.length} Blocked Before AI)
            </span>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              {hasDraftEdits && (
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => setDraftEdits({})}>
                  <RotateCcw size={13} /> Discard Draft Edits
                </button>
              )}
              <button type="button" className="btn btn-primary btn-sm" onClick={applyQuarantineEdits}>
                <RefreshCw size={13} /> Apply Fixes &amp; Re-Screen
              </button>
            </div>
          </div>

          {quarantined.map((q) => {
            const draft = getDraft(q.req_id);
            return (
              <div key={q.req_id} className="quarantine-card">
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 7, flexWrap: "wrap" }}>
                    <span className="mono" style={{ fontWeight: 800, color: "var(--fail-fg)" }}>{q.req_id}</span>
                    {q.vague_terms.map((vt) => (
                      <span key={vt} className="chip chip-fail">Vague: &ldquo;{vt}&rdquo;</span>
                    ))}
                    {q.missing_fields.map((mf) => (
                      <span key={mf} className="chip chip-warn">Missing: {mf}</span>
                    ))}
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span style={{ fontSize: 11.4, color: "var(--text-muted)" }}>Category: <strong style={{ color: "var(--text-primary)" }}>{q.inferred_category}</strong></span>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => fillValidSample(q.req_id)}
                      title="Fill a valid measurable EARS example to test clearing this row"
                    >
                      <Wand2 size={12} /> Fill Valid Example
                    </button>
                  </div>
                </div>

                <ul style={{ margin: "8px 0 10px 18px", padding: 0, fontSize: 12, color: "var(--fail-fg)", lineHeight: 1.55 }}>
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
                    <input className="field-input mono" value={draft.parent_req_id ?? ""} placeholder="Optional parent ID" onChange={(e) => patchDraft(q.req_id, { parent_req_id: e.target.value || null })} />
                  </div>
                </div>
                <div style={{ marginTop: 10 }}>
                  <label className="field-label">Specification Text (replace vague terms with measurable limits &amp; units)</label>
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
            <span className="card-title"><BookOpen size={15} color="var(--accent)" /> Offline 3-Store RAG Citations Preview</span>
            <span className="card-subtitle">Glossary + Active Model AST + Approved Few-Shot Bank</span>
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
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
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

      {/* Cleared Requirements Table */}
      <div className="card">
        <div className="card-hdr">
          <span className="card-title">
            <CheckCircle2 size={16} color="#16a34a" /> Cleared Specifications ({passed.length})
          </span>
          <span className="card-subtitle">Click any row to inspect its linked SysML v2 block &amp; trace</span>
        </div>
        <div className="table-wrap">
          <table className="se-table">
            <thead>
              <tr>
                <th style={{ width: 130 }}>Req ID</th>
                <th style={{ width: 110 }}>Parent</th>
                <th>Specification Statement</th>
                <th style={{ width: 140 }}>Category / Tier</th>
                <th style={{ width: 82 }}>DAL</th>
                <th style={{ width: 95 }}>Verify</th>
                <th style={{ width: 120 }}>Owner</th>
              </tr>
            </thead>
            <tbody>
              {passed.map((p) => {
                const indent = p.spec_level.includes("Level3") ? 18 : p.spec_level.includes("Level2") || p.parent_req_id ? 9 : 0;
                return (
                  <tr key={p.req_id} className="clickable" onClick={() => onSelectElement(p.req_id)}>
                    <td className="mono" style={{ fontWeight: 700, paddingLeft: 12 + indent, whiteSpace: "nowrap" }}>
                      {indent > 0 && <span style={{ color: "var(--text-muted)", marginRight: 4 }}>↳</span>}
                      {p.req_id}
                    </td>
                    <td className="mono" style={{ color: "var(--text-muted)", whiteSpace: "nowrap" }}>{p.parent_req_id || "—"}</td>
                    <td>
                      <div>{p.raw_text}</div>
                      {p.advisories.length > 0 && (
                        <div style={{ marginTop: 6, display: "flex", flexWrap: "wrap", gap: 5 }}>
                          {p.advisories.map((adv, idx) => (
                            <span key={idx} className="chip chip-warn">SE-6 Advisory: {adv}</span>
                          ))}
                        </div>
                      )}
                    </td>
                    <td>
                      <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                        <span className="chip" style={{ alignSelf: "flex-start" }}>{p.inferred_category || p.ears_pattern}</span>
                        {p.spec_level && <span style={{ fontSize: 10.8, color: "var(--text-muted)" }}>{p.spec_level}</span>}
                      </div>
                    </td>
                    <td><span className={`chip ${p.dal === "DAL-A" || p.dal === "DAL-B" ? "chip-warn" : ""}`}>{p.dal}</span></td>
                    <td style={{ fontWeight: 500 }}>{p.verification_method}</td>
                    <td style={{ color: "var(--text-secondary)" }}>{p.owner}</td>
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
