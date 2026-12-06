"use client";

import { use, useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { AuditTrailTable } from "@/components/AuditTrailTable";
import { IconDownload, IconShieldCheck } from "@/components/ui/Icons";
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
    <AppShell
      projectId={id}
      projectCode={summary?.project.code}
      heading="Exports & Immutable Audit Trail"
      subtitle="Generate evidence-embedded NHAI Review Memoranda with cryptographic officer sign-off verification."
    >
      <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-2xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-[#142D4F]">Deliverable Formats</h2>
            <p className="mt-1 text-xs text-[#64748B]">
              DOCX and PDF memoranda embed cropped PDF proof thumbnails, Completeness Matrix, and SHA-256 Sign-Off Seal.
            </p>
          </div>
          {seal && (
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${
                seal.seal_state === "SEAL_VERIFIED"
                  ? "bg-emerald-100 text-[#16835D]"
                  : "bg-amber-100 text-[#B45309]"
              }`}
            >
              <IconShieldCheck className="h-3.5 w-3.5" />
              {seal.seal_state}
            </span>
          )}
        </div>

        <div className="mt-4 flex flex-wrap gap-3">
          {(["docx", "xlsx", "pdf", "json", "md"] as const).map((fmt) => (
            <button
              key={fmt}
              type="button"
              onClick={() => void handleDownload(fmt)}
              className="inline-flex items-center gap-1.5 rounded-md bg-[#142D4F] px-4 py-2 text-xs font-bold uppercase text-white transition hover:bg-[#2864A6]"
            >
              <IconDownload className="h-3.5 w-3.5" />
              Download .{fmt}
            </button>
          ))}
        </div>
      </section>

      {seal && (
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-[#142D4F]">Officer Sign-Off Readiness & Seal Preview</h2>
          <div className="mt-3 grid grid-cols-2 gap-3 text-xs md:grid-cols-4">
            <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
              <div className="text-[#64748B]">Pending Triage</div>
              <div className="mt-0.5 text-lg font-bold text-[#172B45]">{seal.pending_triage_count}</div>
            </div>
            <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
              <div className="text-[#64748B]">Accepted Findings</div>
              <div className="mt-0.5 text-lg font-bold text-[#16835D]">{seal.accepted_count}</div>
            </div>
            <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
              <div className="text-[#64748B]">Rejected Findings</div>
              <div className="mt-0.5 text-lg font-bold text-[#172B45]">{seal.rejected_count}</div>
            </div>
            <div className="rounded border border-slate-200 bg-[#F4F7FB] p-3">
              <div className="text-[#64748B]">Authoritative Docs</div>
              <div className="mt-0.5 text-lg font-bold text-[#142D4F]">{seal.authoritative_doc_count}</div>
            </div>
          </div>
          <p className="mt-3 break-all font-mono text-[11px] text-[#64748B]">
            SHA-256 Digest: {seal.seal_sha256}
          </p>
        </section>
      )}

      <AuditTrailTable logs={logs} />
    </AppShell>
  );
}
