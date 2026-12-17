import React, { useMemo, useState } from "react";
import { Box, CheckCircle2, ChevronDown, ChevronRight, FolderTree, Layers, ShieldAlert } from "lucide-react";
import type { ModelSnapshot, PresetProject, TreeReq } from "../types";

interface Props {
  projects: PresetProject[];
  activeProjectId: string;
  loading: boolean;
  snapshot: ModelSnapshot | null;
  selectedElementId: string | null;
  onLoadProject: (id: string) => void;
  onSelectElement: (id: string) => void;
}

export const ExplorerDock: React.FC<Props> = ({
  projects,
  activeProjectId,
  loading,
  snapshot,
  selectedElementId,
  onLoadProject,
  onSelectElement,
}) => {
  const [mode, setMode] = useState<"containment" | "hierarchy">("containment");
  const [search, setSearch] = useState("");
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    reqs: true,
    logical: false,
    physical: true,
    ver: false,
  });

  const q = search.trim().toLowerCase();
  const toggle = (k: string) => setOpenGroups((g) => ({ ...g, [k]: !g[k] }));

  const reqHierarchy = useMemo(() => {
    const reqs = snapshot?.tree.requirements ?? [];
    const byId = new Map(reqs.map((r) => [r.id, r]));
    const roots = reqs.filter((r) => !r.parent_id || !byId.has(r.parent_id));
    const ordered: { req: TreeReq; depth: number }[] = [];
    const visited = new Set<string>();
    const walk = (r: TreeReq, depth: number) => {
      if (visited.has(r.id)) return;
      visited.add(r.id);
      ordered.push({ req: r, depth });
      for (const cid of r.children) {
        const child = byId.get(cid);
        if (child) walk(child, depth + 1);
      }
    };
    roots.forEach((r) => walk(r, 0));
    reqs.forEach((r) => walk(r, 0));
    return ordered.filter(({ req }) => !q || req.id.toLowerCase().includes(q) || req.doc_text.toLowerCase().includes(q));
  }, [snapshot, q]);

  const filteredReqs = (snapshot?.tree.requirements ?? []).filter(
    (r) => !q || r.id.toLowerCase().includes(q) || r.name.toLowerCase().includes(q)
  );
  const filteredLogical = (snapshot?.tree.logical ?? []).filter((l) => !q || l.name.toLowerCase().includes(q));
  const filteredParts = (snapshot?.tree.physical ?? []).filter(
    (p) => !q || p.name.toLowerCase().includes(q) || p.type_name.toLowerCase().includes(q)
  );
  const filteredVers = (snapshot?.tree.verifications ?? []).filter(
    (v) => !q || v.name.toLowerCase().includes(q) || v.req_id.toLowerCase().includes(q)
  );

  return (
    <aside className="left-dock">
      <div className="dock-section">
        <div className="dock-title">
          <span>Reference Projects</span>
          <Layers size={13} />
        </div>
        {projects.map((p) => (
          <button
            key={p.id}
            disabled={loading}
            className={`project-btn ${activeProjectId === p.id ? "active" : ""}`}
            onClick={() => onLoadProject(p.id)}
            title={p.subtitle}
          >
            <span className="project-btn-title">
              <span className={`dot ${p.has_compiled_baseline ? "dot-ok" : "dot-warn"}`} />
              {p.title}
            </span>
            <span className="project-btn-sub">{p.subtitle}</span>
          </button>
        ))}
      </div>

      <div className="explorer-wrap">
        <div className="dock-title">
          <span>Model Explorer</span>
          <FolderTree size={13} />
        </div>

        <div className="explorer-toggle">
          <button className={mode === "containment" ? "active" : ""} onClick={() => setMode("containment")}>
            Containment
          </button>
          <button className={mode === "hierarchy" ? "active" : ""} onClick={() => setMode("hierarchy")}>
            Spec Tree
          </button>
        </div>

        <input
          className="search-input"
          placeholder="Filter blocks, reqs, ports..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        <div className="tree-scroll">
          {!snapshot ? (
            <div style={{ padding: 12, color: "#64748b", fontSize: 11.8, lineHeight: 1.5 }}>
              No compiled model loaded yet. Open a Reference Project above or build from Tab 2.
            </div>
          ) : mode === "hierarchy" ? (
            <div>
              {reqHierarchy.map(({ req, depth }) => (
                <button
                  key={req.id}
                  className={`tree-node ${selectedElementId === req.id ? "selected" : ""}`}
                  style={{ paddingLeft: 8 + depth * 14 }}
                  onClick={() => onSelectElement(req.id)}
                  title={req.doc_text}
                >
                  <span className={`dot ${req.is_suspect || req.has_error ? "dot-fail" : "dot-ok"}`} />
                  <span style={{ fontWeight: 700 }}>{req.id}</span>
                  <span style={{ color: "#64748b", fontSize: 10.5, overflow: "hidden", textOverflow: "ellipsis" }}>
                    {req.spec_level ? req.spec_level.replace("Level", "L").split("_")[0] : req.dal}
                  </span>
                </button>
              ))}
            </div>
          ) : (
            <div>
              <div style={{ fontWeight: 800, color: "#091e36", fontSize: 11.5, padding: "4px 6px 6px", borderBottom: "1px solid #e6ecf3", marginBottom: 4 }}>
                <Box size={12} style={{ verticalAlign: "-2px", marginRight: 5 }} />
                {snapshot.package_name}
              </div>

              {/* Requirements */}
              <div className="tree-group-hdr" onClick={() => toggle("reqs")}>
                {openGroups.reqs ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                Requirements ({filteredReqs.length})
              </div>
              {openGroups.reqs &&
                filteredReqs.map((r) => (
                  <button
                    key={r.id}
                    className={`tree-node ${selectedElementId === r.id ? "selected" : ""}`}
                    onClick={() => onSelectElement(r.id)}
                  >
                    {r.has_error || r.is_suspect ? (
                      <ShieldAlert size={11} color="#dc2626" style={{ flexShrink: 0 }} />
                    ) : (
                      <CheckCircle2 size={11} color="#16a34a" style={{ flexShrink: 0 }} />
                    )}
                    <span className="stereo">«req»</span>
                    <span>{r.id}</span>
                  </button>
                ))}

              {/* Physical */}
              <div className="tree-group-hdr" onClick={() => toggle("physical")}>
                {openGroups.physical ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                Physical ({filteredParts.length} blocks)
              </div>
              {openGroups.physical &&
                filteredParts.map((p) => (
                  <button
                    key={p.id}
                    className={`tree-node ${selectedElementId === p.id ? "selected" : ""}`}
                    onClick={() => onSelectElement(p.id)}
                  >
                    <span className={`dot ${p.has_error ? "dot-fail" : "dot-ok"}`} />
                    <span className="stereo">{p.stereotype}</span>
                    <span>{p.name}</span>
                  </button>
                ))}

              {/* Logical */}
              <div className="tree-group-hdr" onClick={() => toggle("logical")}>
                {openGroups.logical ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                Logical ({filteredLogical.length})
              </div>
              {openGroups.logical &&
                filteredLogical.map((l) => (
                  <button
                    key={l.id}
                    className={`tree-node ${selectedElementId === l.id ? "selected" : ""}`}
                    onClick={() => onSelectElement(l.id)}
                  >
                    <span className="stereo">{l.stereotype}</span>
                    <span>{l.name}</span>
                  </button>
                ))}

              {/* Verification */}
              <div className="tree-group-hdr" onClick={() => toggle("ver")}>
                {openGroups.ver ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                Verification ({filteredVers.length})
              </div>
              {openGroups.ver &&
                filteredVers.map((v) => (
                  <button
                    key={v.id}
                    className={`tree-node ${selectedElementId === v.id ? "selected" : ""}`}
                    onClick={() => onSelectElement(v.id)}
                  >
                    <span className="stereo">«verify»</span>
                    <span>{v.name}</span>
                  </button>
                ))}
            </div>
          )}
        </div>
      </div>
    </aside>
  );
};
