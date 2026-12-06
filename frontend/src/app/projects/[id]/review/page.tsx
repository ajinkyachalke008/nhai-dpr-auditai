"use client";

import { use, useCallback, useEffect, useState } from "react";
import { AppNav } from "@/components/AppNav";
import { EvidenceInspectorPdfJs } from "@/components/EvidenceInspectorPdfJs";
import { FindingStatusPanel } from "@/components/FindingStatusPanel";
import {
  getProjectSummary,
  listDocuments,
  listFindings,
  transitionFinding,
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
    const paramId = typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("findingId") : null;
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

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={id} projectCode={summary?.project.code} />
      <main className="mx-auto max-w-7xl space-y-4 p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-lg font-bold text-[#1F3864]">Split-View Evidence Inspector</h1>
          <div className="flex gap-2 text-xs">
            {["", "A", "B", "C"].map((eng) => (
              <button
                key={eng || "all"}
                type="button"
                onClick={() => setEngineFilter(eng)}
                className={`rounded px-3 py-1 font-semibold ${
                  engineFilter === eng ? "bg-[#1F3864] text-white" : "border border-slate-300 bg-white text-slate-700"
                }`}
              >
                {eng ? `Engine ${eng}` : "All Engines"}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="space-y-2 lg:col-span-5">
            {findings.length === 0 ? (
              <div className="rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-500">
                No findings match the current filter.
              </div>
            ) : (
              findings.map((f) => (
                <button
                  key={f.finding_id}
                  type="button"
                  onClick={() => setSelectedId(f.finding_id)}
                  className={`w-full rounded-lg border p-3 text-left transition ${
                    f.finding_id === activeFinding?.finding_id
                      ? "border-[#1F3864] bg-blue-50/40"
                      : "border-slate-200 bg-white hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono font-bold text-[#1F3864]">{f.rule_id}</span>
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-semibold text-slate-700">
                      {f.status}
                    </span>
                  </div>
                  <p className="mt-1 text-sm font-semibold text-slate-900">{f.title}</p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {f.severity} · Engine {f.engine}
                    {f.boq_classification ? ` · ${f.boq_classification}` : ""}
                  </p>
                </button>
              ))
            )}
          </div>

          <div className="space-y-4 lg:col-span-7">
            {activeFinding && (
              <>
                <FindingStatusPanel
                  finding={activeFinding}
                  userRole={summary?.effective_role ?? "auditor"}
                  onTransition={handleTransition}
                />
                <EvidenceInspectorPdfJs
                  projectId={id}
                  finding={activeFinding}
                  documents={docs}
                />
              </>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
