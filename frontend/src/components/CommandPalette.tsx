import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  Box,
  FileText,
  Gauge,
  Hammer,
  Layers,
  Network,
  Search,
  ShieldCheck,
  X,
} from "lucide-react";
import type { MainTab, ModelSnapshot, PresetProject } from "../types";

export interface CommandAction {
  id: string;
  label: string;
  sub: string;
  group: "Tabs" | "Projects" | "Requirements" | "Physical Blocks" | "TPM Budgets";
  icon: React.ReactNode;
  run: () => void;
}

interface Props {
  open: boolean;
  onClose: () => void;
  projects: PresetProject[];
  snapshot: ModelSnapshot | null;
  onJumpTab: (tab: MainTab) => void;
  onLoadProject: (id: string) => void;
  onSelectElement: (id: string) => void;
}

export const CommandPalette: React.FC<Props> = ({
  open,
  onClose,
  projects,
  snapshot,
  onJumpTab,
  onLoadProject,
  onSelectElement,
}) => {
  const [query, setQuery] = useState("");
  const [cursor, setCursor] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      setQuery("");
      setCursor(0);
      setTimeout(() => inputRef.current?.focus(), 20);
    }
  }, [open]);

  const actions = useMemo<CommandAction[]>(() => {
    const list: CommandAction[] = [
      { id: "tab-diagrams", label: "Diagrams & Matrices", sub: "Shortcut: 1 · Interactive Cameo IBD, Req Trace, SE Vee, RTM, ICD & N²", group: "Tabs", icon: <Network size={14} />, run: () => onJumpTab("diagrams") },
      { id: "tab-overview", label: "Overview & TPMs", sub: "Shortcut: 2 · ISO 15288 gates, KPIs & unit-aware TPM rollups", group: "Tabs", icon: <Activity size={14} />, run: () => onJumpTab("overview") },
      { id: "tab-specs", label: "Specs & Quality Gate", sub: "Shortcut: 3 · Import DOORS/ReqIF, Quarantine & Layer 1 AI", group: "Tabs", icon: <FileText size={14} />, run: () => onJumpTab("specs") },
      { id: "tab-allocate", label: "Allocate & SysML v2", sub: "Shortcut: 4 · Gate 1 tables, SHA-256 seal & deterministic build", group: "Tabs", icon: <Hammer size={14} />, run: () => onJumpTab("allocate") },
      { id: "tab-audit", label: "Audit & ECR Lab", sub: "Shortcut: 5 · 14-rule audit, What-If ECR, SPOF & AST Diff", group: "Tabs", icon: <ShieldCheck size={14} />, run: () => onJumpTab("audit") },
    ];

    projects.forEach((p) => {
      list.push({
        id: `proj-${p.id}`,
        label: `Load Project: ${p.title}`,
        sub: p.subtitle,
        group: "Projects",
        icon: <Layers size={14} />,
        run: () => onLoadProject(p.id),
      });
    });

    if (snapshot) {
      snapshot.tree.requirements.forEach((r) => {
        list.push({
          id: `req-${r.id}`,
          label: r.id,
          sub: r.doc_text || r.name,
          group: "Requirements",
          icon: <FileText size={14} />,
          run: () => onSelectElement(r.id),
        });
      });
      snapshot.tree.physical.forEach((p) => {
        list.push({
          id: `part-${p.id}`,
          label: p.name,
          sub: `${p.stereotype} · ${p.type_name}`,
          group: "Physical Blocks",
          icon: <Box size={14} />,
          run: () => onSelectElement(p.id),
        });
      });
      snapshot.tpm_budgets.forEach((b) => {
        list.push({
          id: `tpm-${b.id}`,
          label: b.constraint,
          sub: `${b.actual} ${b.operator} ${b.limit} (Margin: ${b.margin})`,
          group: "TPM Budgets",
          icon: <Gauge size={14} />,
          run: () => onSelectElement(b.id),
        });
      });
    }
    return list;
  }, [projects, snapshot, onJumpTab, onLoadProject, onSelectElement]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return actions.slice(0, 14);
    return actions
      .filter((a) => a.label.toLowerCase().includes(q) || a.sub.toLowerCase().includes(q) || a.group.toLowerCase().includes(q))
      .slice(0, 18);
  }, [actions, query]);

  useEffect(() => {
    setCursor(0);
  }, [query]);

  if (!open) return null;

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") {
      e.preventDefault();
      onClose();
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      setCursor((c) => (filtered.length ? (c + 1) % filtered.length : 0));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setCursor((c) => (filtered.length ? (c - 1 + filtered.length) % filtered.length : 0));
    } else if (e.key === "Enter" && filtered[cursor]) {
      e.preventDefault();
      filtered[cursor].run();
      onClose();
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Quick Jump Command Palette" onClick={onClose}>
      <div className="cmd-modal" onClick={(e) => e.stopPropagation()} onKeyDown={handleKeyDown}>
        <div className="cmd-input-row">
          <Search size={16} color="var(--text-muted)" />
          <input
            ref={inputRef}
            className="cmd-input"
            placeholder="Jump to a tab, project, requirement, block, or TPM budget..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose} aria-label="Close Quick Jump">
            <X size={14} />
          </button>
        </div>

        <div className="cmd-results">
          {filtered.length === 0 ? (
            <div style={{ padding: 20, textAlign: "center", color: "var(--text-muted)", fontSize: 12.5 }}>
              No matching views, projects, or model elements for &ldquo;{query}&rdquo;.
            </div>
          ) : (
            filtered.map((item, idx) => (
              <button
                key={item.id}
                type="button"
                className={`cmd-item ${idx === cursor ? "selected" : ""}`}
                onMouseEnter={() => setCursor(idx)}
                onClick={() => {
                  item.run();
                  onClose();
                }}
              >
                <div className="cmd-item-left">
                  <span style={{ color: idx === cursor ? "var(--accent)" : "var(--text-muted)", flexShrink: 0 }}>
                    {item.icon}
                  </span>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                      {item.label}
                    </div>
                    <div className="cmd-item-sub">{item.sub}</div>
                  </div>
                </div>
                <span className="chip" style={{ flexShrink: 0, fontSize: 9.8 }}>{item.group}</span>
              </button>
            ))
          )}
        </div>

        <div className="cmd-foot">
          <span><span className="kbd-mini">↑↓</span> Navigate &nbsp; <span className="kbd-mini">Enter</span> Select &nbsp; <span className="kbd-mini">Esc</span> Close</span>
          <span><span className="kbd-mini">1</span>–<span className="kbd-mini">5</span> Tabs &nbsp; <span className="kbd-mini">[</span>/<span className="kbd-mini">]</span> Docks</span>
        </div>
      </div>
    </div>
  );
};
