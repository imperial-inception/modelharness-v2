import React from "react";
import { AlertTriangle, Code2, Cpu, Link2, Plug, X } from "lucide-react";
import type { ElementInspectorItem } from "../types";
import { SysmlCodeViewer } from "./SysmlCodeViewer";

interface Props {
  item: ElementInspectorItem | null;
  allElementIds: Set<string>;
  onNavigateElement: (id: string) => void;
  onClose?: () => void;
}

export const ElementInspector: React.FC<Props> = ({ item, allElementIds, onNavigateElement, onClose }) => {
  return (
    <aside className="right-dock">
      <div className="inspector-hdr">
        <span style={{ fontSize: 11.5, fontWeight: 800, color: "#091e36", textTransform: "uppercase", letterSpacing: "0.5px", display: "flex", alignItems: "center", gap: 6 }}>
          <Cpu size={14} color="#005b94" /> Element Inspector
        </span>
        {onClose && (
          <button className="btn btn-sm" style={{ padding: "2px 6px" }} onClick={onClose} title="Hide Inspector">
            <X size={13} />
          </button>
        )}
      </div>

      {!item ? (
        <div className="inspector-body" style={{ color: "#64748b", fontSize: 12.2, lineHeight: 1.6 }}>
          Click any <strong>Requirement</strong>, <strong>Physical Block</strong>, <strong>TPM Budget Bar</strong>, or <strong>IBD Node</strong> to inspect its attributes, ports, traces, findings, and SysML v2 code.
        </div>
      ) : (
        <div className="inspector-body">
          <div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6, marginBottom: 4 }}>
              <span className="chip">{item.stereotype}</span>
              <span className={`chip ${item.status === "PASS" ? "chip-ok" : item.status === "WARN" ? "chip-warn" : "chip-fail"}`}>
                {item.status}
              </span>
            </div>
            <div className="mono" style={{ fontSize: 13.5, fontWeight: 800, color: "#091e36", wordBreak: "break-word" }}>
              {item.title}
            </div>
            <div style={{ fontSize: 12, color: "#475569", marginTop: 4, lineHeight: 1.45 }}>{item.subtitle}</div>
          </div>

          {item.findings.length > 0 && (
            <div style={{ background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 7, padding: 9 }}>
              <div style={{ fontSize: 11, fontWeight: 800, color: "#991b1b", display: "flex", alignItems: "center", gap: 5, marginBottom: 5 }}>
                <AlertTriangle size={13} /> Diagnostics ({item.findings.length})
              </div>
              {item.findings.map((f, i) => (
                <div key={i} style={{ fontSize: 11.5, color: "#7f1d1d", marginBottom: 4, lineHeight: 1.4 }}>
                  <strong>[{f.rule_id}]</strong> {f.message}
                </div>
              ))}
            </div>
          )}

          {Object.keys(item.attributes).length > 0 && (
            <div>
              <div className="dock-title">Properties &amp; Budgets</div>
              <div className="table-wrap">
                <table className="se-table" style={{ fontSize: 11.5 }}>
                  <tbody>
                    {Object.entries(item.attributes).map(([k, v]) => (
                      <tr key={k}>
                        <td style={{ fontWeight: 700, color: "#475569", width: "42%" }}>{k}</td>
                        <td className="mono" style={{ wordBreak: "break-word" }}>{v}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {item.ports && item.ports.length > 0 && (
            <div>
              <div className="dock-title">
                <span>Ports ({item.ports.length})</span>
                <Plug size={12} />
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                {item.ports.map((po, i) => (
                  <div key={i} style={{ display: "flex", justifyContent: "space-between", padding: "5px 8px", background: "#f8fafc", border: "1px solid #e6ecf3", borderRadius: 6, fontSize: 11.3 }}>
                    <span className="mono" style={{ fontWeight: 700 }}>{po.name}</span>
                    <span className={`chip ${po.conjugated ? "chip-ok" : ""}`}>
                      {po.conjugated ? `~${po.port_def}` : po.port_def} ({po.direction})
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {item.flows && item.flows.length > 0 && (
            <div>
              <div className="dock-title">Directed Flows ({item.flows.length})</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                {item.flows.slice(0, 6).map((fl, i) => (
                  <div key={i} style={{ padding: "6px 8px", background: "#f8fafc", border: "1px solid #e6ecf3", borderRadius: 6, fontSize: 11.2 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 700 }}>
                      <span className="mono">{fl.payload}</span>
                      {fl.dal && <span className="chip">{fl.dal}</span>}
                    </div>
                    <div className="mono" style={{ color: "#475569", fontSize: 10.6, marginTop: 2 }}>
                      {fl.from} → {fl.to}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {item.links && Object.values(item.links).some((arr) => arr.length > 0) && (
            <div>
              <div className="dock-title">
                <span>Traceability Links</span>
                <Link2 size={12} />
              </div>
              {Object.entries(item.links).map(([group, vals]) =>
                vals.length === 0 ? null : (
                  <div key={group} style={{ marginBottom: 6 }}>
                    <div style={{ fontSize: 10.5, fontWeight: 700, color: "#64748b", textTransform: "capitalize", marginBottom: 3 }}>
                      {group.replace(/_/g, " ")}
                    </div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                      {vals.map((v) => {
                        const navTarget = v.split(" ")[0];
                        const clickable = allElementIds.has(navTarget);
                        return (
                          <span
                            key={v}
                            className={`chip ${clickable ? "chip-btn" : ""}`}
                            onClick={clickable ? () => onNavigateElement(navTarget) : undefined}
                            title={clickable ? `Inspect ${navTarget}` : v}
                          >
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

          {item.sysml_snippet && (
            <div>
              <div className="dock-title">
                <span>SysML v2 Source</span>
                <Code2 size={12} />
              </div>
              <SysmlCodeViewer code={item.sysml_snippet} height={220} compact />
            </div>
          )}
        </div>
      )}
    </aside>
  );
};
