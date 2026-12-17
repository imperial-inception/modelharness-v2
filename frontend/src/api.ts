import type {
  DiffResponse,
  GateItem,
  ModelSnapshot,
  PresetsCatalog,
  ProjectionMode,
  RequirementRow,
  ScreeningSummary,
  WhatIfResponse,
  WorkspaceLoadResponse,
} from "./types";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const data = await resp.json();
  if (!resp.ok || data.ok === false) {
    throw new Error(data.message || data.error || `Request failed (${resp.status})`);
  }
  return data as T;
}

export const api = {
  getPresets: () => apiFetch<PresetsCatalog>("/api/v1/presets"),

  loadPreset: (preset_id: string, projection_mode?: ProjectionMode) =>
    apiFetch<WorkspaceLoadResponse>("/api/v1/preset/load", {
      method: "POST",
      body: JSON.stringify({ preset_id, projection_mode }),
    }),

  screenRows: (rows: RequirementRow[], pack_id: string, slot_profile: "standard" | "strict") =>
    apiFetch<ScreeningSummary & { ok: boolean }>("/api/v1/screen", {
      method: "POST",
      body: JSON.stringify({ rows, pack_id, slot_profile }),
    }),

  parseFile: (payload: {
    filename: string;
    content_base64?: string;
    content_text?: string;
    pack_id: string;
    slot_profile: "standard" | "strict";
  }) =>
    apiFetch<{
      ok: boolean;
      filename: string;
      pack_id: string;
      column_mapping: Record<string, string>;
      raw_rows: RequirementRow[];
      screening: ScreeningSummary;
    }>("/api/v1/parse-file", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  ragPreview: (rows: RequirementRow[], pack_id: string) =>
    apiFetch<{ ok: boolean; items: { req_id: string; mode: string; citations: string[] }[] }>(
      "/api/v1/rag-preview",
      { method: "POST", body: JSON.stringify({ rows, pack_id }) }
    ),

  extractBatch: (payload: {
    rows: RequirementRow[];
    pack_id: string;
    package_name: string;
    soi_name: string;
    slot_profile: "standard" | "strict";
  }) =>
    apiFetch<{
      ok: boolean;
      package_name: string;
      soi_name: string;
      pack_id: string;
      model_used: string;
      cache_hits_delta: number;
      items: GateItem[];
    }>("/api/v1/extract", { method: "POST", body: JSON.stringify(payload) }),

  sealAndCompile: (payload: {
    package_name: string;
    soi_name: string;
    items: GateItem[];
    reviewer_id: string;
    rationale: string;
    pack_id: string;
    projection_mode: ProjectionMode;
    reqs_csv_text?: string;
    baseline_sysml_text?: string;
    verify_repeatability?: boolean;
  }) =>
    apiFetch<{
      ok: boolean;
      bundle_sha256: string;
      standard_sha256: string;
      bundled_sha256: string;
      standard_sysml: string;
      bundled_sysml: string;
      repeatability_hashes: string[];
      items: GateItem[];
      snapshot: ModelSnapshot;
    }>("/api/v1/seal-and-compile", { method: "POST", body: JSON.stringify(payload) }),

  inspectModel: (payload: {
    sysml_text?: string;
    model_key?: string;
    profile: "general" | "strict";
    pack_id?: string | null;
    reqs_csv_text?: string;
    focus_req_id?: string;
    ibd_filter?: string;
  }) =>
    apiFetch<ModelSnapshot>("/api/v1/inspect", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  whatIfEcr: (payload: {
    sysml_text?: string;
    model_key?: string;
    reqs_csv_text?: string;
    pack_id?: string | null;
    edited_req_id?: string;
    edited_req_text?: string;
    disable_switch?: string;
  }) =>
    apiFetch<WhatIfResponse>("/api/v1/what-if", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  diffModels: (old_sysml_text: string, new_sysml_text: string) =>
    apiFetch<DiffResponse>("/api/v1/diff", {
      method: "POST",
      body: JSON.stringify({ old_sysml_text, new_sysml_text }),
    }),

  watchScan: (payload: { directory: string; profile: "general" | "strict"; pack_id?: string | null }) =>
    apiFetch<{
      ok: boolean;
      directory: string;
      files: { name: string; mtime: number; size: number }[];
      latest: { name: string; path: string; mtime: number } | null;
      snapshot: ModelSnapshot | null;
    }>("/api/v1/watch/scan", { method: "POST", body: JSON.stringify(payload) }),

  downloadReport: async (payload: {
    format: "xlsx" | "html" | "bundled_sysml" | "modular_sysml" | "libraries_zip";
    sysml_text?: string;
    model_key?: string;
    reqs_csv_text?: string;
    pack_id?: string | null;
    profile?: "general" | "strict";
    filenameOverride?: string;
  }) => {
    const resp = await fetch("/api/v1/reports", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ message: "Download failed" }));
      throw new Error(err.message || "Report download failed");
    }
    const blob = await resp.blob();
    const disp = resp.headers.get("Content-Disposition") || "";
    const match = disp.match(/filename="([^"]+)"/);
    const filename = payload.filenameOverride || (match ? match[1] : `modelharness_${payload.format}`);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};
