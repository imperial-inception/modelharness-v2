import React, { useMemo, useState } from "react";
import { Check, Copy, Search, WrapText } from "lucide-react";

const KEYWORDS = new Set([
  "package", "private", "public", "import", "part", "port", "item", "action",
  "state", "requirement", "verification", "constraint", "attribute", "def",
  "assert", "satisfy", "by", "verify", "allocate", "to", "from", "of", "flow",
  "connect", "bind", "exhibit", "perform", "in", "out", "doc", "objective",
  "end", "connection", "metadata", "redefines", "subsets",
]);

function dedentCode(raw: string): string {
  const normalized = (raw || "").replace(/\r\n/g, "\n").replace(/\t/g, "    ");
  const rawLines = normalized.split("\n");
  while (rawLines.length > 0 && rawLines[0].trim() === "") rawLines.shift();
  while (rawLines.length > 0 && rawLines[rawLines.length - 1].trim() === "") rawLines.pop();
  const indents = rawLines
    .filter((ln) => ln.trim().length > 0)
    .map((ln) => {
      const m = ln.match(/^ +/);
      return m ? m[0].length : 0;
    });
  const minIndent = indents.length > 0 ? Math.min(...indents) : 0;
  return minIndent > 0 ? rawLines.map((ln) => ln.slice(minIndent)).join("\n") : rawLines.join("\n");
}

function highlightLine(line: string): React.ReactNode {
  const trimmed = line.trim();
  if (trimmed.startsWith("/*") || trimmed.startsWith("*") || trimmed.startsWith("//")) {
    return <span className="code-cmt">{line}</span>;
  }
  const tokens = line.split(/(\s+|"[^"]*"|'[^']*'|@[A-Za-z_]\w*|#[A-Za-z_]\w*|~[A-Za-z_]\w*|\[[A-Za-z0-9_%/]+\]|[{}();:,<>]+)/g);
  return tokens.map((tok, idx) => {
    if (!tok) return null;
    if ((tok.startsWith('"') && tok.endsWith('"')) || (tok.startsWith("'") && tok.endsWith("'"))) {
      return <span key={idx} className="code-str">{tok}</span>;
    }
    if (tok.startsWith("@") || tok.startsWith("#")) return <span key={idx} className="code-meta">{tok}</span>;
    if (tok.startsWith("~")) return <span key={idx} className="code-conj">{tok}</span>;
    if (tok.startsWith("[") && tok.endsWith("]")) return <span key={idx} className="code-unit">{tok}</span>;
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
  const [wrap, setWrap] = useState(!compact);
  const [copied, setCopied] = useState(false);
  const [query, setQuery] = useState("");

  const displayCode = useMemo(() => {
    const base = code || "// No SysML v2 model generated yet.";
    return compact ? dedentCode(base) : base.replace(/\r\n/g, "\n");
  }, [code, compact]);

  const lines = useMemo(() => displayCode.split("\n"), [displayCode]);
  const filterQ = (query || highlightToken || "").trim().toLowerCase();

  const handleCopy = () => {
    navigator.clipboard?.writeText(displayCode).catch(() => {});
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: compact ? 0 : 6 }}>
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
      <div className={`code-shell ${compact ? "compact" : ""}`}>
        {compact && (
          <div className="code-compact-bar">
            <span className="code-compact-lang">SYSML v2</span>
            <div style={{ display: "flex", gap: 4 }}>
              <button
                type="button"
                className={`code-mini-btn ${wrap ? "active" : ""}`}
                onClick={() => setWrap((w) => !w)}
                title={wrap ? "Disable line wrap" : "Enable line wrap"}
              >
                <WrapText size={11} /> Wrap
              </button>
              <button
                type="button"
                className="code-mini-btn"
                onClick={handleCopy}
                title="Copy snippet"
              >
                {copied ? <Check size={11} /> : <Copy size={11} />} {copied ? "Copied" : "Copy"}
              </button>
            </div>
          </div>
        )}
        <div
          className={`code-pane ${compact ? "compact" : ""} ${wrap ? "wrap" : "nowrap"}`}
          style={{ maxHeight: height, minHeight: compact ? 80 : 320 }}
        >
          {lines.map((ln, i) => {
            const isMatch = Boolean(filterQ && ln.toLowerCase().includes(filterQ));
            return (
              <div
                key={i}
                className="code-line"
                style={{
                  background: isMatch ? "rgba(56, 189, 248, 0.16)" : undefined,
                  width: wrap ? "100%" : "max-content",
                  minWidth: "100%",
                }}
              >
                <span className={`code-ln ${compact ? "compact" : ""}`}>{i + 1}</span>
                <span className="code-text">{highlightLine(ln)}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
