"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { AuditTrailTable } from "@/components/AuditTrailTable";
import { CompletenessMatrix } from "@/components/CompletenessMatrix";
import { CorridorStripViewer } from "@/components/CorridorStripViewer";
import { DisambiguationQueue } from "@/components/DisambiguationQueue";
import { EvidenceInspectorPdfJs } from "@/components/EvidenceInspectorPdfJs";
import { FindingStatusPanel } from "@/components/FindingStatusPanel";
import {
  exportUrl,
  getCompleteness,
  getCorridor,
  getEvaluation,
  getExportSeal,
  getProjectDashboard,
  getStoredToken,
  listAuditLogs,
  listDisambiguation,
  listDocuments,
  listFindings,
  overrideAuthority,
  resolveDisambiguation,
  transitionFinding,
} from "@/lib/api-client";
import type {
  AuditLogItem,
  CompletenessCheckItem,
  CorridorData,
  DocumentItem,
  EvaluationResponse,
  FindingItem,
  ProjectDashboard,
  ProjectItem,
  SignoffSeal,
  UncertainMatchItem,
} from "@/lib/types";

type ConsoleTab =
  | "observations"
  | "coverage"
  | "accuracy"
  | "corridor"
  | "completeness"
  | "evidence"
  | "export";

interface UnifiedAuditConsoleProps {
  projects: ProjectItem[];
  activeProjectId: string;
  onSelectProject?: (projectId: string) => void;
}

function fmtKm(metres: number | null | undefined): string {
  if (metres === null || metres === undefined) return "N/A";
  const m = Math.round(metres);
  return `${Math.floor(m / 1000)}+${String(m % 1000).padStart(3, "0")}`;
}

