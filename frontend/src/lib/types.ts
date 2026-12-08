export type UserRole = "admin" | "reviewing_officer" | "reviewer" | "auditor";

export type FindingStatus =
  | "Potential discrepancy"
  | "Evidence verified"
  | "Needs manual verification"
  | "Not verifiable"
  | "Clarification requested"
  | "Accepted"
  | "Rejected"
  | "superseded"
  | "resolved_by_revision";

export type BoqClassification =
  | "Confirmed arithmetic error"
  | "Potential duplicate"
  | "Unit/quantity mismatch";

export type CompletenessState =
  | "Missing"
  | "Uploaded but not processed"
  | "Found and successfully processed"
  | "Present but not verified"
  | "Unreadable"
  | "Processing failed";

export type RuleExecutionStatus = "PASS" | "FAIL" | "NOT VERIFIABLE" | "NOT RUN";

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
  nhai_compliance?: NhaiComplianceAudit | null;
}

export interface CorridorStructurePoint {
  structure_id: string;
  canonical_key: string;
  structure_type: string;
  chainage_m: number;
  start_chainage_m: number | null;
  end_chainage_m: number | null;
  chainage_basis: string;
  side: string;
  direction: string;
  engineering_details: Record<string, unknown>;
}

export interface CorridorFindingPin {
  finding_id: string;
  rule_id: string;
  engine: "A" | "B" | "C";
  severity: string;
  status: FindingStatus;
  title: string;
  chainage_m: number | null;
  affected_ranges?: [number, number][];
  affected_chainages?: number[];
}

export interface TcsInterval {
  start_m: number;
  end_m: number;
  label: string;
  length_m?: number;
  lane_config?: string;
  terrain?: string;
  tcs_type?: string;
}

export interface TcsGap {
  start_m: number;
  end_m: number;
  length_m: number;
}

export interface RoadTableSegment {
  kind: "SERVICE_ROAD" | "SLIP_ROAD" | "SEPARATOR" | string;
  start_m: number;
  end_m: number;
  length_m: number | null;
  width_m: number | null;
  side: "LHS" | "RHS" | "BHS" | "BOTH" | "MEDIAN" | "UNKNOWN" | string;
  remark: string;
}

export interface HorizontalCurvePoint {
  curve_no: string;
  ctype: string;
  start_m: number | null;
  end_m: number | null;
  radius_m: number | null;
  min_radius_m: number | null;
  length_m: number | null;
  speed_kmh: number | null;
  code_table: string;
  compliant: boolean;
}

export interface VerticalCurvePoint {
  station: string;
  chainage_m: number | null;
  ctype: "crest" | "sag" | string;
  k_value: number;
  required_k: number | null;
  speed_kmh: number;
  sight: string;
  length_m: number | null;
  compliant: boolean;
}

export interface ClearanceSpecEntry {
  structure_type: string;
  min_vertical_m: number;
  min_horizontal_m: number;
}

export interface BypassInterval {
  name: string;
  existing_start_m: number | null;
  existing_end_m: number | null;
  design_start_m: number | null;
  design_end_m: number | null;
  stated_length_km: number | null;
}

export interface KmzTrack {
  name: string;
  length_km: number;
  points: [number, number][];
}

export interface KmzMarker {
  name: string;
  lon: number;
  lat: number;
}

export interface DxfLayerSummary {
  name: string;
  entity_count: number;
  color: number;
}

export interface DxfVectorPath {
  layer: string;
  closed: boolean;
  points: [number, number][];
}

export interface DxfAnnotationPin {
  text: string;
  layer: string;
  x: number;
  y: number;
  chainage_m: number | null;
  structure_hint: string | null;
}

export interface DxfDrawingData {
  filename: string;
  entity_count: number;
  layers: DxfLayerSummary[];
  bounds: { min_x: number; min_y: number; max_x: number; max_y: number } | null;
  vector_paths: DxfVectorPath[];
  cad_annotations: DxfAnnotationPin[];
  detected_chainages_m: number[];
  detected_structure_pins: DxfAnnotationPin[];
}

export interface XlsxInspectRow {
  row_num: number;
  cells: string[];
  is_header?: boolean;
}

export interface EvidenceInspectPayload {
  kind: "xlsx" | "dxf" | "pdf" | "other";
  document_id: string;
  document_name: string;
  sheet_name?: string;
  available_sheets?: string[];
  target_row?: number | null;
  target_chainage_m?: number | null;
  target_ref?: string | null;
  target_value?: string | null;
  rows?: XlsxInspectRow[];
  drawing?: DxfDrawingData | null;
  page?: number | null;
  quote?: string | null;
}

export interface CorridorData {
  project_id: string;
  project_code: string;
  extent: { start_m: number; end_m: number };
  existing_extent?: { start_m: number; end_m: number } | null;
  design_length_km: number | null;
  stated_length_km: number | null;
  kmz_length_km: number;
  tcs_intervals: TcsInterval[];
  tcs_gaps: TcsGap[];
  road_tables?: RoadTableSegment[];
  clearance_spec?: ClearanceSpecEntry[];
  bypasses?: BypassInterval[];
  kmz_tracks: KmzTrack[];
  kmz_markers: KmzMarker[];
  dxf_drawings?: DxfDrawingData[];
  curves_summary: {
    total_hcurves: number;
    total_vcurves: number;
    flagged_curves: {
      curve_no: string;
      start_m: number | null;
      end_m: number | null;
      radius_m: number | null;
      min_radius_m: number | null;
      speed_kmh: number | null;
    }[];
    hcurves?: HorizontalCurvePoint[];
    vcurves?: VerticalCurvePoint[];
    k_values_table?: Record<string, Record<string, number>>;
  };
  structures: CorridorStructurePoint[];
  findings: CorridorFindingPin[];
}

