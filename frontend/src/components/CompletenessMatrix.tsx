"use client";

import type { CompletenessCheckItem, DocumentItem, UserRole } from "@/lib/types";
import { canOverrideAuthority } from "@/lib/rbac";

interface CompletenessMatrixProps {
  checks: CompletenessCheckItem[];
  documents: DocumentItem[];
  userRole: UserRole;
  onOverrideAuthority?: (docId: string) => void;
}

const STATE_BADGE: Record<CompletenessCheckItem["state"], string> = {
  Found: "bg-emerald-50 text-emerald-700 border-emerald-300",
  "Not verified": "bg-amber-50 text-amber-800 border-amber-300",
  Missing: "bg-rose-50 text-rose-700 border-rose-300",
  Unreadable: "bg-red-100 text-red-900 border-red-400",
};

export function CompletenessMatrix({
  checks,
  documents,
  userRole,
  onOverrideAuthority,
}: CompletenessMatrixProps) {
  const allowOverride = canOverrideAuthority(userRole);

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
        <h2 className="mb-3 text-base font-bold text-[#1F3864]">Document Completeness Matrix</h2>
        {checks.length === 0 ? (
          <p className="text-sm text-slate-500">No completeness evaluation run yet. Upload documents and start an audit.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <th className="py-2 pr-3">Requirement</th>
                  <th className="py-2 pr-3">Scope</th>
                  <th className="py-2 pr-3">State</th>
                  <th className="py-2">Verification Notes</th>
                </tr>
              </thead>
              <tbody>
                {checks.map((c) => (
                  <tr key={c.check_id} className="border-b border-slate-100">
                    <td className="py-2 pr-3 font-medium text-slate-900">{c.display_name}</td>
                    <td className="py-2 pr-3 text-xs text-slate-500">{c.is_conditional ? "Conditional" : "Required"}</td>
                    <td className="py-2 pr-3">
                      <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-semibold ${STATE_BADGE[c.state]}`}>
                        {c.state}
                      </span>
                    </td>
                    <td className="py-2 text-xs text-slate-600">{c.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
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
