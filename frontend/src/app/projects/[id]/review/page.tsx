"use client";

import { use, useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { EvidenceInspectorPdfJs } from "@/components/EvidenceInspectorPdfJs";
import { FindingStatusPanel } from "@/components/FindingStatusPanel";
import { SeverityBadge } from "@/components/ui/MotionPrimitives";
import { DprEmptyState } from "@/components/ui/StateViews";
import {
  getProjectSummary,
  listDocuments,
  listFindings,
  transitionFinding,
  updateFindingObservation,
} from "@/lib/api-client";
import type { DocumentItem, FindingItem, ProjectSummary } from "@/lib/types";

export default function ReviewPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [summary, setSummary] = useState<ProjectSummary | null>(null);
  const [findings, setFindings] = useState<FindingItem[]>([]);
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [engineFilter, setEngineFilter] = useState<string>("");

  const loadAll = useCallback(async () => {
    const q = engineFilter ? `?engine=${engineFilter}` : "";
    const [s, f, d] = await Promise.all([
      getProjectSummary(id),
      listFindings(id, q),
      listDocuments(id),
    ]);
    setSummary(s);
    setFindings(f);
    setDocs(d);
    const paramId =
      typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("findingId") : null;
    if (paramId && !selectedId && f.some((x) => x.finding_id === paramId)) {
      setSelectedId(paramId);
    } else if (f[0] && (!selectedId || !f.some((x) => x.finding_id === selectedId))) {
      setSelectedId(f[0].finding_id);
    }
  }, [id, engineFilter, selectedId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const activeFinding = findings.find((f) => f.finding_id === selectedId) ?? findings[0] ?? null;

  async function handleTransition(findingId: string, toStatus: string, rationale: string) {
    const updated = await transitionFinding(id, findingId, { to_status: toStatus, rationale });
    setFindings((prev) => prev.map((f) => (f.finding_id === updated.finding_id ? updated : f)));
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
    const updated = await updateFindingObservation(id, findingId, payload);
    setFindings((prev) => prev.map((f) => (f.finding_id === updated.finding_id ? updated : f)));
  }

  return (
    <AppShell
      projectId={id}
      projectCode={summary?.project.code}
      heading="Split-View Evidence Inspector"
      subtitle="Investigate rule findings side-by-side against decrypted source PDFs and record officer decisions."
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-medium text-[#64748B]">
          Showing {findings.length} verified observation(s)
        </div>
        <div className="flex gap-2 text-xs">
          {["", "A", "B", "C"].map((eng) => (
            <button
              key={eng || "all"}
              type="button"
              onClick={() => setEngineFilter(eng)}
              className={`rounded-md px-3 py-1 font-semibold transition ${
                engineFilter === eng
                  ? "bg-[#142D4F] text-white"
                  : "border border-slate-200 bg-white text-[#64748B] hover:text-[#172B45]"
              }`}
            >
              {eng ? `Engine ${eng}` : "All Engines"}
            </button>
          ))}
        </div>
      </div>

      <div className="dpr-enter grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-2 lg:col-span-5">
          {findings.length === 0 ? (
            <DprEmptyState
              title="No matching observations"
              description="No findings match the active engine filter. Switch back to All Engines to inspect all findings."
              actionLabel={engineFilter ? "Show All Engines" : undefined}
              onAction={engineFilter ? () => setEngineFilter("") : undefined}
            />
          ) : (
            findings.map((f) => (
              <button
                key={f.finding_id}
                type="button"
                onClick={() => setSelectedId(f.finding_id)}
                className={`w-full rounded-lg border p-3.5 text-left transition duration-150 ${
                  f.finding_id === activeFinding?.finding_id
                    ? "border-[#2864A6] bg-blue-50/50 shadow-xs"
                    : "dpr-surface hover:border-[#2864A6]/35"
                }`}
              >
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="font-mono font-bold text-[#142D4F]">{f.rule_id}</span>
                  <div className="flex items-center gap-1.5">
                    <SeverityBadge severity={f.severity} />
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-semibold text-[#172B45]">
                      {f.status}
                    </span>
                  </div>
                </div>
                <p className="mt-1.5 text-sm font-semibold text-[#172B45]">{f.title}</p>
                <p className="mt-0.5 text-xs text-[#64748B]">
                  Engine {f.engine}
                  {f.boq_classification ? ` · ${f.boq_classification}` : ""}
                </p>
              </button>
            ))
          )}
        </div>

        <div className="space-y-4 lg:col-span-7">
          {activeFinding && (
            <div key={activeFinding.finding_id} className="dpr-enter space-y-4">
              <FindingStatusPanel
                finding={activeFinding}
                userRole={summary?.effective_role ?? "auditor"}
                onTransition={handleTransition}
                onEditObservation={handleEditObservation}
              />
              <EvidenceInspectorPdfJs
                projectId={id}
                finding={activeFinding}
                documents={docs}
              />
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
