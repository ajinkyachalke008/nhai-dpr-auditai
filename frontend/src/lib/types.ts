export type UserRole = "admin" | "reviewing_officer" | "reviewer" | "auditor";

export type FindingStatus =
  | "Potential discrepancy"
  | "Evidence verified"
  | "Needs manual verification"
  | "Not verifiable"
  | "Accepted"
  | "Rejected"
  | "superseded"
  | "resolved_by_revision";

export type BoqClassification =
  | "Confirmed arithmetic error"
  | "Potential duplicate"
  | "Unit/quantity mismatch";

export type CompletenessState = "Found" | "Not verified" | "Missing" | "Unreadable";

export interface AuthUser {
  user_id: string;
  email: string;
  full_name: string;
  global_role: UserRole;
}

export interface ProjectItem {
  project_id: string;
  code: string;
  name: string;
  project_type: "HAM" | "EPC" | "BOT";
  lane_upgrade: "2_TO_4_LANE" | "4_TO_6_LANE" | "GREENFIELD";
  design_start_m?: number | null;
  design_end_m?: number | null;
  retention_days: number;
  created_at: string;
}

export interface ProjectSummary {
  project: ProjectItem;
  effective_role: UserRole;
  latest_run: {
    run_id: string;
    status: string;
    progress_pct: number;
    current_stage: string;
  } | null;
  severity_counts: Record<string, number>;
  total_active_findings: number;
}

export interface DocumentItem {
  document_id: string;
  project_id: string;
  doc_name: string;
  doc_type: string;
  revision_number: string;
  revision_seq: number;
  issue_date: string | null;
  status: "draft" | "submitted" | "approved" | "superseded";
  road_section: string | null;
  package_name: string | null;
  sha256: string;
  mime_type: string;
  byte_size: number;
  page_count: number | null;
  is_authoritative: boolean;
  supersedes_document_id: string | null;
  created_at: string;
}

export interface CompletenessCheckItem {
  check_id: string;
  required_item_key: string;
  display_name: string;
  is_conditional: boolean;
  state: CompletenessState;
  matched_document_id: string | null;
  reason: string;
  checked_at: string;
}

export interface SevenPointEvidence {
  document_id: string;
  document_name: string;
  page: number | null;
  sheet_name?: string | null;
  row?: number | null;
  col?: string | null;
  value: unknown;
  table_or_element_ref: string;
  unit: string;
  comparison_pair: Record<string, unknown>;
  tolerance: Record<string, unknown>;
  verification_mode: "numeric_match" | "absence_check" | "citation_check" | "cross_doc_comparison";
  bbox: [number, number, number, number] | null;
  quote: string;
  verified: boolean;
  verification_failure_reason?: string | null;
}

export interface FindingItem {
  finding_id: string;
  project_id: string;
  audit_run_id: string;
  rule_id: string;
  engine: "A" | "B" | "C";
  severity: "Critical" | "Major" | "Minor" | "Advisory" | string;
  title: string;
  finding_text: string;
  boq_classification: BoqClassification | null;
  status: FindingStatus;
  fingerprint: string;
  chainage_m: number | null;
  doc_type: string | null;
  evidence_json: SevenPointEvidence[];
  code_ref: string | null;
  suggested_action: string | null;
  machine_generated: boolean;
  prior_finding_id: string | null;
  created_at: string;
}

export interface DisambiguationCandidate {
  structure_id: string;
  canonical_key: string;
  chainage_m: number;
  chainage_label: string;
  chainage_basis: string;
  side: string;
  delta_m: number;
}

export interface UncertainMatchItem {
  match_id: string;
  source_record: {
    structure_type: string;
    chainage_m: number;
    chainage_label: string;
    chainage_basis: string;
    side: string;
  };
  candidate_structures: DisambiguationCandidate[];
  uncertainty_reason: string;
  confidence: number;
  status: "pending" | "linked" | "split" | "ignored";
  resolved_structure_id: string | null;
  officer_note: string | null;
}

export interface AuditRunItem {
  run_id: string;
  project_id: string;
  status: "queued" | "running" | "completed" | "failed";
  progress_pct: number;
  current_stage: string;
  error_detail: string | null;
  metrics_json: Record<string, unknown>;
  started_at: string;
  completed_at: string | null;
}

export interface AuditLogItem {
  event_id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  actor_id: string | null;
  details: Record<string, unknown>;
  created_at: string | null;
}

export interface EvaluationResponse {
  ground_truth: Record<string, unknown>;
  synthetic_harness_isolated: Record<string, unknown> | null;
}
