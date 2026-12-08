"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { AuditTrailTable } from "@/components/AuditTrailTable";
import { CompletenessMatrix } from "@/components/CompletenessMatrix";
import { OverviewCorridorRibbon } from "@/components/corridor/OverviewCorridorRibbon";
import { CorridorStripViewer } from "@/components/CorridorStripViewer";
import { DisambiguationQueue } from "@/components/DisambiguationQueue";
import { EvidenceInspectorPdfJs } from "@/components/EvidenceInspectorPdfJs";
import { FindingStatusPanel } from "@/components/FindingStatusPanel";
import { RevisionsDiffPanel } from "@/components/RevisionsDiffPanel";
import {
  IconAlertTriangle,
  IconCheckCircle,
  IconChevronRight,
  IconDownload,
  IconFileCheck,
  IconFolder,
  IconSearchDoc,
  IconShieldCheck,
  IconSliders,
} from "@/components/ui/Icons";
import { AnimatedNumber, SeverityBadge, StatusBadge } from "@/components/ui/MotionPrimitives";
import { DprEmptyState, DprErrorBanner, DprLoadingState } from "@/components/ui/StateViews";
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
  updateFindingObservation,
} from "@/lib/api-client";
import type {
  AuditLogItem,
  CompletenessCheckItem,
  CorridorData,
  DocumentItem,
  EvaluationResponse,
  FindingItem,
  ProjectDashboard,
  SignoffSeal,
  UncertainMatchItem,
} from "@/lib/types";

type ConsoleTab =
  | "observations"
  | "coverage"
  | "accuracy"
  | "corridor"
  | "completeness"
  | "revisions"
  | "evidence"
  | "export";

