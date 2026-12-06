"use client";

import type { AuditLogItem } from "@/lib/types";

export function AuditTrailTable({ logs }: { logs: AuditLogItem[] }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
      <h2 className="mb-3 text-base font-bold text-[#1F3864]">Immutable Activity & Audit Trail</h2>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 uppercase text-slate-500">
              <th className="py-2 pr-3">Timestamp</th>
              <th className="py-2 pr-3">Action</th>
              <th className="py-2 pr-3">Resource</th>
              <th className="py-2">Details</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.event_id} className="border-b border-slate-100">
                <td className="py-2 pr-3 font-mono text-slate-500">{log.created_at ?? "—"}</td>
                <td className="py-2 pr-3 font-semibold text-slate-800">{log.action}</td>
                <td className="py-2 pr-3 text-slate-600">{log.resource_type}</td>
                <td className="py-2 font-mono text-slate-600">{JSON.stringify(log.details)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