export interface SignoffSeal {
  seal_sha256: string;
  seal_state: "SEAL_VERIFIED" | "PROVISIONAL_DRAFT";
  total_findings: number;
  accepted_count: number;
  rejected_count: number;
  pending_triage_count: number;
  authoritative_doc_count: number;
  latest_run_id: string | null;
  generated_by: string;
  generated_role: string;
  generated_at_utc: string;
}

export interface RuleOutcome {
  rule_id: string;
  legacy_rule_id: string | null;
  engine: "A" | "B" | "C";
  title: string;
  standard: string;
  clause: string;
  severity: string;
  status: RuleExecutionStatus;
  passed: boolean;
  reason?: string | null;
  checked_count?: number;
  observations_count: number;
  finding_ids: string[];
}

export interface ProjectDashboard {
  project: ProjectItem;
  effective_role: UserRole;
  latest_run: {
    run_id: string;
    status: string;
    progress_pct: number;
    current_stage: string;
  } | null;
  documents_count: number;
  pages_indexed: number;
  checks_run: number;
  checks_executed: number;
  checks_passed: number;
  checks_failed: number;
  checks_not_verifiable: number;
  checks_not_run: number;
  observations_count: number;
  severity_counts: Record<string, number>;
  completeness_summary: Record<string, number>;
  compared_summary: {
    civil_cost_inr?: number | null;
    labour_cess_inr?: number | null;
    gst_inr?: number | null;
    total_a_inr?: number | null;
    hcurves_count?: number;
    vcurves_count?: number;
    structures_design_count?: number;
    structures_existing_count?: number;
    tcs_segments_count?: number;
    design_length_km?: number | null;
    stated_length_km?: number | null;
    road_tables?: Record<string, number>;
  };
  rule_outcomes: RuleOutcome[];
  corridor_summary: Record<string, unknown>;
}

export interface SeedSampleResponse {
  project_id: string;
  code: string;
  run_id: string;
  status: string;
  already_seeded: boolean;
}

export interface AuditRunSummary {
  run_id: string;
  project_id: string;
  status: string;
  progress_pct: number;
  current_stage: string;
  error_detail: string | null;
  started_at: string | null;
  completed_at: string | null;
  findings_total: number | null;
  structures_linked: number | null;
  civil_cost_inr: number | null;
  total_a_inr: number | null;
  design_length_km: number | null;
  tcs_segments_count: number | null;
  dxf_entities_total: number;
  authoritative_doc_count: number;
}

export interface AuditDiffFinding {
  finding_id: string;
  rule_id: string;
  engine: string;
  severity: string;
  title: string;
  status?: string;
  base_status?: string;
  target_status?: string;
  live_status?: string;
  verdict_preserved?: boolean;
  fingerprint: string;
  chainage_m: number | null;
}

export interface AuditDiffDocumentChange {
  doc_type: string;
  change_type: "upgraded" | "added" | "removed" | "unchanged" | "initial";
  base_doc_name: string | null;
  base_revision: string | null;
  target_doc_name: string | null;
  target_revision: string | null;
}

export interface AuditDiffResponse {
  base_run: AuditRunSummary | null;
  target_run: AuditRunSummary | null;
  resolved_findings: AuditDiffFinding[];
  new_findings: AuditDiffFinding[];
  persistent_findings: AuditDiffFinding[];
  document_changes: AuditDiffDocumentChange[];
  metric_deltas: {
    resolved_count?: number;
    new_count?: number;
    persistent_count?: number;
    findings_delta?: number;
    civil_cost_delta_inr?: number | null;
    total_a_delta_inr?: number | null;
    design_length_delta_km?: number | null;
    tcs_segments_delta?: number | null;
    dxf_entities_delta?: number | null;
  };
}

export interface NhaiComplianceSubRequirement {
  name: string;
  status: string;
  detail: string;
}

export interface NhaiComplianceRequirement {
  id: string;
  title: string;
  official_requirement: string;
  primary_status: "YES" | "NO";
  display_status: string;
  implementation_description: string;
  sub_requirements: NhaiComplianceSubRequirement[];
  supported_formats?: string[];
  unsupported_formats?: string[];
  source_references: string[];
  test_evidence: string[];
  last_verification_date: string;
  known_limitations: string[];
  missing_functionality: string[];
}

export interface NhaiComplianceCharacteristic {
  id: string;
  title: string;
  primary_status: "YES" | "NO";
  display_status: string;
  summary: string;
  source_references: string[];
  test_evidence: string[];
  known_limitations: string[];
  missing_functionality: string[];
}

export interface NhaiComplianceDemoRequirement {
  id: string;
  title: string;
  primary_status: "YES" | "NO";
  display_status: string;
  summary: string;
  verified_capabilities: string[];
  limitations: string[];
}

export interface NhaiComplianceAudit {
  audit_title: string;
  team: string;
  verification_date: string;
  disclaimer: string;
  summary: {
    total_requirements: number;
    yes_count: number;
    no_count: number;
    partially_implemented_count: number;
    not_verified_count: number;
    characteristics_yes_count: number;
    characteristics_total: number;
    demo_yes_count: number;
    demo_total: number;
  };
  requirements: NhaiComplianceRequirement[];
  characteristics: NhaiComplianceCharacteristic[];
  demo_requirements: NhaiComplianceDemoRequirement[];
  recommended_fixes: Array<{
    priority: string;
    item: string;
    detail: string;
  }>;
  verified_test_runs: Array<{
    suite: string;
    command: string;
    result: string;
  }>;
}
