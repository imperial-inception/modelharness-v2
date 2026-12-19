import React, { useMemo, useState } from "react";
import {
  Box,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Folder,
  FolderOpen,
  FolderTree,
  Search,
  ShieldAlert,
  X,
} from "lucide-react";
import type { ModelSnapshot, PresetProject, TreeReq } from "../types";

interface Props {
  projects: PresetProject[];
  activeProjectId: string;
  loading: boolean;
  snapshot: ModelSnapshot | null;
  selectedElementId: string | null;
  onLoadProject: (id: string) => void;
  onSelectElement: (id: string) => void;
  onClose?: () => void;
}

type BrowserTab = "containment" | "hierarchy" | "projects";

export const ExplorerDock: React.FC<Props> = ({
  projects,
  activeProjectId,
  loading,
  snapshot,
  selectedElementId,
  onLoadProject,
  onSelectElement,
  onClose,
}) => {
  const [tab, setTab] = useState<BrowserTab>("containment");
  const [search, setSearch] = useState("");
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    reqs: true,
    physical: true,
    logical: false,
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
  const filteredProjects = projects.filter(
    (p) => !q || p.title.toLowerCase().includes(q) || p.subtitle.toLowerCase().includes(q)
  );

  return (
    <section className="tool-window explorer-win" role="navigation" aria-label="Model Explorer">
      {/* Aligned 34px Titled Window Header */}
      <div className="win-header">
        <span className="win-title">
          <FolderTree size={13} color="var(--accent)" /> Model Explorer
        </span>
        {onClose && (
          <button
            type="button"
            className="tb-btn"
            style={{ height: 22, padding: "0 4px" }}
            onClick={onClose}
            title="Hide Model Explorer ([)"
            aria-label="Hide Model Explorer"
          >
            <X size={12.5} />
          </button>
        )}
      </div>

      {/* Clean Segmented Sub-Tabs */}
      <div className="win-subtabs" role="tablist" aria-label="Explorer views">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "containment"}
          className={`win-subtab ${tab === "containment" ? "active" : ""}`}
          onClick={() => setTab("containment")}
        >
          Containment
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "hierarchy"}
          className={`win-subtab ${tab === "hierarchy" ? "active" : ""}`}
          onClick={() => setTab("hierarchy")}
        >
          Spec Tree
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "projects"}
          className={`win-subtab ${tab === "projects" ? "active" : ""}`}
          onClick={() => setTab("projects")}
        >
          Projects
        </button>
      </div>

      {/* Filter Input */}
      <div className="cameo-filter-bar">
        <Search size={12} className="cameo-filter-icon" />
        <input
          className="cameo-filter-input"
          placeholder="Filter blocks, reqs, ports..."
          aria-label="Filter model elements"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        {search && (
          <button
            type="button"
            aria-label="Clear filter"
            onClick={() => setSearch("")}
            style={{
              position: "absolute",
              right: 11,
              top: "50%",
              transform: "translateY(-50%)",
              background: "none",
              border: "none",
              color: "var(--text-muted)",
              cursor: "pointer",
              padding: 2,
              display: "flex",
            }}
          >
            <X size={12} />
          </button>
        )}
      </div>

      {/* Tree / Projects Body */}
      <div className="tree-scroll">
        {tab === "projects" ? (
          <div>
            {filteredProjects.map((p) => (
              <button
                key={p.id}
                type="button"
                disabled={loading}
                className={`proj-row ${activeProjectId === p.id ? "active" : ""}`}
                onClick={() => {
                  onLoadProject(p.id);
                  setTab("containment");
                }}
                title={p.subtitle}
                aria-current={activeProjectId === p.id ? "true" : undefined}
              >
                <div className="proj-row-top">
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0, overflow: "hidden" }}>
                    <span className={`dot ${p.has_compiled_baseline ? "dot-ok" : "dot-warn"}`} />
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{p.title}</span>
                  </span>
                  {p.id === "pilot3" && <span className="chip chip-accent" style={{ fontSize: 9.2, padding: "0 4px" }}>Flagship</span>}
                </div>
                <span className="proj-row-sub">{p.subtitle}</span>
              </button>
            ))}
          </div>
        ) : !snapshot ? (
          <div style={{ padding: 12, color: "var(--text-muted)", fontSize: 11.6, lineHeight: 1.55 }}>
            No compiled SysML v2 baseline loaded. Choose a reference model from the <strong>Model</strong> selector above or open the <strong>Projects</strong> tab.
          </div>
        ) : tab === "hierarchy" ? (
          <div>
            <div className="tree-root-pkg">
              <Box size={12.5} color="var(--accent)" style={{ flexShrink: 0 }} />
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{snapshot.package_name}</span>
            </div>
            <div className="tree-branch">
              {reqHierarchy.length === 0 ? (
                <div style={{ padding: 8, color: "var(--text-muted)", fontSize: 11.4 }}>No requirements match &ldquo;{search}&rdquo;.</div>
              ) : (
                reqHierarchy.map(({ req, depth }) => (
                  <button
                    key={req.id}
                    type="button"
                    className={`tree-node ${selectedElementId === req.id ? "selected" : ""}`}
                    style={{ paddingLeft: 6 + depth * 13 }}
                    onClick={() => onSelectElement(req.id)}
                    title={req.doc_text}
                  >
                    <span className={`dot ${req.is_suspect || req.has_error ? "dot-fail" : "dot-ok"}`} />
                    <span className="mono" style={{ fontWeight: 700, fontSize: 11.2 }}>{req.id}</span>
                    <span style={{ color: "var(--text-muted)", fontSize: 10, marginLeft: "auto" }}>
                      {req.spec_level ? req.spec_level.replace("Level", "L").split("_")[0] : req.dal}
                    </span>
                  </button>
                ))
              )}
            </div>
          </div>
        ) : (
          <div>
            <div className="tree-root-pkg">
              <Box size={12.5} color="var(--accent)" style={{ flexShrink: 0 }} />
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{snapshot.package_name}</span>
            </div>

            <div className="tree-branch">
              {/* Physical Architecture */}
              <div
                className="tree-group-hdr"
                role="button"
                tabIndex={0}
                onClick={() => toggle("physical")}
                onKeyDown={(e) => e.key === "Enter" && toggle("physical")}
              >
                {openGroups.physical ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                {openGroups.physical ? <FolderOpen size={12} color="#c59338" /> : <Folder size={12} color="#c59338" />}
                <span>01 Physical Architecture</span>
                <span className="tree-count">{filteredParts.length}</span>
              </div>
              {openGroups.physical && (
                <div className="tree-branch">
                  {filteredParts.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      className={`tree-node ${selectedElementId === p.id ? "selected" : ""}`}
                      onClick={() => onSelectElement(p.id)}
                      title={`${p.name} : ${p.type_name}`}
                    >
                      <span className={`dot ${p.has_error ? "dot-fail" : "dot-ok"}`} />
                      <span className="stereo">{p.stereotype}</span>
                      <span>{p.name}</span>
                    </button>
                  ))}
                </div>
              )}

              {/* Requirements */}
              <div
                className="tree-group-hdr"
                role="button"
                tabIndex={0}
                onClick={() => toggle("reqs")}
                onKeyDown={(e) => e.key === "Enter" && toggle("reqs")}
              >
                {openGroups.reqs ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                {openGroups.reqs ? <FolderOpen size={12} color="#c59338" /> : <Folder size={12} color="#c59338" />}
                <span>02 Requirements</span>
                <span className="tree-count">{filteredReqs.length}</span>
              </div>
              {openGroups.reqs && (
                <div className="tree-branch">
                  {filteredReqs.map((r) => (
                    <button
                      key={r.id}
                      type="button"
                      className={`tree-node ${selectedElementId === r.id ? "selected" : ""}`}
                      onClick={() => onSelectElement(r.id)}
                      title={r.doc_text}
                    >
                      {r.has_error || r.is_suspect ? (
                        <ShieldAlert size={11} color="#dc2626" style={{ flexShrink: 0 }} />
                      ) : (
                        <CheckCircle2 size={11} color="#16a34a" style={{ flexShrink: 0 }} />
                      )}
                      <span className="stereo">«req»</span>
                      <span className="mono" style={{ fontSize: 11.2 }}>{r.id}</span>
                    </button>
                  ))}
                </div>
              )}

              {/* Logical Behavior */}
              <div
                className="tree-group-hdr"
                role="button"
                tabIndex={0}
                onClick={() => toggle("logical")}
                onKeyDown={(e) => e.key === "Enter" && toggle("logical")}
              >
                {openGroups.logical ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                {openGroups.logical ? <FolderOpen size={12} color="#c59338" /> : <Folder size={12} color="#c59338" />}
                <span>03 Logical Behavior</span>
                <span className="tree-count">{filteredLogical.length}</span>
              </div>
              {openGroups.logical && (
                <div className="tree-branch">
                  {filteredLogical.map((l) => (
                    <button
                      key={l.id}
                      type="button"
                      className={`tree-node ${selectedElementId === l.id ? "selected" : ""}`}
                      onClick={() => onSelectElement(l.id)}
                    >
                      <span className="stereo">{l.stereotype}</span>
                      <span>{l.name}</span>
                    </button>
                  ))}
                </div>
              )}

              {/* Verification Cases */}
              <div
                className="tree-group-hdr"
                role="button"
                tabIndex={0}
                onClick={() => toggle("ver")}
                onKeyDown={(e) => e.key === "Enter" && toggle("ver")}
              >
                {openGroups.ver ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                {openGroups.ver ? <FolderOpen size={12} color="#c59338" /> : <Folder size={12} color="#c59338" />}
                <span>04 Verification Cases</span>
                <span className="tree-count">{filteredVers.length}</span>
              </div>
              {openGroups.ver && (
                <div className="tree-branch">
                  {filteredVers.map((v) => (
                    <button
                      key={v.id}
                      type="button"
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
        )}
      </div>
    </section>
  );
};