function fmtInr(val: number | null | undefined): string {
  if (val === null || val === undefined) return "N/A";
  return `Rs ${val.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

export function UnifiedAuditConsole({
  projects,
  activeProjectId,
  onSelectProject,
}: UnifiedAuditConsoleProps) {
  const [tab, setTab] = useState<ConsoleTab>("observations");
  const [dash, setDash] = useState<ProjectDashboard | null>(null);
  const [findings, setFindings] = useState<FindingItem[]>([]);
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [checks, setChecks] = useState<CompletenessCheckItem[]>([]);
  const [disambig, setDisambig] = useState<UncertainMatchItem[]>([]);
  const [corridor, setCorridor] = useState<CorridorData | null>(null);
  const [seal, setSeal] = useState<SignoffSeal | null>(null);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [evalData, setEvalData] = useState<EvaluationResponse | null>(null);
  const [sevFilter, setSevFilter] = useState<string>("ALL");
  const [showAll24, setShowAll24] = useState<boolean>(false);
  const [selectedFindingId, setSelectedFindingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    if (!activeProjectId) return;
    setError(null);
    try {
      const [d, f, docList, comp, dis, cor, sl, lg] = await Promise.all([
        getProjectDashboard(activeProjectId),
        listFindings(activeProjectId),
        listDocuments(activeProjectId),
        getCompleteness(activeProjectId),
        listDisambiguation(activeProjectId),
        getCorridor(activeProjectId),
        getExportSeal(activeProjectId),
        listAuditLogs(activeProjectId),
      ]);
      setDash(d);
      setFindings(f);
      setDocs(docList);
      setChecks(comp);
      setDisambig(dis);
      setCorridor(cor);
      setSeal(sl);
      setLogs(lg);
      setSelectedFindingId((prev) => (prev && f.some((x) => x.finding_id === prev) ? prev : f[0]?.finding_id ?? null));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load console data");
    }
  }, [activeProjectId]);

  useEffect(() => {
    void loadWorkspace();
    void getEvaluation().then(setEvalData).catch(() => null);
  }, [loadWorkspace]);

  const coreOutcomes = useMemo(
    () => (dash?.rule_outcomes ?? []).filter((r) => r.legacy_rule_id !== null),
    [dash]
  );
  const corePassedCount = useMemo(
    () => coreOutcomes.filter((r) => r.passed).length,
    [coreOutcomes]
  );

  const shownFindings = useMemo(
    () => findings.filter((f) => (sevFilter === "ALL" ? true : f.severity === sevFilter)),
    [findings, sevFilter]
  );

  const activeFinding =
    findings.find((f) => f.finding_id === selectedFindingId) ?? findings[0] ?? null;

  const harness = evalData?.synthetic_harness_isolated as
    | {
        baseline?: { observations: number; rules: string[] };
        injected?: number;
        detected?: number;
        recall?: number;
        precision?: number;
        collateral_observations?: number;
        cases?: Array<{
          key: string;
          description: string;
          target_rule: string;
          detected: boolean;
          new_observations: number;
          clean: boolean;
        }>;
      }
    | null
    | undefined;

  const gt = evalData?.ground_truth as
    | {
        verified_end_to_end?: Record<string, number>;
        cases?: Array<{ case_id: string; precision: number; recall: number; f1: number; processing_time_sec: number }>;
      }
    | undefined;

  async function handleTransition(findingId: string, toStatus: string, rationale: string) {
    const updated = await transitionFinding(activeProjectId, findingId, { to_status: toStatus, rationale });
    setFindings((prev) => prev.map((f) => (f.finding_id === updated.finding_id ? updated : f)));
    void getExportSeal(activeProjectId).then(setSeal);
    void listAuditLogs(activeProjectId).then(setLogs);
  }

  async function handleResolveDisambig(
    matchId: string,
    resolution: "linked" | "split" | "ignored",
    structureId: string | null,
    note: string
  ) {
    await resolveDisambiguation(activeProjectId, matchId, {
      resolution,
      resolved_structure_id: structureId,
      officer_note: note,
    });
    const updated = await listDisambiguation(activeProjectId);
    setDisambig(updated);
  }

  async function handleOverrideDoc(docId: string) {
    await overrideAuthority(activeProjectId, docId, {
      status: "approved",
      is_authoritative: true,
      reason: "Officer console override",
    });
    const docList = await listDocuments(activeProjectId);
    setDocs(docList);
  }

  async function handleDownload(fmt: "docx" | "xlsx" | "pdf" | "json" | "md") {
    const token = getStoredToken();
    const res = await fetch(exportUrl(activeProjectId, fmt), {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${dash?.project.code ?? "DPR"}_review.${fmt}`;
    a.click();
    URL.revokeObjectURL(url);
    void listAuditLogs(activeProjectId).then(setLogs);
  }

  const cmp = dash?.compared_summary ?? {};
  const sevs = dash?.severity_counts ?? {};
  const displayedRules = showAll24 ? dash?.rule_outcomes ?? [] : coreOutcomes;

  return (
    <div className="space-y-5">
      {/* NIRIKSHAK-aligned Header */}
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-slate-200 pb-3">
        <div>
          <div className="flex flex-wrap items-baseline gap-3">
            <span className="text-2xl font-extrabold tracking-tight text-[#1F3864]">DPR-AuditAI</span>
            <span className="text-sm italic text-slate-600">Every observation, with its evidence.</span>
          </div>
          <p className="mt-0.5 text-xs text-slate-500">
            Automated DPR review console · deterministic rule engine · officer-in-the-loop · Zero external AI egress
          </p>
        </div>
        {projects.length > 0 && onSelectProject && (
          <div className="flex items-center gap-2 text-xs">
            <label className="font-semibold text-slate-600">Active Bundle:</label>
            <select
              aria-label="Active DPR Project"
              value={activeProjectId}
              onChange={(e) => onSelectProject(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2.5 py-1.5 font-semibold text-[#1F3864]"
            >
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>
                  {p.code} — {p.name}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {error && (
        <div className="rounded border border-red-200 bg-red-50 p-3 text-xs text-red-700">{error}</div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left Sidebar mirroring NIRIKSHAK metadata rail */}
        <aside className="space-y-4 lg:col-span-3">
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg border border-slate-200 bg-white p-3">
              <div className="text-[11px] font-semibold uppercase text-slate-500">Documents</div>
              <div className="mt-1 text-2xl font-bold text-[#1F3864]">{dash?.documents_count ?? 0}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-3">
              <div className="text-[11px] font-semibold uppercase text-slate-500">Pages indexed</div>
              <div className="mt-1 text-2xl font-bold text-[#1F3864]">{dash?.pages_indexed ?? 0}</div>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-4 text-xs">
            <div className="font-bold text-[#1F3864]">Project</div>
            <div className="mt-2 space-y-1 text-slate-700">
              <div>
                <span className="font-semibold">Code:</span> {dash?.project.code ?? "-"} ({dash?.project.project_type ?? "HAM"})
              </div>
              <div>
                <span className="font-semibold">Design:</span> {fmtKm(dash?.project.design_start_m)} -&gt;{" "}
                {fmtKm(dash?.project.design_end_m)}
              </div>
              {cmp.design_length_km !== null && cmp.design_length_km !== undefined && (
                <div>
                  <span className="font-semibold">Length:</span> {cmp.design_length_km.toFixed(3)} km
                </div>
              )}
              {cmp.stated_length_km !== null && cmp.stated_length_km !== undefined && (
                <div>
                  <span className="font-semibold">Stated:</span> {cmp.stated_length_km.toFixed(3)} km
                </div>
              )}
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-4 text-xs">
            <div className="font-bold text-[#1F3864]">Review</div>
            <div className="mt-2 space-y-1 text-slate-700">
              <div>{dash?.observations_count ?? 0} observations</div>
              <div>
                {corePassedCount} checks passed of {coreOutcomes.length || 19} core
              </div>
              <div className="text-[11px] text-slate-500">
                ({dash?.checks_passed ?? 0} of {dash?.checks_run ?? 24} incl. X-Doc/BOQ)
              </div>
            </div>
            <p className="mt-3 border-t border-slate-100 pt-2 text-[11px] leading-relaxed text-slate-500">
              Findings are machine-generated and require confirmation by the reviewing officer.
            </p>
          </div>
        </aside>

        {/* Main Right Console */}
        <section className="space-y-5 lg:col-span-9">
          {/* 5 KPI Bar */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            <div className="rounded-lg border border-slate-200 bg-white p-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Checks run</div>
              <div className="mt-1 text-2xl font-bold text-[#1F3864]">{coreOutcomes.length || 19}</div>
              <div className="text-[11px] text-slate-400">+{Math.max(0, (dash?.checks_run ?? 24) - (coreOutcomes.length || 19))} X-Doc/BOQ</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Checks passed</div>
              <div className="mt-1 text-2xl font-bold text-[#1E7B34]">{corePassedCount}</div>
              <div className="text-[11px] text-slate-400">{dash?.checks_passed ?? 0} of {dash?.checks_run ?? 24} total</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Critical</div>
              <div className="mt-1 text-2xl font-bold text-[#C00000]">{sevs.Critical ?? 0}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Major</div>
              <div className="mt-1 text-2xl font-bold text-[#C55A11]">{sevs.Major ?? 0}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Minor / Advisory</div>
              <div className="mt-1 text-2xl font-bold text-[#806000]">
                {sevs.Minor ?? 0} / {sevs.Advisory ?? 0}
              </div>
            </div>
          </div>

          {/* Unified NIRIKSHAK + DPR-AuditAI Tabs */}
          <div className="flex flex-wrap gap-1 border-b border-slate-200">
            {(
              [
                { id: "observations", label: "Observations" },
                { id: "coverage", label: "Check coverage" },
                { id: "accuracy", label: "Accuracy" },
                { id: "corridor", label: "Corridor & KMZ" },
                { id: "completeness", label: "Completeness & Linking" },
                { id: "evidence", label: "Evidence Inspector" },
                { id: "export", label: "Export & Seal" },
              ] as const
            ).map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setTab(t.id)}
                className={`border-b-2 px-3.5 py-2 text-xs font-semibold transition ${
                  tab === t.id
                    ? "border-[#1F3864] text-[#1F3864]"
                    : "border-transparent text-slate-600 hover:text-slate-900"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          {tab === "observations" && (
            <div className="space-y-3">
              <div className="flex flex-wrap gap-2 text-xs">
                {["ALL", "Critical", "Major", "Minor", "Advisory"].map((sv) => (
                  <button
                    key={sv}
                    type="button"
                    onClick={() => setSevFilter(sv)}
                    className={`rounded-full px-3 py-1 font-semibold ${
                      sevFilter === sv
                        ? "bg-[#1F3864] text-white"
                        : "border border-slate-300 bg-white text-slate-700"
                    }`}
                  >
                    {sv === "ALL" ? `All (${findings.length})` : sv}
                  </button>
                ))}
              </div>

              {shownFindings.length === 0 ? (
                <div className="rounded-lg border border-slate-200 bg-white p-5 text-xs text-slate-500">
                  No observations match the selected filter.
                </div>
              ) : (
                shownFindings.map((f) => (
                  <div key={f.finding_id} className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2 text-xs">
                        <span className="rounded border border-slate-300 bg-slate-50 px-2 py-0.5 font-bold uppercase text-[#1F3864]">
                          {f.severity}
                        </span>
                        <span className="text-sm font-bold text-slate-900">{f.title}</span>
                      </div>
                      <div className="flex items-center gap-2 text-[11px] text-slate-500">
                        <span className="font-mono font-semibold text-[#1F3864]">{f.rule_id}</span>
                        <span className="rounded bg-blue-50 px-2 py-0.5 font-semibold text-[#1F3864]">
                          {f.status}
                        </span>
                      </div>
                    </div>
                    <p className="mt-2 text-xs leading-relaxed text-slate-700">{f.finding_text}</p>
                    {f.code_ref && (
                      <p className="mt-1.5 text-xs text-slate-600">
                        <span className="font-semibold">Requirement:</span> {f.code_ref}
                      </p>
                    )}
                    {f.suggested_action && (
                      <p className="mt-1 rounded bg-blue-50/70 p-2 text-xs text-[#1F3864]">
                        <span className="font-semibold">Suggested action:</span> {f.suggested_action}
                      </p>
                    )}
                    <div className="mt-2.5 flex items-center justify-between text-xs">
                      <span className="text-slate-500">
                        Evidence refs: {(f.evidence_json || []).length}
                      </span>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedFindingId(f.finding_id);
                          setTab("evidence");
                        }}
                        className="rounded bg-[#1F3864] px-3 py-1 font-semibold text-white hover:bg-[#162848]"
                      >
                        Open PDF.js Proof -&gt;
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {tab === "coverage" && (
            <div className="space-y-5">
              <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="text-xs text-slate-600">
                    Showing{" "}
                    <span className="font-bold text-[#1F3864]">
                      {showAll24 ? `${dash?.checks_run ?? 24} Full Rules` : `${coreOutcomes.length || 19} Core Checks (R001–R019)`}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setShowAll24((v) => !v)}
                    className="rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    {showAll24 ? "Show 19 Core Rules Only" : `Include +${Math.max(0, (dash?.checks_run ?? 24) - (coreOutcomes.length || 19))} X-Doc / BOQ Rules`}
                  </button>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 uppercase text-slate-500">
                        <th className="py-2 pr-3">Rule</th>
                        <th className="py-2 pr-3">Canonical ID</th>
                        <th className="py-2 pr-3">Engine</th>
                        <th className="py-2 pr-3">Check</th>
                        <th className="py-2">Result</th>
                      </tr>
                    </thead>
                    <tbody>
                      {displayedRules.map((r) => (
                        <tr key={r.rule_id} className="border-b border-slate-100">
                          <td className="py-2 pr-3 font-mono font-bold text-[#1F3864]">
                            {r.legacy_rule_id ?? "-"}
                          </td>
                          <td className="py-2 pr-3 font-mono text-slate-500">{r.rule_id}</td>
                          <td className="py-2 pr-3 font-semibold">{r.engine}</td>
                          <td className="py-2 pr-3 text-slate-900">{r.title}</td>
                          <td className="py-2">
                            {r.passed ? (
                              <span className="rounded bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-800">
                                pass
                              </span>
                            ) : (
                              <span className="rounded bg-orange-100 px-2 py-0.5 font-semibold text-orange-800">
                                {r.observations_count} finding(s)
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
                <h3 className="text-sm font-bold text-[#1F3864]">What was actually compared</h3>
                <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
                  <div className="rounded border border-slate-200 bg-slate-50 p-3">
                    <div className="text-slate-500">Structures extracted</div>
                    <div className="mt-1 text-lg font-bold text-[#1F3864]">
                      {(cmp.structures_design_count ?? 0) + (cmp.structures_existing_count ?? 0)}
                    </div>
                  </div>
                  <div className="rounded border border-slate-200 bg-slate-50 p-3">
                    <div className="text-slate-500">Horizontal curves</div>
                    <div className="mt-1 text-lg font-bold text-[#1F3864]">{cmp.hcurves_count ?? 0}</div>
                  </div>
                  <div className="rounded border border-slate-200 bg-slate-50 p-3">
                    <div className="text-slate-500">Vertical curves</div>
                    <div className="mt-1 text-lg font-bold text-[#1F3864]">{cmp.vcurves_count ?? 0}</div>
                  </div>
                  <div className="rounded border border-slate-200 bg-slate-50 p-3">
                    <div className="text-slate-500">Civil Cost Verified</div>
                    <div className="mt-1 text-sm font-bold text-slate-900">{fmtInr(cmp.civil_cost_inr)}</div>
                  </div>
                  <div className="rounded border border-slate-200 bg-slate-50 p-3">
                    <div className="text-slate-500">Labour Cess (1.00%)</div>
                    <div className="mt-1 text-sm font-bold text-slate-900">{fmtInr(cmp.labour_cess_inr)}</div>
                  </div>
                  <div className="rounded border border-slate-200 bg-slate-50 p-3">
                    <div className="text-slate-500">GST (18.00%)</div>
                    <div className="mt-1 text-sm font-bold text-slate-900">{fmtInr(cmp.gst_inr)}</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {tab === "accuracy" && (
            <div className="space-y-4">
              {harness && (
                <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-bold text-[#1F3864]">
                      Injected-Defect Benchmark ({harness.detected ?? 0}/{harness.injected ?? 0} Detected)
                    </h3>
                    <div className="flex gap-2 text-xs font-semibold">
                      <span className="rounded bg-emerald-100 px-2.5 py-0.5 text-emerald-800">
                        Recall: {((harness.recall ?? 0) * 100).toFixed(0)}%
                      </span>
                      <span className="rounded bg-emerald-100 px-2.5 py-0.5 text-emerald-800">
                        Precision: {((harness.precision ?? 0) * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                  {harness.cases && (
                    <table className="mt-3 w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 uppercase text-slate-500">
                          <th className="py-2">Injected Defect</th>
                          <th className="py-2">Target</th>
                          <th className="py-2">Verdict</th>
                        </tr>
                      </thead>
                      <tbody>
                        {harness.cases.map((c) => (
                          <tr key={c.key} className="border-b border-slate-100">
                            <td className="py-1.5 text-slate-800">{c.description}</td>
                            <td className="py-1.5 font-mono font-semibold text-[#1F3864]">{c.target_rule}</td>
                            <td className="py-1.5 font-semibold text-emerald-700">
                              {c.clean ? "PASS (0 collateral)" : "FAIL"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              )}

              {gt?.verified_end_to_end && (
                <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs text-xs">
                  <h3 className="text-sm font-bold text-[#1F3864]">Isolated Ground-Truth Suite (TEST-001..TEST-005)</h3>
                  <div className="mt-2 flex flex-wrap gap-4 font-semibold">
                    <span>Precision: {((gt.verified_end_to_end.precision ?? 0) * 100).toFixed(1)}%</span>
                    <span>Recall: {((gt.verified_end_to_end.recall ?? 0) * 100).toFixed(1)}%</span>
                    <span>F1: {((gt.verified_end_to_end.f1 ?? 0) * 100).toFixed(1)}%</span>
                    <span>Evidence Rate: {((gt.verified_end_to_end.evidence_verification_rate ?? 0) * 100).toFixed(1)}%</span>
                  </div>
                </div>
              )}
            </div>
          )}

          {tab === "corridor" && corridor && (
            <CorridorStripViewer projectId={activeProjectId} corridor={corridor} />
          )}

          {tab === "completeness" && (
            <div className="space-y-5">
              <CompletenessMatrix
                checks={checks}
                documents={docs}
                userRole={dash?.effective_role ?? "auditor"}
                onOverrideAuthority={(did) => void handleOverrideDoc(did)}
              />
              <DisambiguationQueue
                items={disambig}
                userRole={dash?.effective_role ?? "auditor"}
                onResolve={handleResolveDisambig}
              />
            </div>
          )}

          {tab === "evidence" && (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
              <div className="space-y-2 lg:col-span-4">
                {findings.map((f) => (
                  <button
                    key={f.finding_id}
                    type="button"
                    onClick={() => setSelectedFindingId(f.finding_id)}
                    className={`w-full rounded-lg border p-2.5 text-left text-xs ${
                      f.finding_id === activeFinding?.finding_id
                        ? "border-[#1F3864] bg-blue-50/50"
                        : "border-slate-200 bg-white"
                    }`}
                  >
                    <div className="font-mono font-bold text-[#1F3864]">{f.rule_id} · {f.severity}</div>
                    <div className="mt-0.5 font-semibold text-slate-900">{f.title}</div>
                  </button>
                ))}
              </div>
              <div className="space-y-4 lg:col-span-8">
                {activeFinding && (
                  <>
                    <FindingStatusPanel
                      finding={activeFinding}
                      userRole={dash?.effective_role ?? "auditor"}
                      onTransition={handleTransition}
                    />
                    <EvidenceInspectorPdfJs
                      projectId={activeProjectId}
                      finding={activeFinding}
                      documents={docs}
                    />
                  </>
                )}
              </div>
            </div>
          )}

          {tab === "export" && (
            <div className="space-y-4">
              <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-bold text-[#1F3864]">Review Memorandum & SHA-256 Seal</h3>
                    <p className="text-xs text-slate-600">
                      DOCX & PDF embed cropped PDF proof images + officer sign-off hash.
                    </p>
                  </div>
                  {seal && (
                    <span
                      className={`rounded-full px-3 py-0.5 text-xs font-bold ${
                        seal.seal_state === "SEAL_VERIFIED"
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-amber-100 text-amber-800"
                      }`}
                    >
                      {seal.seal_state}
                    </span>
                  )}
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {(["docx", "xlsx", "pdf", "json", "md"] as const).map((fmt) => (
                    <button
                      key={fmt}
                      type="button"
                      onClick={() => void handleDownload(fmt)}
                      className="rounded bg-[#1F3864] px-3 py-1.5 text-xs font-semibold uppercase text-white hover:bg-[#162848]"
                    >
                      Download .{fmt}
                    </button>
                  ))}
                </div>
                {seal && (
                  <p className="mt-3 break-all font-mono text-[11px] text-slate-500">
                    SHA-256: {seal.seal_sha256}
                  </p>
                )}
              </section>
              <AuditTrailTable logs={logs} />
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
