"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  getAuditDiff,
  getAuditStatus,
  listAuditRuns,
  triggerAudit,
  uploadDocumentsWithProgress,
} from "@/lib/api-client";
import { canFinalizeFinding } from "@/lib/rbac";
import type {
  AuditDiffResponse,
  AuditRunSummary,
  UserRole,
} from "@/lib/types";
import { BrandMark } from "./ui/BrandMark";
import { IconCheckCircle, IconGitMerge, IconUpload } from "./ui/Icons";
import { SeverityBadge, StatusBadge } from "./ui/MotionPrimitives";
import { DprEmptyState, DprErrorBanner, DprLoadingState } from "./ui/StateViews";

interface RevisionsDiffPanelProps {
  projectId: string;
  userRole: UserRole;
  onReauditComplete: () => void;
}

function fmtChainageOpt(metres: number | null): string {
  if (metres === null || metres === undefined) return "-";
  const m = Math.round(metres);
  return `${Math.floor(m / 1000)}+${String(m % 1000).padStart(3, "0")}`;
}

function fmtSignedInr(val: number | null | undefined): string {
  if (val === null || val === undefined) return "N/A";
  const prefix = val > 0 ? "+" : val < 0 ? "-" : "";
  return `${prefix}Rs ${Math.abs(val).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

export function RevisionsDiffPanel({
  projectId,
  userRole,
  onReauditComplete,
}: RevisionsDiffPanelProps) {
  const [runs, setRuns] = useState<AuditRunSummary[]>([]);
  const [baseRunId, setBaseRunId] = useState<string>("");
  const [targetRunId, setTargetRunId] = useState<string>("");
  const [diff, setDiff] = useState<AuditDiffResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Revision upload state
  const [revFiles, setRevFiles] = useState<File[]>([]);
  const [docStatus, setDocStatus] = useState<"submitted" | "approved" | "draft">("approved");
  const [busy, setBusy] = useState<boolean>(false);
  const [uploadPct, setUploadPct] = useState<number>(0);
  const [auditStage, setAuditStage] = useState<string>("");
  const [uploadError, setUploadError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const canUpload =
    canFinalizeFinding(userRole) || userRole === "reviewer";

  const loadHistoryAndDiff = useCallback(
    async (bId?: string, tId?: string) => {
      setLoading(true);
      setError(null);
      try {
        const [runList, diffRes] = await Promise.all([
          listAuditRuns(projectId),
          getAuditDiff(projectId, bId || undefined, tId || undefined),
        ]);
        setRuns(runList);
        setDiff(diffRes);
        if (!bId && diffRes.base_run) setBaseRunId(diffRes.base_run.run_id);
        if (!tId && diffRes.target_run) setTargetRunId(diffRes.target_run.run_id);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load audit history & diff");
      } finally {
        setLoading(false);
      }
    },
    [projectId]
  );

  useEffect(() => {
    void loadHistoryAndDiff();
  }, [loadHistoryAndDiff]);

  async function handleCompareSelected() {
    await loadHistoryAndDiff(baseRunId, targetRunId);
  }

  async function handleUploadAndReaudit() {
    if (revFiles.length === 0 || busy) return;
    setBusy(true);
    setUploadError(null);
    setUploadPct(0);
    setAuditStage("Uploading revised artifacts...");

    try {
      await uploadDocumentsWithProgress(projectId, revFiles, {
        docStatus,
        onProgress: setUploadPct,
      });
      setUploadPct(100);
      setAuditStage("Resolving authority precedence & running re-audit...");

      const run = await triggerAudit(projectId);
      let current = run;
      setAuditStage(`${current.current_stage} (${current.progress_pct}%)`);

      for (let i = 0; i < 180; i += 1) {
        if (current.status === "completed" || current.status === "failed") break;
        await new Promise((r) => setTimeout(r, 700));
        current = await getAuditStatus(projectId, run.run_id);
        setAuditStage(`${current.current_stage} (${current.progress_pct}%)`);
      }

      if (current.status === "failed") {
        setUploadError(current.error_detail ?? "Re-audit failed");
        return;
      }
      if (current.status !== "completed") {
        setUploadError("Re-audit is still running; refresh Audit History momentarily.");
        return;
      }

      setRevFiles([]);
      setAuditStage("");
      await loadHistoryAndDiff();
      onReauditComplete();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Revision upload failed");
    } finally {
      setBusy(false);
    }
  }

  const completedRuns = runs.filter((r) => r.status === "completed");

  return (
    <div className="dpr-enter space-y-5">
      {canUpload && (
        <section className="dpr-surface p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-[#142D4F]">
                Upload Revised DPR Package (R1/R2) or CAD .dxf &amp; Re-Audit
              </h3>
              <p className="text-xs text-[#64748B]">
                Supersedes older revisions deterministically via authority precedence and preserves existing Accepted/Rejected officer decisions.
              </p>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <label htmlFor="rev-doc-status" className="font-semibold text-[#64748B]">
                Revision Status:
              </label>
              <select
                id="rev-doc-status"
                value={docStatus}
                onChange={(e) => setDocStatus(e.target.value as "submitted" | "approved" | "draft")}
                className="rounded border border-slate-300 px-2 py-1 text-xs font-semibold"
              >
                <option value="approved">Approved (Authoritative)</option>
                <option value="submitted">Submitted</option>
                <option value="draft">Draft</option>
              </select>
            </div>
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-3">
            <input
              ref={inputRef}
              type="file"
              multiple
              accept=".pdf,.xlsx,.xlsm,.zip,.pptx,.kmz,.dxf"
              onChange={(e) => {
                if (e.target.files) setRevFiles(Array.from(e.target.files));
                e.target.value = "";
              }}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => inputRef.current?.click()}
              className="inline-flex items-center gap-1.5 rounded-md border border-[#142D4F] bg-white px-3.5 py-2 text-xs font-bold text-[#142D4F] hover:bg-slate-50"
            >
              <IconUpload className="h-3.5 w-3.5" />
              Select Revised Files / .dxf
            </button>

            {revFiles.length > 0 && (
              <>
                <span className="text-xs font-semibold text-[#172B45]">
                  {revFiles.map((f) => f.name).join(", ")}
                </span>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleUploadAndReaudit()}
                  className="dpr-primary-cta rounded-md px-4 py-2 text-xs font-bold disabled:opacity-50"
                >
                  {busy ? "Running Re-Audit..." : "Encrypt Revision & Run Re-Audit"}
                </button>
              </>
            )}
          </div>

          {busy && (
            <div className="mt-3 flex items-center gap-3 rounded-md border border-slate-200 bg-[#F4F7FB] px-3 py-2 text-xs text-[#142D4F]">
              <BrandMark variant="loading" size={26} />
              <span className="font-semibold">
                Upload {uploadPct}% · {auditStage}
              </span>
            </div>
          )}

          {uploadError && (
            <div className="mt-3">
              <DprErrorBanner title="Revision Re-Audit Error" message={uploadError} />
            </div>
          )}
        </section>
      )}

      {loading && !diff && (
        <DprLoadingState
          label="Loading audit run history & diff..."
          detail="Comparing run snapshots, document revisions, and officer verdicts"
        />
      )}

      {error && (
        <DprErrorBanner
          title="Revision Diff Unavailable"
          message={error}
          onRetry={() => void loadHistoryAndDiff(baseRunId, targetRunId)}
        />
      )}

      {diff && !loading && (
        <section className="dpr-surface space-y-5 p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <IconGitMerge className="h-4 w-4 text-[#2864A6]" />
              <div>
                <h3 className="text-sm font-bold text-[#142D4F]">
                  Run-vs-Run Verification Diff ({completedRuns.length} Completed Run(s))
                </h3>
                <p className="text-xs text-[#64748B]">
                  Compare baseline vs revised audit runs to confirm defect closure and cost/length changes.
                </p>
              </div>
            </div>

            {completedRuns.length >= 2 && (
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <select
                  aria-label="Baseline run"
                  value={baseRunId}
                  onChange={(e) => setBaseRunId(e.target.value)}
                  className="rounded border border-slate-300 px-2 py-1 font-mono text-xs"
                >
                  {completedRuns.map((r, i) => (
                    <option key={`b-${r.run_id}`} value={r.run_id}>
                      Base #{completedRuns.length - i} ({r.run_id.slice(0, 8)}) · {r.findings_total ?? 0} obs
                    </option>
                  ))}
                </select>
                <span className="font-semibold text-[#64748B]">-&gt;</span>
                <select
                  aria-label="Target run"
                  value={targetRunId}
                  onChange={(e) => setTargetRunId(e.target.value)}
                  className="rounded border border-slate-300 px-2 py-1 font-mono text-xs"
                >
                  {completedRuns.map((r, i) => (
                    <option key={`t-${r.run_id}`} value={r.run_id}>
                      Target #{completedRuns.length - i} ({r.run_id.slice(0, 8)}) · {r.findings_total ?? 0} obs
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  onClick={() => void handleCompareSelected()}
                  className="rounded bg-[#142D4F] px-3 py-1 font-semibold text-white hover:bg-[#2864A6]"
                >
                  Compare
                </button>
              </div>
            )}
          </div>

          {!diff.base_run ? (
            <DprEmptyState
              title="Single Baseline Audit Run"
              description="Upload a revised DPR schedule or DXF drawing above to run a second verification pass and view Resolved vs. New findings."
            />
          ) : (
            <>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div data-severity="success" className="dpr-kpi-card p-3.5">
                  <div className="text-[11px] font-semibold uppercase text-[#64748B]">
                    Resolved by Revision
                  </div>
                  <div className="mt-1 text-2xl font-bold text-[#16835D]">
                    {diff.metric_deltas.resolved_count ?? diff.resolved_findings.length}
                  </div>
                </div>
                <div data-severity="critical" className="dpr-kpi-card p-3.5">
                  <div className="text-[11px] font-semibold uppercase text-[#64748B]">
                    Newly Emerged
                  </div>
                  <div className="mt-1 text-2xl font-bold text-[#DC3545]">
                    {diff.metric_deltas.new_count ?? diff.new_findings.length}
                  </div>
                </div>
                <div className="dpr-kpi-card p-3.5">
                  <div className="text-[11px] font-semibold uppercase text-[#64748B]">
                    Persistent Findings
                  </div>
                  <div className="mt-1 text-2xl font-bold text-[#142D4F]">
                    {diff.metric_deltas.persistent_count ?? diff.persistent_findings.length}
                  </div>
                </div>
                <div className="dpr-kpi-card p-3.5">
                  <div className="text-[11px] font-semibold uppercase text-[#64748B]">
                    Civil Cost Delta
                  </div>
                  <div className="mt-1 text-base font-bold text-[#172B45]">
                    {fmtSignedInr(diff.metric_deltas.civil_cost_delta_inr)}
                  </div>
                </div>
              </div>

              {/* Finding Diff Lists */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
                <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-3.5">
                  <h4 className="text-xs font-bold uppercase tracking-wide text-[#16835D]">
                    Resolved Findings ({diff.resolved_findings.length})
                  </h4>
                  <ul className="mt-2 space-y-2 text-xs">
                    {diff.resolved_findings.length === 0 ? (
                      <li className="text-[#64748B]">None closed in this comparison.</li>
                    ) : (
                      diff.resolved_findings.map((f) => (
                        <li key={f.finding_id} className="rounded border border-emerald-200 bg-white p-2.5">
                          <div className="flex items-center justify-between gap-1">
                            <span className="font-mono font-bold text-[#142D4F]">{f.rule_id}</span>
                            <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-semibold text-[#16835D]">
                              {f.live_status ?? "resolved_by_revision"}
                            </span>
                          </div>
                          <div className="mt-1 font-medium text-[#172B45]">{f.title}</div>
                        </li>
                      ))
                    )}
                  </ul>
                </div>

                <div className="rounded-lg border border-red-200 bg-red-50/40 p-3.5">
                  <h4 className="text-xs font-bold uppercase tracking-wide text-[#DC3545]">
                    New Findings ({diff.new_findings.length})
                  </h4>
                  <ul className="mt-2 space-y-2 text-xs">
                    {diff.new_findings.length === 0 ? (
                      <li className="text-[#64748B]">No new discrepancies introduced.</li>
                    ) : (
                      diff.new_findings.map((f) => (
                        <li key={f.finding_id} className="rounded border border-red-200 bg-white p-2.5">
                          <div className="flex items-center justify-between gap-1">
                            <span className="font-mono font-bold text-[#142D4F]">{f.rule_id}</span>
                            <SeverityBadge severity={f.severity} />
                          </div>
                          <div className="mt-1 font-medium text-[#172B45]">{f.title}</div>
                          {f.chainage_m !== null && (
                            <div className="mt-0.5 font-mono text-[10px] text-[#64748B]">
                              Km {fmtChainageOpt(f.chainage_m)}
                            </div>
                          )}
                        </li>
                      ))
                    )}
                  </ul>
                </div>

                <div className="rounded-lg border border-slate-200 bg-[#F8FAFC] p-3.5">
                  <h4 className="text-xs font-bold uppercase tracking-wide text-[#142D4F]">
                    Persistent &amp; Preserved ({diff.persistent_findings.length})
                  </h4>
                  <ul className="mt-2 space-y-2 text-xs">
                    {diff.persistent_findings.map((f) => (
                      <li key={f.finding_id} className="rounded border border-slate-200 bg-white p-2.5">
                        <div className="flex flex-wrap items-center justify-between gap-1">
                          <span className="font-mono font-bold text-[#142D4F]">{f.rule_id}</span>
                          {f.verdict_preserved ? (
                            <span className="inline-flex items-center gap-1 rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-bold text-[#16835D]">
                              <IconCheckCircle className="h-3 w-3" />
                              Verdict Preserved ({f.target_status})
                            </span>
                          ) : (
                            <StatusBadge status={(f.target_status ?? "Evidence verified") as "Evidence verified"} />
                          )}
                        </div>
                        <div className="mt-1 font-medium text-[#172B45]">{f.title}</div>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Document Revision Matrix */}
              {diff.document_changes.length > 0 && (
                <div className="overflow-x-auto border-t border-slate-100 pt-3">
                  <h4 className="mb-2 text-xs font-bold uppercase tracking-wide text-[#64748B]">
                    Authoritative Document Revision Precedence Changes
                  </h4>
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 uppercase text-[#64748B]">
                        <th className="py-1.5 pr-3">Doc Type</th>
                        <th className="py-1.5 pr-3">Change</th>
                        <th className="py-1.5 pr-3">Base Document</th>
                        <th className="py-1.5">Target Document</th>
                      </tr>
                    </thead>
                    <tbody>
                      {diff.document_changes.map((dc) => (
                        <tr key={dc.doc_type} className="border-b border-slate-100">
                          <td className="py-1.5 pr-3 font-mono font-semibold text-[#142D4F]">
                            {dc.doc_type}
                          </td>
                          <td className="py-1.5 pr-3">
                            <span
                              className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                                dc.change_type === "upgraded" || dc.change_type === "added"
                                  ? "bg-blue-100 text-[#2864A6]"
                                  : "bg-slate-100 text-[#64748B]"
                              }`}
                            >
                              {dc.change_type}
                            </span>
                          </td>
                          <td className="py-1.5 pr-3 text-[#64748B]">
                            {dc.base_doc_name ? `${dc.base_doc_name} (${dc.base_revision ?? "R0"})` : "-"}
                          </td>
                          <td className="py-1.5 font-medium text-[#172B45]">
                            {dc.target_doc_name ? `${dc.target_doc_name} (${dc.target_revision ?? "R0"})` : "-"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}
