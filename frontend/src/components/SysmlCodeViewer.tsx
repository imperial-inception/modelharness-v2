import React, { useMemo, useState } from "react";
import { Check, Copy, Search, WrapText } from "lucide-react";

const KEYWORDS = new Set([
  "package", "private", "public", "import", "part", "port", "item", "action",
  "state", "requirement", "verification", "constraint", "attribute", "def",
  "assert", "satisfy", "by", "verify", "allocate", "to", "from", "of", "flow",
  "connect", "bind", "exhibit", "perform", "in", "out", "doc", "objective",
  "end", "connection", "metadata", "redefines", "subsets",
]);

function highlightLine(line: string): React.ReactNode {
  const trimmed = line.trim();
  if (trimmed.startsWith("/*") || trimmed.startsWith("*") || trimmed.startsWith("//")) {
    return <span className="code-cmt">{line}</span>;
  }
  const tokens = line.split(/(\s+|"[^"]*"|@[A-Za-z_]\w*|#[A-Za-z_]\w*|[{}();:,[\]]+)/g);
  return tokens.map((tok, idx) => {
    if (!tok) return null;
    if (tok.startsWith('"') && tok.endsWith('"')) return <span key={idx} className="code-str">{tok}</span>;
    if (tok.startsWith("@") || tok.startsWith("#")) return <span key={idx} className="code-meta">{tok}</span>;
    if (KEYWORDS.has(tok)) return <span key={idx} className="code-kw">{tok}</span>;
    return <React.Fragment key={idx}>{tok}</React.Fragment>;
  });
}

interface Props {
  code: string;
  height?: number | string;
  compact?: boolean;
  highlightToken?: string | null;
}

export const SysmlCodeViewer: React.FC<Props> = ({ code, height = 480, compact = false, highlightToken }) => {
  const [wrap, setWrap] = useState(true);
  const [copied, setCopied] = useState(false);
  const [query, setQuery] = useState("");

  const lines = useMemo(() => (code || "// No SysML v2 model generated yet.").split("\n"), [code]);
  const filterQ = (query || highlightToken || "").trim().toLowerCase();

  const handleCopy = () => {
    navigator.clipboard?.writeText(code || "").catch(() => {});
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      {!compact && (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
          <div style={{ position: "relative", flex: 1, maxWidth: 260 }}>
            <Search size={13} style={{ position: "absolute", left: 8, top: 8, color: "#64748b" }} />
            <input
              className="search-input"
              style={{ marginBottom: 0, paddingLeft: 26, height: 29, fontSize: 11.5 }}
              placeholder="Find symbol in SysML v2..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <div style={{ display: "flex", gap: 6 }}>
            <button className={`btn btn-sm ${wrap ? "btn-primary" : ""}`} onClick={() => setWrap((w) => !w)}>
              <WrapText size={13} /> Wrap
            </button>
            <button className="btn btn-sm" onClick={handleCopy}>
              {copied ? <Check size={13} /> : <Copy size={13} />} {copied ? "Copied" : "Copy"}
            </button>
          </div>
        </div>
      )}
      <div className={`code-pane ${wrap ? "wrap" : "nowrap"}`} style={{ maxHeight: height, minHeight: compact ? 80 : 320 }}>
        {lines.map((ln, i) => {
          const isMatch = Boolean(filterQ && ln.toLowerCase().includes(filterQ));
          return (
            <div
              key={i}
              style={{
                display: "flex",
                gap: 10,
                background: isMatch ? "rgba(56, 189, 248, 0.16)" : undefined,
                borderRadius: 3,
                padding: "0 4px",
              }}
            >
              <span style={{ color: "#475569", userSelect: "none", minWidth: 30, textAlign: "right", flexShrink: 0 }}>
                {i + 1}
              </span>
              <span style={{ flex: 1 }}>{highlightLine(ln)}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};
