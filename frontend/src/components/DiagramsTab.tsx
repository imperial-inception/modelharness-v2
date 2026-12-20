import React, { useState } from "react";
import {
  Cable,
  GitBranch,
  Grid3x3,
  Maximize2,
  Network,
  Search,
  ShieldCheck,
  Table2,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import type { ModelSnapshot } from "../types";

type ViewId = "ibd" | "trace" | "vee" | "rtm" | "icd" | "n2";

interface Props {
  snapshot: ModelSnapshot | null;
  onSelectElement: (id: string) => void;
  onRefreshSvg: (opts: { focus_req_id?: string; ibd_filter?: string }) => void;
}

export const DiagramsTab: React.FC<Props> = ({ snapshot, onSelectElement, onRefreshSvg }) => {
  const [view, setView] = useState<ViewId>("ibd");
  const [zoom, setZoom] = useState(1);
  const [ibdFilter, setIbdFilter] = useState("");
  const [tableSearch, setTableSearch] = useState("");

  if (!snapshot) {
    return (
      <div style={{ padding: 16 }}>
        <div className="card">
          <p style={{ margin: 0, color: "var(--text-secondary)", lineHeight: 1.55 }}>
            Load a Reference Model from the toolbar or compile a SysML v2 baseline to explore interactive IBD, Requirement Trace, SE Vee Closure, RTM, ICD, and N² Matrix views.
          </p>
        </div>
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

  const isSvgView = view === "ibd" || view === "trace" || view === "vee";

  const activeN2Pairs = Object.values(snapshot.n2.grid).filter((v) => Boolean(v)).length;

  const views: { id: ViewId; label: string; icon: React.ReactNode; count: number }[] = [
    { id: "ibd", label: "IBD Diagram", icon: <Network size={12.5} />, count: snapshot.tree.physical.length },
    { id: "trace", label: "Req Trace", icon: <GitBranch size={12.5} />, count: snapshot.tree.requirements.length },
    { id: "vee", label: "SE Vee", icon: <ShieldCheck size={12.5} />, count: 4 },
    { id: "rtm", label: "RTM", icon: <Table2 size={12.5} />, count: snapshot.rtm_rows.length },
    { id: "icd", label: "ICD", icon: <Cable size={12.5} />, count: snapshot.icd_rows.length },
    { id: "n2", label: "N² Matrix", icon: <Grid3x3 size={12.5} />, count: snapshot.n2.components.length },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
      {/* Band 1: Aligned 34px Document Tab Strip (Matches Explorer & Inspector Headers — Zero Scrollbars) */}
      <div className="canvas-viewbar">
        <div className="view-switcher" role="tablist" aria-label="Diagram and Matrix Views">
          {views.map((v) => (
            <button
              key={v.id}
              type="button"
              role="tab"
              aria-selected={view === v.id}
              className={`view-pill ${view === v.id ? "active" : ""}`}
              onClick={() => setView(v.id)}
            >
              {v.icon}
              <span>{v.label}</span>
              <span className="view-count">{v.count}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Band 2: Aligned 32px View Controls Sub-Bar (Matches Explorer & Inspector Sub-Tabs Pixel-for-Pixel) */}
      <div className="canvas-toolbar">
        <div className="canvas-toolbar-left">
          {view === "ibd" && (
            <>
              <div style={{ position: "relative", width: 185, flexShrink: 0 }}>
                <Search size={12} className="search-box-icon" />
                <input
                  className="cameo-filter-input"
                  style={{ height: 22, paddingLeft: 23 }}
                  placeholder="Scope filter (gpm, rdc)..."
                  value={ibdFilter}
                  onChange={(e) => setIbdFilter(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && onRefreshSvg({ ibd_filter: ibdFilter })}
                />
              </div>
              <button
                type="button"
                className="tb-btn"
                style={{ height: 22, borderColor: "var(--border)" }}
                onClick={() => onRefreshSvg({ ibd_filter: ibdFilter })}
              >
                Scope
              </button>
              {ibdFilter && (
                <button
                  type="button"
                  className="tb-btn"
                  style={{ height: 22 }}
                  onClick={() => {
                    setIbdFilter("");
                    onRefreshSvg({ ibd_filter: "" });
                  }}
                >
                  Clear
                </button>
              )}
              <span className="canvas-toolbar-hint">Click any hardware block or TPM card to inspect</span>
            </>
          )}

          {view === "trace" && (
            <>
              <span className="tb-label">Focus Requirement:</span>
              <select
                className="tb-select mono"
                style={{ height: 22 }}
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
              <span className="canvas-toolbar-hint">Click any node to open its full specification</span>
            </>
          )}

          {view === "vee" && (
            <span className="canvas-toolbar-hint">
              ISO/IEC/IEEE 15288 V-Model Verification Closure · Click any gate or requirement to inspect
            </span>
          )}

          {(view === "rtm" || view === "icd") && (
            <>
              <div style={{ position: "relative", width: 230 }}>
                <Search size={12} className="search-box-icon" />
                <input
                  className="cameo-filter-input"
                  style={{ height: 22, paddingLeft: 23 }}
                  placeholder={view === "rtm" ? "Search RTM rows..." : "Search ICD flows & ports..."}
                  value={tableSearch}
                  onChange={(e) => setTableSearch(e.target.value)}
                />
              </div>
              {tableSearch && (
                <button type="button" className="tb-btn" style={{ height: 22 }} onClick={() => setTableSearch("")}>
                  Clear
                </button>
              )}
              <span className="canvas-toolbar-hint">
                {view === "rtm"
                  ? `Showing ${filteredRtm.length} of ${snapshot.rtm_rows.length} requirements`
                  : `Showing ${filteredIcd.length} of ${snapshot.icd_rows.length} directed interface flows`}
              </span>
            </>
          )}

          {view === "n2" && (
            <span className="canvas-toolbar-hint">
              Row = Source → Column = Target · Click any diagonal component or shaded signal cell to inspect
            </span>
          )}
        </div>

        <div className="canvas-toolbar-right">
          {isSvgView && (
            <>
              <button
                type="button"
                className="tb-btn"
                style={{ height: 22 }}
                onClick={() => setZoom((z) => Math.max(0.6, +(z - 0.15).toFixed(2)))}
                aria-label="Zoom out"
                title="Zoom out"
              >
                <ZoomOut size={12.5} />
              </button>
              <span className="mono" style={{ fontSize: 11, minWidth: 38, textAlign: "center", color: "var(--text-primary)", fontWeight: 600 }}>
                {Math.round(zoom * 100)}%
              </span>
              <button
                type="button"
                className="tb-btn"
                style={{ height: 22 }}
                onClick={() => setZoom((z) => Math.min(2.0, +(z + 0.15).toFixed(2)))}
                aria-label="Zoom in"
                title="Zoom in"
              >
                <ZoomIn size={12.5} />
              </button>
              <button type="button" className="tb-btn" style={{ height: 22 }} onClick={() => setZoom(1)} title="Reset zoom to 100%">
                <Maximize2 size={12} /> Fit
              </button>
            </>
          )}

          {view === "n2" && (
            <span className="mono" style={{ fontSize: 10.6, color: "var(--text-secondary)", fontWeight: 600 }}>
              {snapshot.n2.components.length} blocks · {activeN2Pairs} active links
            </span>
          )}
        </div>
      </div>

      {/* Drafting Board Stage for Interactive SVG Diagrams */}
      {isSvgView && (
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
      )}

      {/* Grounded Framed RTM Matrix */}
      {view === "rtm" && (
        <div className="matrix-stage">
          <div className="matrix-card">
            <div className="matrix-card-hdr">
              <span className="card-title">
                <Table2 size={14} color="var(--accent)" /> Requirements Traceability Matrix (RTM)
              </span>
              <span className="card-subtitle">
                Showing {filteredRtm.length} of {snapshot.rtm_rows.length} requirements · Click any row to inspect
              </span>
            </div>
            <div style={{ overflowX: "auto" }}>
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
        </div>
      )}

      {/* Grounded Framed ICD Table */}
      {view === "icd" && (
        <div className="matrix-stage">
          <div className="matrix-card">
            <div className="matrix-card-hdr">
              <span className="card-title">
                <Cable size={14} color="var(--accent)" /> Interface Control Document (Base Port → ~Conjugated Port)
              </span>
              <span className="card-subtitle">
                Showing {filteredIcd.length} of {snapshot.icd_rows.length} directed interface flows
              </span>
            </div>
            <div style={{ overflowX: "auto" }}>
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
        </div>
      )}

      {/* Grounded Framed N² Interaction Matrix */}
      {view === "n2" && (
        <div className="matrix-stage">
          <div className="matrix-card">
            <div className="matrix-card-hdr">
              <span className="card-title">
                <Grid3x3 size={14} color="var(--accent)" /> N² Component Interaction Matrix — {snapshot.package_name}
              </span>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span className="chip">Diagonal = Component</span>
                <span className="chip chip-accent">Cell = Directed Signal Flow</span>
              </div>
            </div>
            <div style={{ overflowX: "auto" }}>
              <table className="se-table n2-table">
                <thead>
                  <tr>
                    <th style={{ minWidth: 155 }}>Source \ Target</th>
                    {snapshot.n2.components.map((c) => <th key={c}>{c}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {snapshot.n2.components.map((src) => (
                    <tr key={src}>
                      <td
                        className="mono"
                        style={{ fontWeight: 700, background: "var(--bg-inset)", cursor: "pointer" }}
                        onClick={() => onSelectElement(src)}
                        title={`Inspect ${src}`}
                      >
                        {src}
                      </td>
                      {snapshot.n2.components.map((dst) => {
                        const val = snapshot.n2.grid[`${src}||${dst}`] || "";
                        const isDiag = src === dst;
                        return (
                          <td
                            key={dst}
                            className={`mono ${isDiag ? "n2-diag" : val ? "n2-flow" : ""}`}
                            style={{ color: isDiag || val ? undefined : "var(--text-muted)", textAlign: isDiag || !val ? "center" : "left" }}
                            onClick={isDiag ? () => onSelectElement(src) : val ? () => onSelectElement(src) : undefined}
                            title={isDiag ? `Inspect component ${src}` : val ? `${src} → ${dst}: ${val} (click to inspect ${src})` : undefined}
                          >
                            {isDiag ? src : val || "—"}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="matrix-card-foot">
              <span>
                <strong>{snapshot.n2.components.length}</strong> Physical Components · <strong>{activeN2Pairs}</strong> Active Source→Target Interconnections
              </span>
              <span>Click any diagonal component or shaded signal cell to open it in Properties Inspector</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
