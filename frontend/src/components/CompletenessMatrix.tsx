"use client";

import { useState } from "react";
import type { CompletenessCheckItem, DocumentItem, UserRole } from "@/lib/types";
import { canOverrideAuthority } from "@/lib/rbac";

interface CompletenessMatrixProps {
  checks: CompletenessCheckItem[];
  documents: DocumentItem[];
  userRole: UserRole;
  onOverrideAuthority?: (docId: string) => void;
}

const STATE_BADGE: Record<CompletenessCheckItem["state"], string> = {
  "Found and successfully processed": "bg-emerald-50 text-[#16835D] border-[#16835D]/30",
  "Present but not verified": "bg-amber-50 text-[#B45309] border-[#D97706]/30",
  "Uploaded but not processed": "bg-blue-50 text-[#2864A6] border-[#2864A6]/30",
  Missing: "bg-rose-50 text-[#DC3545] border-[#DC3545]/30",
  Unreadable: "bg-red-100 text-red-900 border-red-400",
  "Processing failed": "bg-red-100 text-red-900 border-red-500",
};

const FILTER_STATES: ReadonlyArray<"ALL" | CompletenessCheckItem["state"]> = [
  "ALL",
  "Found and successfully processed",
  "Present but not verified",
  "Uploaded but not processed",
  "Missing",
  "Unreadable",
  "Processing failed",
];

export function CompletenessMatrix({
  checks,
  documents,
  userRole,
  onOverrideAuthority,
}: CompletenessMatrixProps) {
  const [stateFilter, setStateFilter] = useState<string>("ALL");
  const allowOverride = canOverrideAuthority(userRole);
  const filteredChecks = checks.filter((c) => (stateFilter === "ALL" ? true : c.state === stateFilter));

  return (
    <div className="space-y-6">
      <section className="dpr-surface p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold text-[#142D4F]">Document Completeness Matrix</h2>
          <div className="flex flex-wrap gap-1.5 text-xs">
            {FILTER_STATES.map((st) => {
              const cnt = st === "ALL" ? checks.length : checks.filter((c) => c.state === st).length;
              return (
                <button
                  key={st}
                  type="button"
                  onClick={() => setStateFilter(st)}
                  className={`rounded-md px-2.5 py-1 font-semibold transition ${
                    stateFilter === st
                      ? "bg-[#142D4F] text-white"
                      : "border border-slate-200 bg-[#F4F7FB] text-[#64748B]"
                  }`}
                >
                  {st === "ALL" ? `All (${cnt})` : `${st} (${cnt})`}
                </button>
              );
            })}
          </div>
        </div>
        {filteredChecks.length === 0 ? (
          <p className="text-sm text-[#64748B]">No completeness items match the current filter.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase text-[#64748B]">
                  <th className="py-2 pr-3">Requirement</th>
                  <th className="py-2 pr-3">Scope</th>
                  <th className="py-2 pr-3">State</th>
                  <th className="py-2">Verification Notes</th>
                </tr>
              </thead>
              <tbody>
                {filteredChecks.map((c) => (
                  <tr key={c.check_id} className="border-b border-slate-100">
                    <td className="py-2 pr-3 font-medium text-[#172B45]">{c.display_name}</td>
                    <td className="py-2 pr-3 text-xs text-[#64748B]">{c.is_conditional ? "Conditional" : "Required"}</td>
                    <td className="py-2 pr-3">
                      <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-semibold ${STATE_BADGE[c.state]}`}>
                        {c.state}
                      </span>
                    </td>
                    <td className="py-2 text-xs text-[#64748B]">{c.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="dpr-surface p-4">
        <h2 className="mb-3 text-base font-bold text-[#1F3864]">Document Registry & Authority Precedence</h2>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-2 pr-3">Document</th>
                <th className="py-2 pr-3">Type</th>
                <th className="py-2 pr-3">Revision</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Authority</th>
                {allowOverride && <th className="py-2">Action</th>}
              </tr>
            </thead>
            <tbody>
              {documents.map((doc) => (
                <tr key={doc.document_id} className="border-b border-slate-100">
                  <td className="py-2 pr-3 font-medium text-slate-900">{doc.doc_name}</td>
                  <td className="py-2 pr-3 text-xs text-slate-600">{doc.doc_type}</td>
                  <td className="py-2 pr-3 text-xs font-mono">{doc.revision_number}</td>
                  <td className="py-2 pr-3 text-xs uppercase">{doc.status}</td>
                  <td className="py-2 pr-3">
                    {doc.is_authoritative ? (
                      <span className="rounded bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-800">
                        Authoritative
                      </span>
                    ) : (
                      <span className="text-xs text-slate-400">Superseded</span>
                    )}
                  </td>
                  {allowOverride && (
                    <td className="py-2">
                      {!doc.is_authoritative && onOverrideAuthority && (
                        <button
                          type="button"
                          onClick={() => onOverrideAuthority(doc.document_id)}
                          className="rounded border border-[#1F3864] px-2 py-0.5 text-xs font-medium text-[#1F3864] hover:bg-slate-50"
                        >
                          Make Authoritative
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
