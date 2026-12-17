import React, { useState } from "react";
import { Download, FileSpreadsheet, Maximize2, Search, ZoomIn, ZoomOut } from "lucide-react";
import type { ModelSnapshot } from "../types";

type ViewId = "ibd" | "trace" | "vee" | "rtm" | "icd" | "n2";

interface Props {
  snapshot: ModelSnapshot | null;
  onSelectElement: (id: string) => void;
  onRefreshSvg: (opts: { focus_req_id?: string; ibd_filter?: string }) => void;
  onDownload: (fmt: "xlsx" | "html") => void;
}

export const DiagramsTab: React.FC<Props> = ({ snapshot, onSelectElement, onRefreshSvg, onDownload }) => {
  const [view, setView] = useState<ViewId>("ibd");
  const [zoom, setZoom] = useState(1);
  const [ibdFilter, setIbdFilter] = useState("");
  const [tableSearch, setTableSearch] = useState("");

  if (!snapshot) {
    return (
      <div className="card">
        <p style={{ margin: 0, color: "#475569" }}>
          Load a Reference Project or compile a SysML v2 baseline to explore interactive IBD, Requirement Trace, SE Vee Closure, RTM, ICD, and N² views.
        </p>
      </div>
    );
  }

  const handleSvgClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const target = e.target as HTMLElement | null;
    const node = target?.closest("[data-element-id]") as HTMLElement | null;
    const elId = node?.getAttribute("data-element-id");
    if (elId && snapshot.elements[elId]) {
      onSelectElement(elId);
    }
  };

  const tq = tableSearch.trim().toLowerCase();
  const filteredRtm = snapshot.rtm_rows.filter(
    (r) => !tq || Object.values(r).some((v) => String(v).toLowerCase().includes(tq))
  );
  const filteredIcd = snapshot.icd_rows.filter(
    (r) => !tq || Object.values(r).some((v) => String(v).toLowerCase().includes(tq))
  );

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      {/* Top Sub-View Bar + Exports */}
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 10 }}>
        <div className="sub-pills" style={{ marginBottom: 0 }}>
          {([
            ["ibd", "IBD Diagram"],
            ["trace", "Requirement Trace"],
            ["vee", "SE Vee Closure"],
            ["rtm", `RTM (${snapshot.rtm_rows.length})`],
            ["icd", `ICD (${snapshot.icd_rows.length})`],
            ["n2", "N² Matrix"],
          ] as [ViewId, string][]).map(([id, label]) => (
            <button key={id} className={`sub-pill ${view === id ? "active" : ""}`} onClick={() => setView(id)}>
              {label}
            </button>
          ))}
        </div>

        <div style={{ display: "flex", gap: 7 }}>
          <button className="btn btn-sm" onClick={() => onDownload("xlsx")}>
            <FileSpreadsheet size={13} /> Export 4-Sheet Excel
          </button>
          <button className="btn btn-sm" onClick={() => onDownload("html")}>
            <Download size={13} /> Export HTML
          </button>
        </div>
      </div>

      {/* SVG Views with Zoom + Click-to-Inspect */}
      {(view === "ibd" || view === "trace" || view === "vee") && (
        <div className="card" style={{ padding: 12 }}>
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 10, marginBottom: 10 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              {view === "ibd" && (
                <>
                  <input
                    className="search-input"
                    style={{ width: 250, marginBottom: 0 }}
                    placeholder="Filter block neighborhood (e.g. gpm, rdc)..."
                    value={ibdFilter}
                    onChange={(e) => setIbdFilter(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && onRefreshSvg({ ibd_filter: ibdFilter })}
                  />
                  <button className="btn btn-sm" onClick={() => onRefreshSvg({ ibd_filter: ibdFilter })}>
                    Apply Scope
                  </button>
                </>
              )}
              {view === "trace" && (
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: "#475569" }}>Focus Requirement:</span>
                  <select
                    className="field-select mono"
                    style={{ width: 200 }}
                    value={snapshot.focus_req_id ?? ""}
                    onChange={(e) => {
                      onRefreshSvg({ focus_req_id: e.target.value });
                      onSelectElement(e.target.value);
                    }}
                  >
                    {snapshot.tree.requirements.map((r) => (
                      <option key={r.id} value={r.id}>{r.id}</option>
                    ))}
                  </select>
                </div>
              )}
              <span style={{ fontSize: 11.5, color: "#64748b" }}>
                Tip: Click any block, requirement, or budget card to open its Element Inspector.
              </span>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
              <button className="btn btn-sm" onClick={() => setZoom((z) => Math.max(0.6, +(z - 0.15).toFixed(2)))}><ZoomOut size={13} /></button>
              <span className="mono" style={{ fontSize: 11.5, minWidth: 44, textAlign: "center" }}>{Math.round(zoom * 100)}%</span>
              <button className="btn btn-sm" onClick={() => setZoom((z) => Math.min(2.0, +(z + 0.15).toFixed(2)))}><ZoomIn size={13} /></button>
              <button className="btn btn-sm" onClick={() => setZoom(1)}><Maximize2 size={13} /> Fit</button>
            </div>
          </div>

          <div className="svg-stage" onClick={handleSvgClick}>
            <div
              className="svg-stage-inner"
              style={{ width: `${Math.round(zoom * 100)}%` }}
              dangerouslySetInnerHTML={{
                __html:
                  view === "ibd"
                    ? snapshot.svgs.interconnection_ibd
                    : view === "trace"
                    ? snapshot.svgs.requirement_linkage
                    : snapshot.svgs.se_vee_closure,
              }}
            />
          </div>
        </div>
      )}

      {/* RTM Table */}
      {view === "rtm" && (
        <div className="card">
          <div className="card-hdr">
            <span className="card-title">Requirements Traceability Matrix (AST-Derived)</span>
            <div style={{ position: "relative", width: 250 }}>
              <Search size={13} style={{ position: "absolute", left: 8, top: 8, color: "#64748b" }} />
              <input className="search-input" style={{ marginBottom: 0, paddingLeft: 26 }} placeholder="Search RTM..." value={tableSearch} onChange={(e) => setTableSearch(e.target.value)} />
            </div>
          </div>
          <div className="table-wrap">
            <table className="se-table">
              <thead>
                <tr>
                  {Object.keys(snapshot.rtm_rows[0] ?? {}).map((col) => <th key={col}>{col}</th>)}
                </tr>
              </thead>
              <tbody>
                {filteredRtm.map((row, idx) => (
                  <tr key={idx} className="clickable" onClick={() => row["Req ID"] && onSelectElement(row["Req ID"])}>
                    {Object.entries(row).map(([k, v]) => (
                      <td key={k} className={k === "Req ID" || k === "Parent ID" ? "mono" : ""} style={{ minWidth: k === "Text" ? 260 : undefined }}>
                        {k === "Suspect Flag" && v && v !== "OK" ? <span className="chip chip-fail">{v}</span> : v}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ICD Table */}
      {view === "icd" && (
        <div className="card">
          <div className="card-hdr">
            <span className="card-title">Interface Control Document (Port → ~Port)</span>
            <div style={{ position: "relative", width: 250 }}>
              <Search size={13} style={{ position: "absolute", left: 8, top: 8, color: "#64748b" }} />
              <input className="search-input" style={{ marginBottom: 0, paddingLeft: 26 }} placeholder="Search ICD flows..." value={tableSearch} onChange={(e) => setTableSearch(e.target.value)} />
            </div>
          </div>
          <div className="table-wrap">
            <table className="se-table">
              <thead>
                <tr>
                  {Object.keys(snapshot.icd_rows[0] ?? {}).map((col) => <th key={col}>{col}</th>)}
                </tr>
              </thead>
              <tbody>
                {filteredIcd.map((row, idx) => (
                  <tr key={idx}>
                    {Object.entries(row).map(([k, v]) => (
                      <td key={k} className={k.includes("Port") || k === "Flow" ? "mono" : ""}>
                        {String(v).includes("MISMATCH") ? <span className="chip chip-fail">{v}</span> : v}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* N2 Matrix */}
      {view === "n2" && (
        <div className="card">
          <div className="card-hdr"><span className="card-title">N² Component Interaction Matrix</span></div>
          <div className="table-wrap">
            <table className="se-table">
              <thead>
                <tr>
                  <th>Source \ Target</th>
                  {snapshot.n2.components.map((c) => <th key={c} className="mono">{c}</th>)}
                </tr>
              </thead>
              <tbody>
                {snapshot.n2.components.map((src) => (
                  <tr key={src}>
                    <td className="mono" style={{ fontWeight: 700, background: "#f8fafc" }}>{src}</td>
                    {snapshot.n2.components.map((dst) => {
                      const val = snapshot.n2.grid[`${src}||${dst}`] || "";
                      const isDiag = src === dst;
                      return (
                        <td
                          key={dst}
                          className="mono"
                          style={{
                            background: isDiag ? "#e2e8f0" : val ? "#e0f2fe" : "#ffffff",
                            fontWeight: isDiag || val ? 700 : 400,
                            color: isDiag ? "#091e36" : val ? "#0369a1" : "#cbd5e1",
                            cursor: isDiag ? "pointer" : "default",
                          }}
                          onClick={isDiag ? () => onSelectElement(src) : undefined}
                        >
                          {isDiag ? src : val || "·"}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
