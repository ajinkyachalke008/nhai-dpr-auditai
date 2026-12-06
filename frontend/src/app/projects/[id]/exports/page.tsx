"use client";

import { use, useEffect, useState } from "react";
import { AppNav } from "@/components/AppNav";
import { AuditTrailTable } from "@/components/AuditTrailTable";
import {
  exportUrl,
  getProjectSummary,
  getStoredToken,
  listAuditLogs,
} from "@/lib/api-client";
import type { AuditLogItem, ProjectSummary } from "@/lib/types";

export default function ExportsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [summary, setSummary] = useState<ProjectSummary | null>(null);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);

  useEffect(() => {
    void Promise.all([getProjectSummary(id), listAuditLogs(id)]).then(([s, l]) => {
      setSummary(s);
      setLogs(l);
    });
  }, [id]);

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
  }

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={id} projectCode={summary?.project.code} />
      <main className="mx-auto max-w-7xl space-y-6 p-6">
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
          <h1 className="text-base font-bold text-[#1F3864]">Export Review Memorandum</h1>
          <p className="mt-1 text-xs text-slate-600">
            All exports include the Document Completeness Matrix, 7-Point Evidence references, and officer sign-off block.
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

        <AuditTrailTable logs={logs} />
      </main>
    </div>
  );
}
