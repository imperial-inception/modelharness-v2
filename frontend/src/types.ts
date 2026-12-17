export type ProjectionMode = "vanilla" | "metadata_tags" | "semantic_dsl";
export type MainTab = "overview" | "specs" | "allocate" | "diagrams" | "audit";

export interface PresetProject {
  id: string;
  title: string;
  subtitle: string;
  pack_id: string;
  has_compiled_baseline: boolean;
}

export interface FaultSample {
  key: string;
  name: string;
  rule_hint: string;
}

export interface PackSummary {
  pack_id: string;
  name: string;
  version: string;
  description: string;
  default_projection: ProjectionMode;
  assurance_levels: string[];
  verification_methods: string[];
  categories: string[];
  hierarchy_levels: string[];
}

export interface PresetsCatalog {
  ok: boolean;
  projects: PresetProject[];
  fault_samples: FaultSample[];
  packs: PackSummary[];
  llm: {
    provider: string;
    model: string;
    base_url: string;
    embedding_model: string;
  };
}

export interface RequirementRow {
  req_id: string;
  parent_req_id: string | null;
  text: string;
  dal: string;
  verification_method: string;
  owner: string;
  category: string;
  spec_level: string;
  doc_section: string;
  rationale_note: string;
}

export interface ScreenedReq {
  req_id: string;
  parent_req_id: string | null;
  raw_text: string;
  dal: string;
  verification_method: string;
  owner: string;
  ears_pattern: string;
  is_compound: boolean;
  missing_fields: string[];
  vague_terms: string[];
  quarantine_reasons: string[];
  status: "PASS" | "QUARANTINE";
  inferred_category: string;
  spec_level: string;
  populated_slots: string[];
  missing_slots: string[];
  remediation_hints: string[];
  advisories: string[];
}

export interface ScreeningSummary {
  total: number;
  passed_count: number;
  quarantined_count: number;
  passed: ScreenedReq[];
  quarantined: ScreenedReq[];
}

export interface Finding {
  rule_id: string;
  severity: string;
  element: string;
  message: string;
  details: Record<string, unknown>;
}

export interface RuleSummary {
  rule_id: string;
  name: string;
  status: "PASS" | "FAIL" | "WARN" | "SKIPPED";
  error_count: number;
  warning_count: number;
  notes: string;
}

export interface ValidationData {
  model_path: string;
  profile: string;
  passed: boolean;
  target_packages: string[];
  element_counts?: {
    semantic: number;
    named: number;
    total_ast: number;
    cameo_bundle_estimate: number;
  };
  traceability_metrics?: {
    forward_coverage_pct: number;
    backward_traceability_pct: number;
    untraced_elements: string[];
  };
  error_count?: number;
  warning_count?: number;
  findings: Finding[];
  rule_summaries: RuleSummary[];
  math_checks: Record<string, unknown>[];
}

export interface TpmBudget {
  id: string;
  constraint: string;
  expression: string;
  operator: string;
  actual: string;
  limit: string;
  margin: string;
  unit: string;
  actual_num: number | null;
  limit_num: number | null;
  utilization_pct: number | null;
  passed: boolean;
  tone: "ok" | "warn" | "fail";
  traced_req_id: string;
}

export interface TreeReq {
  id: string;
  name: string;
  parent_id: string | null;
  children: string[];
  doc_text: string;
  category: string;
  spec_level: string;
  dal: string;
  satisfied_by: string[];
  verified_by: { name: string; method: string; dal: string }[];
  is_suspect: boolean;
  has_error: boolean;
}

export interface TreePart {
  id: string;
  name: string;
  type_name: string;
  stereotype: string;
  is_soi: boolean;
  is_external: boolean;
  is_switch: boolean;
  switch_id: string | null;
  port_count: number;
  has_error: boolean;
}

export interface ElementInspectorItem {
  id: string;
  kind: "req" | "part" | "budget" | "action" | "state" | "verification";
  title: string;
  stereotype: string;
  subtitle: string;
  status: string;
  attributes: Record<string, string>;
  ports?: { name: string; port_def: string; conjugated: boolean; direction: string }[];
  flows?: { name: string; from: string; to: string; payload: string; dal: string }[];
  links?: Record<string, string[]>;
  findings: Finding[];
  sysml_snippet: string;
}

export interface BlastRadiusData {
  seed_req_ids: string[];
  impacted_requirements: string[];
  impacted_parts: string[];
  impacted_ports_and_flows: string[];
  verification_cases_to_rerun: { verifier: string; req_id: string; method: string; dal: string }[];
  total_impacted_items: number;
}

export interface ModelSnapshot {
  ok: boolean;
  package_name: string;
  sysml_text: string;
  validation: ValidationData;
  tpm_budgets: TpmBudget[];
  tree: {
    requirements: TreeReq[];
    logical: { id: string; name: string; stereotype: string; substates?: string[]; allocated_to?: string[] }[];
    physical: TreePart[];
    port_defs: string[];
    verifications: { id: string; name: string; method: string; dal: string; req_id: string }[];
  };
  elements: Record<string, ElementInspectorItem>;
  rtm_rows: Record<string, string>[];
  icd_rows: Record<string, string>[];
  n2: { components: string[]; grid: Record<string, string> };
  audit_rows: Record<string, unknown>[];
  svgs: {
    se_vee_closure: string;
    requirement_linkage: string;
    interconnection_ibd: string;
  };
  focus_req_id: string | null;
  blast_radius: BlastRadiusData | null;
}

export interface GateTables {
  architecture_rows: Record<string, unknown>[];
  interface_rows: Record<string, unknown>[];
  budget_rows: Record<string, unknown>[];
  anatomy_rows: Record<string, unknown>[];
}

export interface GateItem {
  req_id: string;
  bundle: {
    req_id: string;
    parent_req_id: string | null;
    raw_text: string;
    dal: string;
    verification_method: string;
    owner: string;
    confidence: number;
    rag_citations: string[];
    ambiguity_flags: string[];
    claims: unknown[];
  };
  tables: GateTables;
  edited?: boolean;
  override_rationale?: string;
}

export interface GateState {
  package_name: string;
  soi_name: string;
  bundle_sha256: string;
  standard_sha256: string;
  bundled_sha256: string;
  standard_sysml: string;
  bundled_sysml: string;
  items: GateItem[];
  repeatability_hashes?: string[];
}

export interface WorkspaceLoadResponse {
  ok: boolean;
  preset_id: string;
  title: string;
  pack_id: string;
  projection_mode: ProjectionMode;
  csv_text: string;
  column_mapping: Record<string, string>;
  raw_rows: RequirementRow[];
  screening: ScreeningSummary;
  gate: GateState | null;
  snapshot: ModelSnapshot | null;
}

export interface WhatIfResponse {
  ok: boolean;
  switch_drill_note: string;
  original_text: string;
  edited_text: string;
  word_diff: { op: "eq" | "add" | "del"; text: string }[];
  validation: ValidationData;
  blast_radius: BlastRadiusData | null;
  proposed_budget_impact: {
    constraint: string;
    actual: string;
    old_limit: string;
    new_limit: string;
    new_margin: string;
    passed: boolean;
  }[];
}

export interface DiffResponse {
  ok: boolean;
  diff: {
    has_changes: boolean;
    load_errors: string[];
    changes: { category: string; change_type: string; element: string; summary: string }[];
  };
}
