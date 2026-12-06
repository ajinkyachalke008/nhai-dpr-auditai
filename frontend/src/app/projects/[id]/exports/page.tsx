"use client";

import { use, useCallback, useEffect, useState } from "react";
import { AppNav } from "@/components/AppNav";
import { AuditTrailTable } from "@/components/AuditTrailTable";
import {
  exportUrl,
  getExportSeal,
  getProjectSummary,
  getStoredToken,
  listAuditLogs,
} from "@/lib/api-client";
import type { AuditLogItem, ProjectSummary, SignoffSeal } from "@/lib/types";

export default function ExportsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [summary, setSummary] = useState<ProjectSummary | null>(null);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [seal, setSeal] = useState<SignoffSeal | null>(null);

  const loadExportMeta = useCallback(async () => {
    const [s, l, sl] = await Promise.all([getProjectSummary(id), listAuditLogs(id), getExportSeal(id)]);
    setSummary(s);
    setLogs(l);
    setSeal(sl);
  }, [id]);

  useEffect(() => {
    void loadExportMeta();
  }, [loadExportMeta]);

  async function handleDownload(fmt: "docx" | "xlsx" | "pdf" | "json" | "md") {
    const token = getStoredToken();
    const res = await fetch(exportUrl(id, fmt), {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${summary?.project.code ?? "DPR"}_review.${fmt}`;
    a.click();
    URL.revokeObjectURL(url);
    void loadExportMeta();
  }

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={id} projectCode={summary?.project.code} />
      <main className="mx-auto max-w-7xl space-y-6 p-6">
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
          <h1 className="text-base font-bold text-[#1F3864]">Export Review Memorandum</h1>
          <p className="mt-1 text-xs text-slate-600">
            DOCX & PDF memoranda embed highlighted PDF proof crops alongside the Document Completeness Matrix and cryptographic Officer Sign-Off Seal.
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            {(["docx", "xlsx", "pdf", "json", "md"] as const).map((fmt) => (
              <button
                key={fmt}
                type="button"
                onClick={() => void handleDownload(fmt)}
                className="rounded bg-[#1F3864] px-4 py-2 text-xs font-semibold uppercase text-white hover:bg-[#162848]"
              >
                Download .{fmt}
              </button>
            ))}
          </div>
        </section>

        {seal && (
          <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-bold text-[#1F3864]">Officer Sign-Off & Cryptographic Seal</h2>
              <span
                className={`rounded-full px-3 py-0.5 text-xs font-bold ${
                  seal.seal_state === "SEAL_VERIFIED"
                    ? "bg-emerald-100 text-emerald-800"
                    : "bg-amber-100 text-amber-800"
                }`}
              >
                {seal.seal_state}
              </span>
            </div>
            <div className="mt-3 grid grid-cols-1 gap-3 text-xs md:grid-cols-4">
              <div className="rounded border border-slate-200 bg-slate-50 p-3">
                <div className="text-slate-500">Pending Triage</div>
                <div className="mt-0.5 text-base font-bold text-slate-900">{seal.pending_triage_count}</div>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3">
                <div className="text-slate-500">Accepted Findings</div>
                <div className="mt-0.5 text-base font-bold text-emerald-700">{seal.accepted_count}</div>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3">
                <div className="text-slate-500">Rejected Findings</div>
                <div className="mt-0.5 text-base font-bold text-slate-700">{seal.rejected_count}</div>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3">
                <div className="text-slate-500">Authoritative Docs</div>
                <div className="mt-0.5 text-base font-bold text-slate-900">{seal.authoritative_doc_count}</div>
              </div>
            </div>
            <p className="mt-3 break-all font-mono text-[11px] text-slate-600">
              SHA-256: {seal.seal_sha256}
            </p>
          </section>
        )}

        <AuditTrailTable logs={logs} />
      </main>
    </div>
  );
}
