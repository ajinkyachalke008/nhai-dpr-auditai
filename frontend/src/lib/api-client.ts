import type {
  AuditDiffResponse,
  AuditLogItem,
  AuditRunItem,
  AuditRunSummary,
  AuthUser,
  CompletenessCheckItem,
  CorridorData,
  DocumentItem,
  EvaluationResponse,
  EvidenceInspectPayload,
  FindingItem,
  ProjectDashboard,
  ProjectItem,
  ProjectSummary,
  SeedSampleResponse,
  SignoffSeal,
  UncertainMatchItem,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

const TOKEN_KEY = "dpr_auditai_token";
const USER_KEY = "dpr_auditai_user";

export function getStoredToken(): string | null {
  if (typeof window === "undefined" || typeof window.localStorage?.getItem !== "function") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): AuthUser | null {
  if (typeof window === "undefined" || typeof window.localStorage?.getItem !== "function") return null;
  const raw = window.localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function setAuthSession(token: string, user: AuthUser): void {
  if (typeof window === "undefined" || typeof window.localStorage?.setItem !== "function") return;
  window.localStorage.setItem(TOKEN_KEY, token);
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuthSession(): void {
  if (typeof window === "undefined" || typeof window.localStorage?.removeItem !== "function") return;
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(USER_KEY);
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers, credentials: "include" });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function login(email: string, password: string): Promise<{ access_token: string; user: AuthUser }> {
  const data = await apiFetch<{ access_token: string; user: AuthUser }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setAuthSession(data.access_token, data.user);
  return data;
}

export async function listProjects(): Promise<ProjectItem[]> {
  return apiFetch<ProjectItem[]>("/projects");
}

export async function createProject(payload: {
  code: string;
  name: string;
  project_type: "HAM" | "EPC" | "BOT";
  lane_upgrade: "2_TO_4_LANE" | "4_TO_6_LANE" | "GREENFIELD";
  retention_days?: number;
}): Promise<ProjectItem> {
  return apiFetch<ProjectItem>("/projects", { method: "POST", body: JSON.stringify(payload) });
}

export async function getProjectSummary(pid: string): Promise<ProjectSummary> {
  return apiFetch<ProjectSummary>(`/projects/${pid}`);
}

export async function listDocuments(pid: string): Promise<DocumentItem[]> {
  return apiFetch<DocumentItem[]>(`/projects/${pid}/documents`);
}

export async function uploadDocuments(pid: string, files: File[], docStatus = "submitted"): Promise<DocumentItem[]> {
  const fd = new FormData();
  for (const f of files) fd.append("files", f);
  fd.append("doc_status", docStatus);
  return apiFetch<DocumentItem[]>(`/projects/${pid}/documents/upload`, { method: "POST", body: fd });
}

export function uploadDocumentsWithProgress(
  pid: string,
  files: File[],
  options: {
    docStatus?: string;
    roadSection?: string;
    packageName?: string;
    onProgress?: (pct: number) => void;
  } = {}
): Promise<DocumentItem[]> {
  return new Promise((resolve, reject) => {
    const fd = new FormData();
    for (const f of files) fd.append("files", f);
    fd.append("doc_status", options.docStatus ?? "submitted");
    if (options.roadSection?.trim()) fd.append("road_section", options.roadSection.trim());
    if (options.packageName?.trim()) fd.append("package_name", options.packageName.trim());

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/projects/${pid}/documents/upload`);
    xhr.withCredentials = true;
    const token = getStoredToken();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);

    xhr.upload.onprogress = (evt) => {
      if (evt.lengthComputable && options.onProgress) {
        options.onProgress(Math.round((evt.loaded / evt.total) * 100));
      }
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText) as DocumentItem[]);
        } catch {
          reject(new Error("Invalid JSON response from upload endpoint"));
        }
      } else {
        reject(new Error(xhr.responseText || `Upload failed with HTTP ${xhr.status}`));
      }
    };
    xhr.onerror = () => reject(new Error("Network error during encrypted document upload"));
    xhr.send(fd);
  });
}

export async function overrideAuthority(
  pid: string,
  did: string,
  payload: { status: "draft" | "submitted" | "approved" | "superseded"; is_authoritative: boolean; reason: string }
): Promise<DocumentItem> {
  return apiFetch<DocumentItem>(`/projects/${pid}/documents/${did}/authority`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function getCompleteness(pid: string): Promise<CompletenessCheckItem[]> {
  return apiFetch<CompletenessCheckItem[]>(`/projects/${pid}/completeness`);
}

export async function triggerAudit(pid: string): Promise<AuditRunItem> {
  return apiFetch<AuditRunItem>(`/projects/${pid}/audits/run`, { method: "POST" });
}

export async function getAuditStatus(pid: string, runId: string): Promise<AuditRunItem> {
  return apiFetch<AuditRunItem>(`/projects/${pid}/audits/${runId}`);
}

export async function listAuditRuns(pid: string): Promise<AuditRunSummary[]> {
  return apiFetch<AuditRunSummary[]>(`/projects/${pid}/audits`);
}

export async function getAuditDiff(
  pid: string,
  baseRunId?: string,
  targetRunId?: string
): Promise<AuditDiffResponse> {
  const qs = new URLSearchParams();
  if (baseRunId) qs.set("base_run_id", baseRunId);
  if (targetRunId) qs.set("target_run_id", targetRunId);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return apiFetch<AuditDiffResponse>(`/projects/${pid}/audits/diff${suffix}`);
}

export async function listDisambiguation(pid: string): Promise<UncertainMatchItem[]> {
  return apiFetch<UncertainMatchItem[]>(`/projects/${pid}/disambiguation`);
}

export async function resolveDisambiguation(
  pid: string,
  mid: string,
  payload: { resolution: "linked" | "split" | "ignored"; resolved_structure_id?: string | null; officer_note?: string }
): Promise<{ match_id: string; status: string }> {
  return apiFetch<{ match_id: string; status: string }>(`/projects/${pid}/disambiguation/${mid}/resolve`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function listFindings(pid: string, query = ""): Promise<FindingItem[]> {
  return apiFetch<FindingItem[]>(`/projects/${pid}/findings${query}`);
}

export async function transitionFinding(
  pid: string,
  fid: string,
  payload: { to_status: string; rationale?: string }
): Promise<FindingItem> {
  return apiFetch<FindingItem>(`/projects/${pid}/findings/${fid}/status`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function updateFindingObservation(
  pid: string,
  fid: string,
  payload: {
    title?: string;
    finding_text?: string;
    severity?: string;
    suggested_action?: string;
    rationale: string;
  }
): Promise<FindingItem> {
  return apiFetch<FindingItem>(`/projects/${pid}/findings/${fid}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function inspectEvidence(
  pid: string,
  fid: string,
  idx: number
): Promise<EvidenceInspectPayload> {
  return apiFetch<EvidenceInspectPayload>(`/projects/${pid}/evidence/${fid}/inspect?idx=${idx}`);
}

export async function listAuditLogs(pid: string): Promise<AuditLogItem[]> {
  return apiFetch<AuditLogItem[]>(`/projects/${pid}/audit-logs`);
}

export async function getEvaluation(): Promise<EvaluationResponse> {
  return apiFetch<EvaluationResponse>("/evaluation");
}

export function complianceReportUrl(fmt: "md" | "json"): string {
  return `${API_BASE}/evaluation/compliance-report?fmt=${fmt}`;
}

export function documentFileUrl(pid: string, did: string): string {
  return `${API_BASE}/projects/${pid}/documents/${did}/file`;
}

export function evidenceRenderUrl(pid: string, fid: string, idx: number, mode: "page" | "crop"): string {
  return `${API_BASE}/projects/${pid}/evidence/${fid}/render?idx=${idx}&mode=${mode}`;
}

export function exportUrl(pid: string, fmt: "docx" | "xlsx" | "pdf" | "json" | "md"): string {
  return `${API_BASE}/projects/${pid}/exports/${fmt}`;
}

export async function getCorridor(pid: string): Promise<CorridorData> {
  return apiFetch<CorridorData>(`/projects/${pid}/corridor`);
}

export async function getExportSeal(pid: string): Promise<SignoffSeal> {
  return apiFetch<SignoffSeal>(`/projects/${pid}/exports/seal`);
}

export async function getProjectDashboard(pid: string): Promise<ProjectDashboard> {
  return apiFetch<ProjectDashboard>(`/projects/${pid}/dashboard`);
}

export async function seedSampleProject(): Promise<SeedSampleResponse> {
  return apiFetch<SeedSampleResponse>("/projects/seed-sample", { method: "POST" });
}
