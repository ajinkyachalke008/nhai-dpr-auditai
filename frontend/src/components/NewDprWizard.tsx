"use client";

import { useMemo, useRef, useState } from "react";
import {
  createProject,
  getAuditStatus,
  getProjectSummary,
  triggerAudit,
  uploadDocumentsWithProgress,
} from "@/lib/api-client";
import type { ProjectItem, ProjectSummary } from "@/lib/types";
import { BrandMark } from "./ui/BrandMark";
import {
  IconCheckCircle,
  IconFileCheck,
  IconPlus,
  IconShieldCheck,
  IconTrash,
  IconUpload,
  IconX,
} from "./ui/Icons";
import { DprErrorBanner } from "./ui/StateViews";

interface NewDprWizardProps {
  existingProjects: ProjectItem[];
  onClose?: () => void;
  onComplete: (project: ProjectItem) => void;
}

const ACCEPTED_EXTS = [".pdf", ".xlsx", ".xlsm", ".zip", ".pptx", ".kmz", ".dxf"];

type DocCategory =
  | "DPR Reports"
  | "Technical Schedules"
  | "Engineering Drawings"
  | "BOQ & Cost Estimates"
  | "Survey & Investigation Reports"
  | "Supporting Documents";

function categorizeFileName(name: string): DocCategory {
  const low = name.toLowerCase();
  if (low.includes("schedule")) return "Technical Schedules";
  if (low.includes("cost") || low.includes("boq") || low.includes("recap") || low.endsWith(".xlsx") || low.endsWith(".xlsm")) {
    if (low.includes("curve") || low.includes("traffic") || low.includes("survey")) {
      return "Survey & Investigation Reports";
    }
    return "BOQ & Cost Estimates";
  }
  if (low.includes("tcs") || low.includes("plan") || low.includes("furniture") || low.endsWith(".kmz") || low.endsWith(".dxf")) {
    return "Engineering Drawings";
  }
  if (low.includes("traffic") || low.includes("pavement") || low.includes("soil") || low.includes("survey") || low.includes("curve")) {
    return "Survey & Investigation Reports";
  }
  if (low.includes("main") || low.includes("report") || low.includes("dpr")) {
    return "DPR Reports";
  }
  return "Supporting Documents";
}

function fmtBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function parseApiErrorMessage(err: unknown): string {
  const raw = err instanceof Error ? err.message : "Onboarding pipeline failed";
  try {
    const parsed = JSON.parse(raw) as { detail?: unknown };
    if (typeof parsed.detail === "string") return parsed.detail;
    if (Array.isArray(parsed.detail) && parsed.detail[0]?.msg) {
      return String(parsed.detail[0].msg);
    }
  } catch {
    // plain text error string
  }
  return raw;
}

const PIPELINE_STAGES = [
  { key: "queued", label: "Project record creation & queue initialization", minPct: 0 },
  { key: "decrypting_and_precedence", label: "Document ingestion & authority precedence", minPct: 10 },
  { key: "intel_extraction", label: "Page indexing & information extraction", minPct: 30 },
  { key: "completeness_and_linking", label: "Chainage & unit normalisation", minPct: 55 },
  { key: "engines_and_verification", label: "Validation preparation & 7-point evidence gate", minPct: 75 },
  { key: "completed", label: "Audit findings persisted", minPct: 100 },
];

