import type {
  AuditLogItem,
  AuditRunItem,
  AuthUser,
  CompletenessCheckItem,
  CorridorData,
  DocumentItem,
  EvaluationResponse,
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
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function setAuthSession(token: string, user: AuthUser): void {
  window.localStorage.setItem(TOKEN_KEY, token);
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuthSession(): void {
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

export async function listAuditLogs(pid: string): Promise<AuditLogItem[]> {
  return apiFetch<AuditLogItem[]>(`/projects/${pid}/audit-logs`);
}

export async function getEvaluation(): Promise<EvaluationResponse> {
  return apiFetch<EvaluationResponse>("/evaluation");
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