interface UnifiedAuditConsoleProps {
  activeProjectId: string;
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

const SEV_ORDER: Record<string, number> = { Critical: 0, Major: 1, Minor: 2, Advisory: 3 };

export function UnifiedAuditConsole({ activeProjectId }: UnifiedAuditConsoleProps) {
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
  const [searchTerm, setSearchTerm] = useState<string>("");
  const [sortBy, setSortBy] = useState<"severity" | "chainage" | "rule">("severity");
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({});
  const [showAll24, setShowAll24] = useState<boolean>(false);
  const [selectedFindingId, setSelectedFindingId] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    if (!activeProjectId) return;
    setLoading(true);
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
      setError(err instanceof Error ? err.message : "Failed to load DPR console telemetry");
    } finally {
      setLoading(false);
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
  const coreExecutedCount = useMemo(
    () => coreOutcomes.filter((r) => r.status === "PASS" || r.status === "FAIL").length,
    [coreOutcomes]
  );
  const corePassedCount = useMemo(
    () => coreOutcomes.filter((r) => r.status === "PASS").length,
    [coreOutcomes]
  );

  const shownFindings = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    return findings
      .filter((f) => (sevFilter === "ALL" ? true : f.severity === sevFilter))
      .filter(
        (f) =>
          !q ||
          f.title.toLowerCase().includes(q) ||
          f.finding_text.toLowerCase().includes(q) ||
          f.rule_id.toLowerCase().includes(q)
      )
      .slice()
      .sort((a, b) => {
        if (sortBy === "chainage") {
          return (a.chainage_m ?? 9e9) - (b.chainage_m ?? 9e9);
        }
        if (sortBy === "rule") {
          return a.rule_id.localeCompare(b.rule_id);
        }
        return (SEV_ORDER[a.severity] ?? 9) - (SEV_ORDER[b.severity] ?? 9);
      });
  }, [findings, sevFilter, searchTerm, sortBy]);

  const activeFinding =
    findings.find((f) => f.finding_id === selectedFindingId) ?? findings[0] ?? null;

  const manualPendingCount = useMemo(
    () =>
      findings.filter((f) =>
        ["Needs manual verification", "Potential discrepancy", "Not verifiable"].includes(f.status)
      ).length,
    [findings]
  );
  const officerFinalizedCount = useMemo(
    () => findings.filter((f) => f.status === "Accepted" || f.status === "Rejected").length,
    [findings]
  );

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

  async function handleEditObservation(
    findingId: string,
    payload: {
      title?: string;
      finding_text?: string;
      severity?: string;
      suggested_action?: string;
      rationale: string;
    }
  ) {
    const updated = await updateFindingObservation(activeProjectId, findingId, payload);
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
  const minorAdvisoryTotal = (sevs.Minor ?? 0) + (sevs.Advisory ?? 0);
  const totalFindingsCount = Math.max(1, findings.length);

  if (loading && !dash && !error) {
    return (
      <DprLoadingState
        label="Loading NHAI verification workspace..."
        detail="Synchronizing DPR telemetry, deterministic rule outcomes, and evidence references"
      />
    );
  }

  return (
    <div className="dpr-enter space-y-6">
      {error && (
        <DprErrorBanner
          title="Verification Telemetry Unavailable"
          message={error}
          onRetry={() => void loadWorkspace()}
        />
      )}

      {/* 7-Metric Engineering KPI Strip (explicit denominators + click navigation) */}
      <section aria-label="Verification KPIs" className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-7">
        <button
          type="button"
          onClick={() => setTab("completeness")}
          className="dpr-kpi-card group p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
            <span>Documents</span>
            <IconFolder className="h-3.5 w-3.5 text-[#2864A6] transition-transform duration-150 group-hover:scale-110" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#142D4F]">
            <AnimatedNumber value={dash?.documents_count ?? 0} />
          </div>
          <div className="text-[11px] text-[#64748B]">Uploaded &amp; vaulted</div>
        </button>

        <button
          type="button"
          onClick={() => setTab("completeness")}
          className="dpr-kpi-card group p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
            <span>Pages Indexed</span>
            <IconFileCheck className="h-3.5 w-3.5 text-[#2864A6] transition-transform duration-150 group-hover:scale-110" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#142D4F]">
            <AnimatedNumber value={dash?.pages_indexed ?? 0} />
          </div>
          <div className="text-[11px] text-[#64748B]">OCR / Native parsed</div>
        </button>

        <button
          type="button"
          onClick={() => setTab("coverage")}
          className="dpr-kpi-card group p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
            <span>Checks Executed</span>
            <IconSliders className="h-3.5 w-3.5 text-[#142D4F] transition-transform duration-150 group-hover:scale-110" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#142D4F]">
            <AnimatedNumber value={dash?.checks_executed ?? coreExecutedCount} />
          </div>
          <div className="text-[11px] text-[#64748B]">
            of {dash?.checks_run ?? 25} ({dash?.checks_not_verifiable ?? 0} N/V)
          </div>
        </button>

        <button
          type="button"
          data-severity="success"
          onClick={() => setTab("coverage")}
          className="dpr-kpi-card group p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
            <span>Checks Passed</span>
            <IconCheckCircle className="h-3.5 w-3.5 text-[#16835D] transition-transform duration-150 group-hover:scale-110" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#16835D]">
            <AnimatedNumber value={dash?.checks_passed ?? corePassedCount} />
          </div>
          <div className="text-[11px] text-[#64748B]">
            {dash?.checks_failed ?? 0} failed · {corePassedCount}/{coreExecutedCount || 0} core exec
          </div>
        </button>

        <button
          type="button"
          data-severity="critical"
          onClick={() => {
            setSevFilter("Critical");
            setTab("observations");
          }}
          className="dpr-kpi-card group p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
            <span>Critical</span>
            <IconAlertTriangle className="h-3.5 w-3.5 text-[#DC3545] transition-transform duration-150 group-hover:scale-110" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#DC3545]">
            <AnimatedNumber value={sevs.Critical ?? 0} />
          </div>
          <div className="text-[11px] text-[#64748B]">Immediate compliance</div>
        </button>

        <button
          type="button"
          data-severity="major"
          onClick={() => {
            setSevFilter("Major");
            setTab("observations");
          }}
          className="dpr-kpi-card group p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
            <span>Major</span>
            <IconAlertTriangle className="h-3.5 w-3.5 text-[#D97706] transition-transform duration-150 group-hover:scale-110" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#D97706]">
            <AnimatedNumber value={sevs.Major ?? 0} />
          </div>
          <div className="text-[11px] text-[#64748B]">Engineering discrepancy</div>
        </button>

        <button
          type="button"
          data-severity="minor"
          onClick={() => {
            setSevFilter("ALL");
            setTab("observations");
          }}
          className="dpr-kpi-card group p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
            <span>Minor / Advisory</span>
            <IconShieldCheck className="h-3.5 w-3.5 text-[#2563EB] transition-transform duration-150 group-hover:scale-110" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#2563EB]">
            <AnimatedNumber value={minorAdvisoryTotal} />
          </div>
          <div className="text-[11px] text-[#64748B]">
            {sevs.Minor ?? 0} Minor · {sevs.Advisory ?? 0} Advisory
          </div>
        </button>
      </section>

      {/* Project Summary + Review Progress Split Row */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="dpr-surface p-4 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-[#142D4F]">
                Project Engineering Summary — {dash?.project.code ?? "-"}
              </h2>
              <p className="text-xs text-[#64748B]">{dash?.project.name ?? ""}</p>
            </div>
            <span className="rounded-md border border-[#142D4F]/15 bg-[#142D4F]/8 px-2.5 py-0.5 text-xs font-bold text-[#142D4F]">
              {dash?.project.project_type ?? "HAM"} · {(dash?.project.lane_upgrade ?? "").replace(/_/g, " ")}
            </span>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
            <div className="rounded-md border border-slate-200/80 bg-[#F4F7FB] p-2.5">
              <div className="text-[10px] font-semibold uppercase text-[#64748B]">Design Chainage</div>
              <div className="mt-0.5 font-mono font-bold text-[#172B45]">
                {fmtKm(dash?.project.design_start_m)} -&gt; {fmtKm(dash?.project.design_end_m)}
              </div>
            </div>
            <div className="rounded-md border border-slate-200/80 bg-[#F4F7FB] p-2.5">
              <div className="text-[10px] font-semibold uppercase text-[#64748B]">Design Length</div>
              <div className="mt-0.5 font-mono font-bold text-[#172B45]">
                {cmp.design_length_km !== null && cmp.design_length_km !== undefined
                  ? `${cmp.design_length_km.toFixed(3)} km`
                  : "N/A"}
              </div>
            </div>
            <div className="rounded-md border border-slate-200/80 bg-[#F4F7FB] p-2.5">
              <div className="text-[10px] font-semibold uppercase text-[#64748B]">Stated Length</div>
              <div className="mt-0.5 font-mono font-bold text-[#172B45]">
                {cmp.stated_length_km !== null && cmp.stated_length_km !== undefined
                  ? `${cmp.stated_length_km.toFixed(3)} km`
                  : "N/A"}
              </div>
            </div>
            <div className="rounded-md border border-slate-200/80 bg-[#F4F7FB] p-2.5">
              <div className="text-[10px] font-semibold uppercase text-[#64748B]">Pipeline Status</div>
              <div className="mt-0.5 font-semibold capitalize text-[#16835D]">
                {dash?.latest_run?.status ?? "Ready"} ({dash?.latest_run?.progress_pct ?? 0}%)
              </div>
            </div>
          </div>

          {/* Horizontal Engineering Alignment Datum / Live Corridor Ribbon */}
          {corridor ? (
            <OverviewCorridorRibbon corridor={corridor} onOpenCorridor={() => setTab("corridor")} />
          ) : (
            <div className="mt-3 flex items-center gap-2.5 rounded-md border border-slate-200/70 bg-[#F8FAFC] px-3 py-2 text-[11px]">
              <span className="shrink-0 font-mono font-bold text-[#142D4F]">
                Km {fmtKm(dash?.project.design_start_m)}
              </span>
              <div className="relative flex flex-1 items-center">
                <div className="h-[3px] w-full rounded-full bg-[#142D4F]/18" />
                <div
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-x-1 h-[1.5px] border-t border-dashed border-[#E6A23C]"
                />
                <span className="absolute left-0 h-2 w-2 rounded-full border border-white bg-[#2864A6]" />
                <span className="absolute right-0 h-2 w-2 rounded-full border border-white bg-[#16835D]" />
              </div>
              <span className="shrink-0 font-mono font-bold text-[#142D4F]">
                Km {fmtKm(dash?.project.design_end_m)}
              </span>
            </div>
          )}
        </div>

        <div className="dpr-surface p-4 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-[#142D4F]">Officer Review Progress</h2>
            <span className="text-[11px] font-semibold text-[#64748B]">
              {officerFinalizedCount}/{findings.length} finalized
            </span>
          </div>
          <div className="mt-3 space-y-3 text-xs">
            <div>
              <div className="flex justify-between text-[#64748B]">
                <span>Rule Checks Passed (Executed)</span>
                <span className="font-semibold text-[#172B45]">
                  {dash?.checks_passed ?? corePassedCount} / {dash?.checks_executed ?? coreExecutedCount}
                </span>
              </div>
              <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full bg-[#16835D] transition-[width] duration-300"
                  style={{
                    width: `${
                      (dash?.checks_executed ?? coreExecutedCount) > 0
                        ? ((dash?.checks_passed ?? corePassedCount) /
                            Math.max(1, dash?.checks_executed ?? coreExecutedCount)) *
                          100
                        : 0
                    }%`,
                  }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-[#64748B]">
                <span>Findings Triage Completed</span>
                <span className="font-semibold text-[#172B45]">
                  {officerFinalizedCount} accepted/rejected · {manualPendingCount} pending
                </span>
              </div>
              <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full bg-[#2864A6] transition-[width] duration-300"
                  style={{
                    width: `${findings.length ? (officerFinalizedCount / findings.length) * 100 : 100}%`,
                  }}
                />
              </div>
            </div>

            {findings.length > 0 && (
              <div className="border-t border-slate-100 pt-2">
                <div className="mb-1 flex items-center justify-between text-[11px] text-[#64748B]">
                  <span>Severity Composition</span>
                  <span className="font-mono text-[10px]">
                    C:{sevs.Critical ?? 0} · M:{sevs.Major ?? 0} · m:{sevs.Minor ?? 0} · A:{sevs.Advisory ?? 0}
                  </span>
                </div>
                <div className="flex h-1.5 overflow-hidden rounded-full bg-slate-100">
                  {(sevs.Critical ?? 0) > 0 && (
                    <div
                      className="bg-[#DC3545]"
                      style={{ width: `${((sevs.Critical ?? 0) / totalFindingsCount) * 100}%` }}
                    />
                  )}
                  {(sevs.Major ?? 0) > 0 && (
                    <div
                      className="bg-[#D97706]"
                      style={{ width: `${((sevs.Major ?? 0) / totalFindingsCount) * 100}%` }}
                    />
                  )}
                  {(sevs.Minor ?? 0) > 0 && (
                    <div
                      className="bg-[#2563EB]"
                      style={{ width: `${((sevs.Minor ?? 0) / totalFindingsCount) * 100}%` }}
                    />
                  )}
                  {(sevs.Advisory ?? 0) > 0 && (
                    <div
                      className="bg-[#64748B]"
                      style={{ width: `${((sevs.Advisory ?? 0) / totalFindingsCount) * 100}%` }}
                    />
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      <div className="dpr-section-divider" />

      {/* Unified Workbench Tabs */}
      <div role="tablist" aria-label="Audit Console Views" className="flex flex-wrap gap-1 border-b border-slate-200">
        {(
          [
            { id: "observations", label: `Observations (${findings.length})` },
            { id: "coverage", label: `Check Coverage (${coreOutcomes.length || 19} Core / ${dash?.checks_run ?? 24} Total)` },
            { id: "accuracy", label: "Accuracy Benchmark" },
            { id: "corridor", label: "Corridor SLD & KMZ" },
            { id: "completeness", label: "Completeness & Disambiguation" },
            { id: "revisions", label: "Revisions & Diff" },
            { id: "evidence", label: "Evidence Inspector" },
            { id: "export", label: "Export & Audit Trail" },
          ] as const
        ).map((t) => (
          <button
            key={t.id}
            role="tab"
            aria-selected={tab === t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`border-b-2 px-3.5 py-2.5 text-xs font-semibold transition duration-150 ${
              tab === t.id
                ? "border-[#2864A6] bg-white text-[#142D4F]"
                : "border-transparent text-[#64748B] hover:text-[#172B45]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "observations" && (
        <div className="dpr-enter space-y-4">
          <div className="dpr-surface flex flex-wrap items-center justify-between gap-3 p-3">
            <div className="flex flex-wrap gap-1.5 text-xs">
              {["ALL", "Critical", "Major", "Minor", "Advisory"].map((sv) => (
                <button
                  key={sv}
                  type="button"
                  onClick={() => setSevFilter(sv)}
                  className={`rounded-md px-3 py-1 font-semibold transition ${
                    sevFilter === sv
                      ? "bg-[#142D4F] text-white"
                      : "border border-slate-200 bg-[#F4F7FB] text-[#64748B] hover:text-[#172B45]"
                  }`}
                >
                  {sv === "ALL" ? `All (${findings.length})` : `${sv} (${sevs[sv] ?? 0})`}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <div className="relative">
                <IconSearchDoc className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
                <input
                  aria-label="Search observations"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  placeholder="Search rule, title, text..."
                  className="rounded-md border border-slate-200 pl-8 pr-3 py-1 text-xs focus:border-[#2864A6] focus:outline-none"
                />
              </div>
              <select
                aria-label="Sort observations"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as "severity" | "chainage" | "rule")}
                className="rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium"
              >
                <option value="severity">Sort: Severity</option>
                <option value="chainage">Sort: Chainage</option>
                <option value="rule">Sort: Rule ID</option>
              </select>
            </div>
          </div>

          {shownFindings.length === 0 ? (
            <DprEmptyState
              title="No matching observations"
              description="Adjust your severity filter or clear the search query to inspect all extracted verification observations."
              actionLabel={sevFilter !== "ALL" || searchTerm ? "Reset Filters" : undefined}
              onAction={
                sevFilter !== "ALL" || searchTerm
                  ? () => {
                      setSevFilter("ALL");
                      setSearchTerm("");
                    }
                  : undefined
              }
            />
          ) : (
            <div className="space-y-3">
              {shownFindings.map((f) => {
                const isExpanded = !!expandedIds[f.finding_id];
                const sourceDocs = Array.from(
                  new Set((f.evidence_json || []).map((e) => e.document_name).filter(Boolean))
                );
                return (
                  <article
                    key={f.finding_id}
                    className="dpr-surface p-4 hover:border-[#2864A6]/35"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <SeverityBadge severity={f.severity} />
                          <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-bold text-[#142D4F]">
                            {f.rule_id}
                          </span>
                          <StatusBadge status={f.status} />
                          {f.chainage_m !== null && (
                            <span className="rounded bg-blue-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-[#2864A6]">
                              Km {fmtKm(f.chainage_m)}
                            </span>
                          )}
                        </div>
                        <h3 className="text-sm font-bold text-[#172B45]">{f.title}</h3>
                      </div>

                      <div className="flex shrink-0 items-center gap-2">
                        <button
                          type="button"
                          aria-expanded={isExpanded}
                          onClick={() =>
                            setExpandedIds((prev) => ({ ...prev, [f.finding_id]: !prev[f.finding_id] }))
                          }
                          className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-semibold text-[#64748B] transition hover:bg-slate-50 hover:text-[#142D4F]"
                        >
                          <IconChevronRight
                            className={`h-3.5 w-3.5 transition-transform duration-200 ${
                              isExpanded ? "rotate-90" : ""
                            }`}
                          />
                          {isExpanded ? "Hide Details" : "Details"}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedFindingId(f.finding_id);
                            setTab("evidence");
                          }}
                          className="rounded bg-[#142D4F] px-3 py-1 text-xs font-bold text-white transition hover:bg-[#2864A6]"
                        >
                          Open Evidence -&gt;
                        </button>
                      </div>
                    </div>

                    <p className="mt-2 text-xs leading-relaxed text-[#172B45]/90">{f.finding_text}</p>

                    <div className="mt-2.5 flex flex-wrap items-center gap-4 text-[11px] text-[#64748B]">
                      <span>Source(s): {sourceDocs.join(", ") || "Summary record"}</span>
                      <span>Evidence refs: {(f.evidence_json || []).length}</span>
                    </div>

                    {isExpanded && (
                      <div className="dpr-enter mt-3 space-y-2 border-t border-slate-100 pt-3 text-xs">
                        {f.code_ref && (
                          <div>
                            <span className="font-semibold text-[#142D4F]">Code / Requirement:</span>{" "}
                            <span className="text-[#172B45]">{f.code_ref}</span>
                          </div>
                        )}
                        {f.suggested_action && (
                          <div className="rounded-md bg-[#F4F7FB] p-2.5 text-[#142D4F]">
                            <span className="font-semibold">Suggested Action:</span> {f.suggested_action}
                          </div>
                        )}
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          )}
        </div>
      )}

      {tab === "coverage" && (
        <div className="dpr-enter space-y-5">
          <div className="dpr-surface p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs text-[#64748B]">
                Displaying{" "}
                <span className="font-bold text-[#142D4F]">
                  {showAll24 ? `${dash?.checks_run ?? 24} Full Rules` : `${coreOutcomes.length || 19} Core Engineering Checks (R001–R019)`}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setShowAll24((v) => !v)}
                className="rounded border border-slate-300 px-3 py-1 text-xs font-semibold text-[#142D4F] hover:bg-slate-50"
              >
                {showAll24
                  ? "Show 19 Core Checks Only"
                  : `Show All ${dash?.checks_run ?? 24} Rules (incl. X-Doc & BOQ)`}
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 uppercase text-[#64748B]">
                    <th className="py-2 pr-3">Rule</th>
                    <th className="py-2 pr-3">Canonical ID</th>
                    <th className="py-2 pr-3">Engine</th>
                    <th className="py-2 pr-3">Verification Check</th>
                    <th className="py-2 pr-3">Standard / Clause</th>
                    <th className="py-2">Result</th>
                  </tr>
                </thead>
                <tbody>
                  {displayedRules.map((r) => (
                    <tr key={r.rule_id} className="border-b border-slate-100">
                      <td className="py-2 pr-3 font-mono font-bold text-[#142D4F]">
                        {r.legacy_rule_id ?? "-"}
                      </td>
                      <td className="py-2 pr-3 font-mono text-[#64748B]">{r.rule_id}</td>
                      <td className="py-2 pr-3 font-semibold">{r.engine}</td>
                      <td className="py-2 pr-3 text-[#172B45]">{r.title}</td>
                      <td className="py-2 pr-3 text-[#64748B]">
                        {r.standard} ({r.clause})
                      </td>
                      <td className="py-2">
                        {r.status === "PASS" ? (
                          <span className="rounded bg-emerald-100 px-2 py-0.5 font-semibold text-[#16835D]">
                            PASS
                          </span>
                        ) : r.status === "FAIL" ? (
                          <span className="rounded bg-rose-100 px-2 py-0.5 font-semibold text-[#B91C1C]">
                            FAIL ({r.observations_count} finding{r.observations_count === 1 ? "" : "s"})
                          </span>
                        ) : r.status === "NOT VERIFIABLE" ? (
                          <span
                            title={r.reason ?? "Required inputs unavailable"}
                            className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-[#B45309]"
                          >
                            NOT VERIFIABLE
                          </span>
                        ) : (
                          <span
                            title={r.reason ?? "Rule not executed"}
                            className="rounded bg-slate-100 px-2 py-0.5 font-semibold text-[#64748B]"
                          >
                            NOT RUN
                          </span>
                        )}
                        {r.reason && (r.status === "NOT VERIFIABLE" || r.status === "NOT RUN") && (
                          <div className="mt-0.5 text-[11px] text-[#64748B]">{r.reason}</div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="dpr-surface p-4">
            <h3 className="text-sm font-bold text-[#142D4F]">What Was Actually Compared</h3>
            <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
              <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
                <div className="text-[#64748B]">Structures Extracted</div>
                <div className="mt-1 text-lg font-bold text-[#142D4F]">
                  {(cmp.structures_design_count ?? 0) + (cmp.structures_existing_count ?? 0)}
                </div>
              </div>
              <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
                <div className="text-[#64748B]">Horizontal Curves</div>
                <div className="mt-1 text-lg font-bold text-[#142D4F]">{cmp.hcurves_count ?? 0}</div>
              </div>
              <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
                <div className="text-[#64748B]">Vertical Curves</div>
                <div className="mt-1 text-lg font-bold text-[#142D4F]">{cmp.vcurves_count ?? 0}</div>
              </div>
              <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
                <div className="text-[#64748B]">Civil Cost Verified</div>
                <div className="mt-1 text-sm font-bold text-[#172B45]">{fmtInr(cmp.civil_cost_inr)}</div>
              </div>
              <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
                <div className="text-[#64748B]">Labour Cess (1.00%)</div>
                <div className="mt-1 text-sm font-bold text-[#172B45]">{fmtInr(cmp.labour_cess_inr)}</div>
              </div>
              <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
                <div className="text-[#64748B]">GST Base Verification</div>
                <div className="mt-1 text-sm font-bold text-[#172B45]">{fmtInr(cmp.gst_inr)}</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "accuracy" && (
        <div className="dpr-enter space-y-4">
          {harness && (
            <div className="dpr-surface p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-[#142D4F]">
                  Synthetic Defect-Injection Benchmark ({harness.detected ?? 0}/{harness.injected ?? 0} Detected)
                </h3>
                <div className="flex gap-2 text-xs font-semibold">
                  <span className="rounded bg-emerald-100 px-2.5 py-0.5 text-[#16835D]">
                    Recall: {((harness.recall ?? 0) * 100).toFixed(0)}%
                  </span>
                  <span className="rounded bg-emerald-100 px-2.5 py-0.5 text-[#16835D]">
                    Precision: {((harness.precision ?? 0) * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
              {harness.cases && (
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 uppercase text-[#64748B]">
                        <th className="py-2">Injected Fault</th>
                        <th className="py-2">Target Rule</th>
                        <th className="py-2">Verdict</th>
                      </tr>
                    </thead>
                    <tbody>
                      {harness.cases.map((c) => (
                        <tr key={c.key} className="border-b border-slate-100">
                          <td className="py-1.5 text-[#172B45]">{c.description}</td>
                          <td className="py-1.5 font-mono font-semibold text-[#142D4F]">{c.target_rule}</td>
                          <td className="py-1.5 font-semibold text-[#16835D]">
                            {c.clean ? "PASS (0 collateral)" : "FAIL"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {gt?.verified_end_to_end && (
            <div className="dpr-surface p-4 text-xs">
              <h3 className="text-sm font-bold text-[#142D4F]">Isolated Ground-Truth Benchmark (TEST-001..TEST-005)</h3>
              <div className="mt-2 flex flex-wrap gap-4 font-semibold text-[#172B45]">
                <span>Precision: {((gt.verified_end_to_end.precision ?? 0) * 100).toFixed(1)}%</span>
                <span>Recall: {((gt.verified_end_to_end.recall ?? 0) * 100).toFixed(1)}%</span>
                <span>F1: {((gt.verified_end_to_end.f1 ?? 0) * 100).toFixed(1)}%</span>
                <span>Evidence Verification Rate: {((gt.verified_end_to_end.evidence_verification_rate ?? 0) * 100).toFixed(1)}%</span>
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "corridor" && corridor && (
        <div className="dpr-enter">
          <CorridorStripViewer projectId={activeProjectId} corridor={corridor} />
        </div>
      )}

      {tab === "completeness" && (
        <div className="dpr-enter space-y-5">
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

      {tab === "revisions" && (
        <RevisionsDiffPanel
          projectId={activeProjectId}
          userRole={dash?.effective_role ?? "auditor"}
          onReauditComplete={() => void loadWorkspace()}
        />
      )}

      {tab === "evidence" && (
        <div className="dpr-enter grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="space-y-2 lg:col-span-4">
            {findings.map((f) => (
              <button
                key={f.finding_id}
                type="button"
                onClick={() => setSelectedFindingId(f.finding_id)}
                className={`w-full rounded-lg border p-3 text-left text-xs transition ${
                  f.finding_id === activeFinding?.finding_id
                    ? "border-[#2864A6] bg-blue-50/50 shadow-xs"
                    : "dpr-surface hover:border-[#2864A6]/35"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono font-bold text-[#142D4F]">{f.rule_id}</span>
                  <SeverityBadge severity={f.severity} />
                </div>
                <div className="mt-1 font-semibold text-[#172B45]">{f.title}</div>
                <div className="mt-1 text-[11px] text-[#64748B]">{f.status}</div>
              </button>
            ))}
          </div>
          <div className="space-y-4 lg:col-span-8">
            {activeFinding && (
              <>
                <FindingStatusPanel
                  key={activeFinding.finding_id}
                  finding={activeFinding}
                  userRole={dash?.effective_role ?? "auditor"}
                  onTransition={handleTransition}
                  onEditObservation={handleEditObservation}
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
        <div className="dpr-enter space-y-5">
          <section className="dpr-surface p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-[#142D4F]">Review Memorandum &amp; Cryptographic Sign-Off Seal</h3>
                <p className="text-xs text-[#64748B]">
                  DOCX &amp; PDF reports embed highlighted proof crops alongside authoritative document hashes.
                </p>
              </div>
              {seal && (
                <span
                  className={`rounded-full px-3 py-0.5 text-xs font-bold ${
                    seal.seal_state === "SEAL_VERIFIED"
                      ? "bg-emerald-100 text-[#16835D]"
                      : "bg-amber-100 text-[#B45309]"
                  }`}
                >
                  {seal.seal_state}
                </span>
              )}
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              {(["docx", "xlsx", "pdf", "json", "md"] as const).map((fmt) => (
                <button
                  key={fmt}
                  type="button"
                  onClick={() => void handleDownload(fmt)}
                  className="inline-flex items-center gap-1.5 rounded-md bg-[#142D4F] px-3.5 py-2 text-xs font-bold uppercase text-white transition hover:bg-[#2864A6]"
                >
                  <IconDownload className="h-3.5 w-3.5" />
                  Download .{fmt}
                </button>
              ))}
            </div>
            {seal && (
              <p className="mt-3 break-all font-mono text-[11px] text-[#64748B]">
                SHA-256 Seal: {seal.seal_sha256}
              </p>
            )}
          </section>
          <AuditTrailTable logs={logs} />
        </div>
      )}
    </div>
  );
}