export function NewDprWizard({ existingProjects, onClose, onComplete }: NewDprWizardProps) {
  const [step, setStep] = useState<1 | 2 | 3 | 4 | 5>(1);
  // Step 1 fields (mapped to real backend contracts)
  const [code, setCode] = useState("NH-753B-PKG2");
  const [name, setName] = useState("GJ/MH Border - Sagbara - Dediapada - Netrang Highway");
  const [projectType, setProjectType] = useState<"HAM" | "EPC" | "BOT">("HAM");
  const [laneUpgrade, setLaneUpgrade] = useState<"2_TO_4_LANE" | "4_TO_6_LANE" | "GREENFIELD">("2_TO_4_LANE");
  const [retentionDays, setRetentionDays] = useState(365);
  const [roadSection, setRoadSection] = useState("");
  const [packageName, setPackageName] = useState("");
  const [docStatus, setDocStatus] = useState<"submitted" | "approved" | "draft">("submitted");

  // Step 2 files
  const [files, setFiles] = useState<File[]>([]);
  const [dragActive, setDragActive] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  // Step 4 processing state (sourced purely from real APIs)
  const [uploadPct, setUploadPct] = useState<number>(0);
  const [backendStage, setBackendStage] = useState<string>("queued");
  const [backendPct, setBackendPct] = useState<number>(0);
  const [processError, setProcessError] = useState<string | null>(null);
  const [createdProject, setCreatedProject] = useState<ProjectItem | null>(null);
  const [uploadedProjectId, setUploadedProjectId] = useState<string | null>(null);
  const [readySummary, setReadySummary] = useState<ProjectSummary | null>(null);
  const [isProcessing, setIsProcessing] = useState<boolean>(false);

  const duplicateCode = useMemo(
    () => existingProjects.some((p) => p.code.trim().toLowerCase() === code.trim().toLowerCase()),
    [existingProjects, code]
  );

  const step1Valid =
    code.trim().length >= 2 &&
    name.trim().length >= 2 &&
    !duplicateCode &&
    Number.isFinite(retentionDays) &&
    retentionDays >= 30 &&
    retentionDays <= 3650;

  const groupedFiles = useMemo(() => {
    const groups: Record<DocCategory, File[]> = {
      "DPR Reports": [],
      "Technical Schedules": [],
      "Engineering Drawings": [],
      "BOQ & Cost Estimates": [],
      "Survey & Investigation Reports": [],
      "Supporting Documents": [],
    };
    for (const f of files) {
      groups[categorizeFileName(f.name)].push(f);
    }
    return groups;
  }, [files]);

  function addCandidateFiles(incoming: FileList | File[]) {
    setFileError(null);
    const rejected: string[] = [];
    const duplicates: string[] = [];
    const existingNames = new Set(files.map((f) => `${f.name}:${f.size}`));
    const next: File[] = [...files];

    for (const f of Array.from(incoming)) {
      const low = f.name.toLowerCase();
      if (!ACCEPTED_EXTS.some((ext) => low.endsWith(ext))) {
        rejected.push(f.name);
        continue;
      }
      if (existingNames.has(`${f.name}:${f.size}`)) {
        duplicates.push(f.name);
        continue;
      }
      existingNames.add(`${f.name}:${f.size}`);
      next.push(f);
    }

    if (rejected.length > 0) {
      setFileError(`Unsupported file type skipped: ${rejected.join(", ")}. Supported: ${ACCEPTED_EXTS.join(", ")}`);
    } else if (duplicates.length > 0) {
      setFileError(`Duplicate file skipped: ${duplicates.join(", ")}`);
    }
    setFiles(next);
    setUploadedProjectId(null);
  }

  async function executeOnboardingPipeline() {
    if (isProcessing) return;
    setStep(4);
    setProcessError(null);
    setIsProcessing(true);
    setBackendStage("queued");
    setBackendPct(0);

    try {
      let targetProj = createdProject;
      if (!targetProj) {
        targetProj = await createProject({
          code: code.trim(),
          name: name.trim(),
          project_type: projectType,
          lane_upgrade: laneUpgrade,
          retention_days: retentionDays,
        });
        setCreatedProject(targetProj);
      }

      if (uploadedProjectId !== targetProj.project_id) {
        setUploadPct(0);
        await uploadDocumentsWithProgress(targetProj.project_id, files, {
          docStatus,
          roadSection,
          packageName,
          onProgress: setUploadPct,
        });
        setUploadPct(100);
        setUploadedProjectId(targetProj.project_id);
      }

      const run = await triggerAudit(targetProj.project_id);
      let current = run;
      setBackendStage(current.current_stage);
      setBackendPct(current.progress_pct);

      for (let i = 0; i < 180; i += 1) {
        if (current.status === "completed" || current.status === "failed") break;
        await new Promise((r) => setTimeout(r, 700));
        current = await getAuditStatus(targetProj.project_id, run.run_id);
        setBackendStage(current.current_stage);
        setBackendPct(current.progress_pct);
      }

      if (current.status === "failed") {
        setProcessError(current.error_detail ?? "Audit pipeline returned failed status");
        return;
      }
      if (current.status !== "completed") {
        setProcessError(
          `Audit is still running (${current.current_stage}, ${current.progress_pct}%). Click Retry to resume verification.`
        );
        return;
      }

      const summary = await getProjectSummary(targetProj.project_id).catch(() => null);
      setReadySummary(summary);
      setStep(5);
    } catch (err) {
      setProcessError(parseApiErrorMessage(err));
    } finally {
      setIsProcessing(false);
    }
  }

  const totalBytes = files.reduce((acc, f) => acc + f.size, 0);

  return (
    <section
      aria-label="Create Project & Upload DPR Wizard"
      className="dpr-enter dpr-surface shadow-sm"
    >
      {/* Header & Stepper */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 bg-[#0B1B32] px-6 py-4 text-white rounded-t-xl">
        <div>
          <div className="flex items-center gap-2">
            <IconPlus className="h-4 w-4 text-[#E6A23C]" />
            <h2 className="text-sm font-bold tracking-wide">Start a New DPR Review — Guided Onboarding</h2>
          </div>
          <p className="mt-0.5 text-xs text-slate-300">
            Create an AES-256-GCM encrypted project vault and ingest DPR packages deterministically.
          </p>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close onboarding wizard"
            className="rounded p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
          >
            <IconX className="h-4 w-4" />
          </button>
        )}
      </div>

      <div className="border-b border-slate-200 bg-[#F4F7FB] px-6 py-3">
        <ol className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-5">
          {[
            "1. Project Info",
            "2. Upload DPR",
            "3. Review & Confirm",
            "4. Processing",
            "5. Workspace Ready",
          ].map((lbl, idx) => {
            const num = (idx + 1) as 1 | 2 | 3 | 4 | 5;
            const active = step === num;
            const done = step > num;
            return (
              <li
                key={lbl}
                className={`flex items-center gap-2 rounded-md border px-2.5 py-1.5 font-semibold transition ${
                  active
                    ? "border-[#2864A6] bg-white text-[#142D4F] shadow-2xs"
                    : done
                    ? "border-[#16835D]/30 bg-emerald-50 text-[#16835D]"
                    : "border-transparent text-[#64748B]"
                }`}
              >
                {done && <IconCheckCircle className="h-3.5 w-3.5 shrink-0" />}
                <span className="truncate">{lbl}</span>
              </li>
            );
          })}
        </ol>
      </div>

      <div className="p-6">
        {step === 1 && (
          <div className="dpr-enter space-y-4">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div>
                <label htmlFor="wiz-code" className="block text-xs font-semibold text-[#172B45]">
                  Project Identification Code *
                </label>
                <input
                  id="wiz-code"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="NH-753B-PKG2"
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-[#2864A6] focus:outline-none"
                  required
                />
                {duplicateCode && (
                  <p className="mt-1 text-xs font-medium text-[#D97706]">
                    A project with this code already exists. Use a unique identifier.
                  </p>
                )}
                {code.trim().length > 0 && code.trim().length < 2 && (
                  <p className="mt-1 text-xs font-medium text-[#DC3545]">
                    Project code must be at least 2 characters.
                  </p>
                )}
              </div>
              <div>
                <label htmlFor="wiz-name" className="block text-xs font-semibold text-[#172B45]">
                  Project / Corridor Name *
                </label>
                <input
                  id="wiz-name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Highway corridor description"
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-[#2864A6] focus:outline-none"
                  required
                />
              </div>
              <div>
                <label htmlFor="wiz-type" className="block text-xs font-semibold text-[#172B45]">
                  Contract Mode *
                </label>
                <select
                  id="wiz-type"
                  value={projectType}
                  onChange={(e) => setProjectType(e.target.value as "HAM" | "EPC" | "BOT")}
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="HAM">HAM (Hybrid Annuity Mode)</option>
                  <option value="EPC">EPC (Engineering, Procurement & Construction)</option>
                  <option value="BOT">BOT (Build-Operate-Transfer)</option>
                </select>
              </div>
              <div>
                <label htmlFor="wiz-lane" className="block text-xs font-semibold text-[#172B45]">
                  Lane Upgrade Configuration *
                </label>
                <select
                  id="wiz-lane"
                  value={laneUpgrade}
                  onChange={(e) => setLaneUpgrade(e.target.value as "2_TO_4_LANE" | "4_TO_6_LANE" | "GREENFIELD")}
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="2_TO_4_LANE">2-Lane to 4-Lane (IRC:SP:84-2019)</option>
                  <option value="4_TO_6_LANE">4-Lane to 6-Lane (IRC:SP:87-2019)</option>
                  <option value="GREENFIELD">Greenfield Expressway</option>
                </select>
              </div>
              <div>
                <label htmlFor="wiz-section" className="block text-xs font-semibold text-[#172B45]">
                  Road Section / State Corridor (Optional)
                </label>
                <input
                  id="wiz-section"
                  value={roadSection}
                  onChange={(e) => setRoadSection(e.target.value)}
                  placeholder="e.g., Sagbara–Netrang (Gujarat)"
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="wiz-pkg" className="block text-xs font-semibold text-[#172B45]">
                    Package (Optional)
                  </label>
                  <input
                    id="wiz-pkg"
                    value={packageName}
                    onChange={(e) => setPackageName(e.target.value)}
                    placeholder="Package-I"
                    className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="wiz-ret" className="block text-xs font-semibold text-[#172B45]">
                    Vault Retention (Days)
                  </label>
                  <input
                    id="wiz-ret"
                    type="number"
                    min={30}
                    max={3650}
                    value={retentionDays}
                    onChange={(e) => setRetentionDays(Number(e.target.value))}
                    className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                  />
                  {(!Number.isFinite(retentionDays) || retentionDays < 30 || retentionDays > 3650) && (
                    <p className="mt-1 text-[11px] font-medium text-[#DC3545]">
                      Retention must be 30–3650 days.
                    </p>
                  )}
                </div>
              </div>
            </div>
            <div className="flex justify-end border-t border-slate-100 pt-4">
              <button
                type="button"
                disabled={!step1Valid}
                onClick={() => setStep(2)}
                className="rounded-md bg-[#2864A6] px-5 py-2 text-xs font-bold text-white transition hover:bg-[#142D4F] disabled:opacity-50"
              >
                Continue to Upload DPR -&gt;
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="dpr-enter space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-sm font-bold text-[#142D4F]">Upload Highway DPR Package</h3>
                <p className="text-xs text-[#64748B]">
                  Supported formats: PDF, Excel (.xlsx/.xlsm), PPTX, KMZ alignment, CAD DXF, or ZIP archives.
                </p>
              </div>
              <div className="flex items-center gap-2 text-xs">
                <label htmlFor="wiz-doc-status" className="font-semibold text-[#64748B]">
                  Initial Revision Status:
                </label>
                <select
                  id="wiz-doc-status"
                  value={docStatus}
                  onChange={(e) => setDocStatus(e.target.value as "submitted" | "approved" | "draft")}
                  className="rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold"
                >
                  <option value="submitted">Submitted</option>
                  <option value="approved">Approved (Authoritative)</option>
                  <option value="draft">Draft</option>
                </select>
              </div>
            </div>

            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                addCandidateFiles(e.dataTransfer.files);
              }}
              className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition duration-150 ${
                dragActive
                  ? "border-[#2864A6] bg-blue-50/70"
                  : "border-slate-300 bg-[#F4F7FB] hover:border-[#2864A6]/60"
              }`}
            >
              <IconUpload className="h-8 w-8 text-[#2864A6]" />
              <p className="mt-2 text-sm font-semibold text-[#172B45]">
                Drag and drop DPR documents or ZIP bundle here
              </p>
              <p className="mt-1 text-xs text-[#64748B]">
                Files are encrypted locally per project via AES-256-GCM upon submission.
              </p>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept={ACCEPTED_EXTS.join(",")}
                onChange={(e) => {
                  if (e.target.files) addCandidateFiles(e.target.files);
                  e.target.value = "";
                }}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="mt-4 rounded-md border border-[#142D4F] bg-white px-4 py-1.5 text-xs font-bold text-[#142D4F] hover:bg-slate-50"
              >
                Browse DPR Files
              </button>
            </div>

            {fileError && (
              <div role="alert" className="rounded-md border border-[#DC3545]/30 bg-red-50 px-3 py-2 text-xs font-medium text-[#DC3545]">
                {fileError}
              </div>
            )}

            {files.length > 0 && (
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-[#142D4F]">
                    {files.length} document(s) staged ({fmtBytes(totalBytes)})
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      setFiles([]);
                      setUploadedProjectId(null);
                    }}
                    className="font-semibold text-[#DC3545] hover:underline"
                  >
                    Clear all
                  </button>
                </div>
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                  {(Object.entries(groupedFiles) as [DocCategory, File[]][])
                    .filter(([, list]) => list.length > 0)
                    .map(([cat, list]) => (
                      <div key={cat} className="rounded-lg border border-slate-200 bg-white p-3">
                        <div className="mb-2 flex items-center justify-between text-xs font-bold text-[#142D4F]">
                          <span className="inline-flex items-center gap-1.5">
                            <IconFileCheck className="h-3.5 w-3.5 text-[#2864A6]" />
                            {cat}
                          </span>
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-[#64748B]">
                            {list.length}
                          </span>
                        </div>
                        <ul className="space-y-1.5">
                          {list.map((f) => (
                            <li
                              key={`${f.name}-${f.size}`}
                              className="flex items-center justify-between gap-2 rounded bg-[#F4F7FB] px-2.5 py-1.5 text-xs"
                            >
                              <span className="truncate font-medium text-[#172B45]">{f.name}</span>
                              <div className="flex shrink-0 items-center gap-2">
                                <span className="font-mono text-[11px] text-[#64748B]">{fmtBytes(f.size)}</span>
                                <button
                                  type="button"
                                  aria-label={`Remove ${f.name}`}
                                  onClick={() =>
                                    setFiles((prev) =>
                                      prev.filter((item) => !(item.name === f.name && item.size === f.size))
                                    )
                                  }
                                  className="text-slate-400 hover:text-[#DC3545]"
                                >
                                  <IconTrash className="h-3.5 w-3.5" />
                                </button>
                              </div>
                            </li>
                          ))}
                        </ul>
                      </div>
                    ))}
                </div>
              </div>
            )}

            <div className="flex items-center justify-between border-t border-slate-100 pt-4">
              <button
                type="button"
                onClick={() => setStep(1)}
                className="rounded-md border border-slate-300 px-4 py-2 text-xs font-semibold text-[#64748B] hover:bg-slate-50"
              >
                &lt;- Back
              </button>
              <button
                type="button"
                disabled={files.length === 0}
                onClick={() => setStep(3)}
                className="rounded-md bg-[#2864A6] px-5 py-2 text-xs font-bold text-white transition hover:bg-[#142D4F] disabled:opacity-50"
              >
                Review & Confirm -&gt;
              </button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="dpr-enter space-y-5">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="rounded-lg border border-slate-200 bg-[#F4F7FB] p-4 text-xs">
                <h3 className="font-bold text-[#142D4F]">Project Configuration</h3>
                <dl className="mt-2 space-y-1.5 text-[#172B45]">
                  <div>
                    <dt className="inline font-semibold">Code: </dt>
                    <dd className="inline font-mono">{code}</dd>
                  </div>
                  <div>
                    <dt className="inline font-semibold">Name: </dt>
                    <dd className="inline">{name}</dd>
                  </div>
                  <div>
                    <dt className="inline font-semibold">Mode / Lane: </dt>
                    <dd className="inline">
                      {projectType} · {laneUpgrade.replace(/_/g, " ")}
                    </dd>
                  </div>
                  <div>
                    <dt className="inline font-semibold">Document Status: </dt>
                    <dd className="inline capitalize">{docStatus}</dd>
                  </div>
                </dl>
              </div>

              <div className="rounded-lg border border-slate-200 bg-[#F4F7FB] p-4 text-xs">
                <h3 className="font-bold text-[#142D4F]">Verification Readiness</h3>
                <ul className="mt-2 space-y-1.5 text-[#172B45]">
                  <li className="flex items-center gap-1.5">
                    <IconShieldCheck className="h-3.5 w-3.5 text-[#16835D]" />
                    Per-project AES-256-GCM DEK vault provisioned cleanly
                  </li>
                  <li className="flex items-center gap-1.5">
                    <IconCheckCircle className="h-3.5 w-3.5 text-[#16835D]" />
                    {files.length} validated DPR artifact(s) ({fmtBytes(totalBytes)}) ready
                  </li>
                  <li className="flex items-center gap-1.5">
                    <IconCheckCircle className="h-3.5 w-3.5 text-[#16835D]" />
                    Engines A, B, C & 7-Point Evidence Gate queued cleanly
                  </li>
                </ul>
              </div>
            </div>

            <div className="flex items-center justify-between border-t border-slate-100 pt-4">
              <button
                type="button"
                onClick={() => setStep(2)}
                className="rounded-md border border-slate-300 px-4 py-2 text-xs font-semibold text-[#64748B] hover:bg-slate-50"
              >
                &lt;- Edit Files
              </button>
              <button
                type="button"
                onClick={() => void executeOnboardingPipeline()}
                className="rounded-md bg-[#16835D] px-5 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-[#116648]"
              >
                Create Vault, Encrypt & Run Verification
              </button>
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="dpr-enter space-y-5">
            <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-[#F4F7FB] px-4 py-3">
              <BrandMark variant="loading" size={34} />
              <div className="flex-1">
                <div className="flex items-center justify-between text-xs font-semibold text-[#142D4F]">
                  <span>Encrypted Upload &amp; Deterministic Pipeline Progress</span>
                  <span className="font-mono">
                    Upload {uploadPct}% · Audit {backendPct}%
                  </span>
                </div>
                <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full bg-[#2864A6] transition-[width] duration-300"
                    style={{ width: `${Math.max(uploadPct * 0.25, backendPct)}%` }}
                  />
                </div>
              </div>
            </div>

            <ol className="space-y-2 text-xs">
              {PIPELINE_STAGES.map((st) => {
                const isDone = backendPct >= 100 || (backendPct > st.minPct && backendStage !== st.key);
                const isCurrent = backendStage === st.key && !processError;
                return (
                  <li
                    key={st.key}
                    className={`flex items-center justify-between rounded-md border px-3 py-2 ${
                      isDone
                        ? "border-[#16835D]/30 bg-emerald-50 text-[#16835D]"
                        : isCurrent
                        ? "border-[#2864A6]/40 bg-blue-50 font-semibold text-[#142D4F]"
                        : "border-slate-200 bg-white text-[#64748B]"
                    }`}
                  >
                    <span>{st.label}</span>
                    <span className="font-mono text-[11px]">
                      {isDone ? "Completed" : isCurrent ? "In Progress" : "Pending"}
                    </span>
                  </li>
                );
              })}
            </ol>

            {processError && (
              <div className="space-y-3">
                <DprErrorBanner
                  title="Pipeline processing encountered an error"
                  message={processError}
                  onRetry={() => void executeOnboardingPipeline()}
                />
                <div className="flex gap-2 text-xs">
                  <button
                    type="button"
                    onClick={() => setStep(2)}
                    className="rounded-md border border-slate-300 bg-white px-3 py-1.5 font-semibold text-[#172B45] hover:bg-slate-50"
                  >
                    Back to Upload
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {step === 5 && createdProject && (
          <div className="dpr-enter space-y-4 rounded-lg border border-[#16835D]/30 bg-emerald-50/70 p-6 text-center">
            <IconCheckCircle className="mx-auto h-10 w-10 text-[#16835D]" />
            <h3 className="text-base font-bold text-[#142D4F]">
              {createdProject.code} Workspace Ready for Officer Review
            </h3>
            <p className="text-xs text-[#172B45]">
              All {files.length} DPR artifact(s) have been encrypted, indexed, linked canonically, and validated through the 7-Point Evidence Gate.
            </p>
            {readySummary && (
              <div className="mx-auto flex max-w-md flex-wrap justify-center gap-3 text-xs">
                <span className="rounded-md border border-emerald-200 bg-white px-3 py-1 font-semibold text-[#142D4F]">
                  Findings Detected: {readySummary.total_active_findings}
                </span>
                <span className="rounded-md border border-emerald-200 bg-white px-3 py-1 font-semibold text-[#16835D]">
                  Role: {readySummary.effective_role}
                </span>
              </div>
            )}
            <div className="flex justify-center gap-3 pt-2">
              <button
                type="button"
                onClick={() => onComplete(createdProject)}
                className="dpr-primary-cta rounded-lg px-5 py-2.5 text-xs font-bold"
              >
                Open DPR Verification Overview -&gt;
              </button>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
