import React, { useState } from "react";
import { AlertTriangle, PanelBottom, PanelRight, SlidersHorizontal, X } from "lucide-react";
import type { ElementInspectorItem } from "../types";
import { SysmlCodeViewer } from "./SysmlCodeViewer";

interface Props {
  item: ElementInspectorItem | null;
  allElementIds: Set<string>;
  dockPosition: "bottom" | "right";
  onToggleDock: () => void;
  onNavigateElement: (id: string) => void;
  onClose?: () => void;
}

type PropTab = "props" | "trace" | "sysml";

export const ElementInspector: React.FC<Props> = ({
  item,
  allElementIds,
  dockPosition,
  onToggleDock,
  onNavigateElement,
  onClose,
}) => {
  const [propTab, setPropTab] = useState<PropTab>("props");

  const portCount = item?.ports?.length ?? 0;
  const flowCount = item?.flows?.length ?? 0;
  const linkCount = item?.links
    ? Object.values(item.links).reduce((acc, arr) => acc + arr.length, 0)
    : 0;
  const traceBadge = portCount + flowCount + linkCount;

  const shortTitle = item?.title.includes(" — ") ? item.title.split(" — ")[0] : item?.title;
  const qualifiedTitle = item?.title.includes(" — ") ? item.title.split(" — ").slice(1).join(" — ") : null;

  return (
    <section
      className={`tool-window ${dockPosition === "bottom" ? "props-win" : "right-win"}`}
      role="complementary"
      aria-label="Properties Inspector"
    >
      {/* Aligned 34px Titled Window Header */}
      <div className="win-header">
        <span className="win-title">
          <SlidersHorizontal size={12.5} color="var(--accent)" /> Properties Inspector
        </span>
        <div style={{ display: "flex", alignItems: "center", gap: 2 }}>
          <button
            type="button"
            className="tb-btn"
            style={{ height: 22, padding: "0 4px" }}
            onClick={onToggleDock}
            title={dockPosition === "bottom" ? "Dock Inspector to Right Side" : "Dock Inspector to Bottom-Left"}
            aria-label={dockPosition === "bottom" ? "Dock Inspector Right" : "Dock Inspector Bottom-Left"}
          >
            {dockPosition === "bottom" ? <PanelRight size={12.5} /> : <PanelBottom size={12.5} />}
          </button>
          {onClose && (
            <button
              type="button"
              className="tb-btn"
              style={{ height: 22, padding: "0 4px" }}
              onClick={onClose}
              title="Close Properties Inspector (])"
              aria-label="Close Properties Inspector"
            >
              <X size={12.5} />
            </button>
          )}
        </div>
      </div>

      {/* Clean Segmented Sub-Tabs */}
      <div className="win-subtabs" role="tablist" aria-label="Inspector views">
        <button
          type="button"
          role="tab"
          aria-selected={propTab === "props"}
          className={`win-subtab ${propTab === "props" ? "active" : ""}`}
          onClick={() => setPropTab("props")}
        >
          Properties
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={propTab === "trace"}
          className={`win-subtab ${propTab === "trace" ? "active" : ""}`}
          onClick={() => setPropTab("trace")}
        >
          Trace{traceBadge > 0 ? ` (${traceBadge})` : ""}
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={propTab === "sysml"}
          className={`win-subtab ${propTab === "sysml" ? "active" : ""}`}
          onClick={() => setPropTab("sysml")}
        >
          SysML v2
        </button>
      </div>

      {/* Empty State */}
      {!item ? (
        <div className="prop-body" style={{ padding: 12, color: "var(--text-muted)", fontSize: 11.6, lineHeight: 1.55 }}>
          <p style={{ margin: 0 }}>
            Select any element in the <strong>Model Explorer</strong>, <strong>IBD Diagram</strong>, or <strong>N² Matrix</strong> to inspect its attributes, ports, traceability, and SysML v2 source.
          </p>
        </div>
      ) : (
        <div className="prop-body">
          {/* Selected Element Summary Banner */}
          <div className="prop-banner">
            <div style={{ minWidth: 0 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 5, flexWrap: "wrap" }}>
                <span className="stereo">{item.stereotype}</span>
                <span className="mono" style={{ fontWeight: 700, fontSize: 12, color: "var(--text-primary)", overflowWrap: "anywhere" }}>
                  {shortTitle}
                </span>
              </div>
              {qualifiedTitle && (
                <div className="mono" style={{ fontSize: 10.4, color: "var(--accent)", marginTop: 2, overflowWrap: "anywhere" }}>
                  {qualifiedTitle}
                </div>
              )}
            </div>
            <span
              className={`chip ${item.status === "PASS" ? "chip-ok" : item.status === "WARN" ? "chip-warn" : "chip-fail"}`}
              style={{ flexShrink: 0 }}
            >
              {item.status}
            </span>
          </div>

          {/* TAB 1: 2-Column Property Name | Property Value Specification Grid */}
          {propTab === "props" && (
            <>
              <table className="prop-grid-table">
                <thead>
                  <tr>
                    <th style={{ width: "48%" }}>Property</th>
                    <th>Value</th>
                  </tr>
                </thead>
                <tbody>
                  <tr className="prop-sec-row">
                    <td colSpan={2}>General</td>
                  </tr>
                  <tr>
                    <td style={{ color: "var(--text-secondary)", fontWeight: 600 }}>Element Name</td>
                    <td className="mono">{shortTitle}</td>
                  </tr>
                  <tr>
                    <td style={{ color: "var(--text-secondary)", fontWeight: 600 }}>Stereotype</td>
                    <td className="mono">{item.stereotype}</td>
                  </tr>
                  <tr>
                    <td style={{ color: "var(--text-secondary)", fontWeight: 600 }}>Verification</td>
                    <td className="mono" style={{ fontWeight: 700, color: item.status === "PASS" ? "var(--ok-fg)" : item.status === "WARN" ? "var(--warn-fg)" : "var(--fail-fg)" }}>
                      {item.status}
                    </td>
                  </tr>

                  {Object.keys(item.attributes).length > 0 && (
                    <>
                      <tr className="prop-sec-row">
                        <td colSpan={2}>Properties &amp; Budgets</td>
                      </tr>
                      {Object.entries(item.attributes).map(([k, v]) => (
                        <tr key={k}>
                          <td style={{ color: "var(--text-secondary)", fontWeight: 600 }}>{k}</td>
                          <td className="mono">{v}</td>
                        </tr>
                      ))}
                    </>
                  )}

                  {item.findings.length > 0 && (
                    <>
                      <tr className="prop-sec-row">
                        <td colSpan={2} style={{ color: "var(--fail-fg)" }}>
                          <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                            <AlertTriangle size={11} /> Diagnostics ({item.findings.length})
                          </span>
                        </td>
                      </tr>
                      {item.findings.map((f, i) => (
                        <tr key={i}>
                          <td className="mono" style={{ color: "var(--fail-fg)", fontWeight: 700 }}>{f.rule_id}</td>
                          <td style={{ color: "var(--fail-fg)" }}>{f.message}</td>
                        </tr>
                      ))}
                    </>
                  )}
                </tbody>
              </table>

              {item.subtitle && (
                <div className="prop-desc-box">
                  <div style={{ fontWeight: 700, fontSize: 10.6, color: "var(--text-primary)", marginBottom: 2 }}>
                    Documentation ({shortTitle})
                  </div>
                  <div>{item.subtitle}</div>
                </div>
              )}
            </>
          )}

          {/* TAB 2: Ports, Directed Flows & Clickable Traceability */}
          {propTab === "trace" && (
            <div style={{ padding: 8, display: "flex", flexDirection: "column", gap: 10 }}>
              {item.ports && item.ports.length > 0 && (
                <div>
                  <div style={{ fontSize: 10.4, fontWeight: 700, color: "var(--text-muted)", marginBottom: 4, textTransform: "uppercase", letterSpacing: "0.4px" }}>
                    Ports ({item.ports.length})
                  </div>
                  <table className="prop-grid-table" style={{ border: "1px solid var(--border)" }}>
                    <thead>
                      <tr>
                        <th style={{ width: "44%" }}>Port</th>
                        <th>Type &amp; Conjugation</th>
                      </tr>
                    </thead>
                    <tbody>
                      {item.ports.map((po, i) => (
                        <tr key={i}>
                          <td className="mono" style={{ fontWeight: 700 }}>{po.name}</td>
                          <td>
                            <span className={`chip ${po.conjugated ? "chip-ok" : "chip-accent"}`}>
                              {po.conjugated ? `~${po.port_def}` : po.port_def} ({po.direction})
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {item.flows && item.flows.length > 0 && (
                <div>
                  <div style={{ fontSize: 10.4, fontWeight: 700, color: "var(--text-muted)", marginBottom: 4, textTransform: "uppercase", letterSpacing: "0.4px" }}>
                    Directed Flows ({item.flows.length})
                  </div>
                  <table className="prop-grid-table" style={{ border: "1px solid var(--border)" }}>
                    <thead>
                      <tr>
                        <th style={{ width: "40%" }}>Payload</th>
                        <th>Route</th>
                      </tr>
                    </thead>
                    <tbody>
                      {item.flows.slice(0, 8).map((fl, i) => (
                        <tr key={i}>
                          <td className="mono" style={{ fontWeight: 700 }}>
                            {fl.payload}
                            {fl.dal && (
                              <div style={{ marginTop: 2 }}>
                                <span className={`chip ${fl.dal === "DAL-A" || fl.dal === "DAL-B" ? "chip-warn" : ""}`}>{fl.dal}</span>
                              </div>
                            )}
                          </td>
                          <td className="mono" style={{ fontSize: 10.5 }}>
                            {fl.from} → {fl.to}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {item.links && Object.values(item.links).some((arr) => arr.length > 0) && (
                <div>
                  <div style={{ fontSize: 10.4, fontWeight: 700, color: "var(--text-muted)", marginBottom: 5, textTransform: "uppercase", letterSpacing: "0.4px" }}>
                    Traceability Links
                  </div>
                  {Object.entries(item.links).map(([group, vals]) =>
                    vals.length === 0 ? null : (
                      <div key={group} style={{ marginBottom: 7 }}>
                        <div style={{ fontSize: 10.4, fontWeight: 600, color: "var(--text-muted)", textTransform: "capitalize", marginBottom: 3 }}>
                          {group.replace(/_/g, " ")}
                        </div>
                        <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                          {vals.map((v) => {
                            const navTarget = v.split(" ")[0];
                            const clickable = allElementIds.has(navTarget);
                            return clickable ? (
                              <button
                                key={v}
                                type="button"
                                className="chip chip-btn"
                                onClick={() => onNavigateElement(navTarget)}
                                title={`Inspect ${navTarget}`}
                              >
                                {v}
                              </button>
                            ) : (
                              <span key={v} className="chip" title={v}>
                                {v}
                              </span>
                            );
                          })}
                        </div>
                      </div>
                    )
                  )}
                </div>
              )}

              {traceBadge === 0 && (
                <div style={{ color: "var(--text-muted)", fontSize: 11.4, padding: 4 }}>
                  No ports, flows, or traceability links recorded on this element.
                </div>
              )}
            </div>
          )}

          {/* TAB 3: Live SysML v2 Textual Notation */}
          {propTab === "sysml" && (
            <div style={{ padding: 6, flex: 1, minHeight: 0 }}>
              {item.sysml_snippet ? (
                <SysmlCodeViewer
                  code={item.sysml_snippet}
                  height={dockPosition === "right" ? 480 : 250}
                  compact
                />
              ) : (
                <div style={{ padding: 8, color: "var(--text-muted)", fontSize: 11.5 }}>
                  No SysML v2 declaration snippet available for this item.
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
};
