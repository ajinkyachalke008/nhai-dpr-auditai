"use client";

import type { AuditLogItem } from "@/lib/types";
import { IconClock } from "./ui/Icons";

export function AuditTrailTable({ logs }: { logs: AuditLogItem[] }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-2xs">
      <div className="mb-3 flex items-center gap-2">
        <IconClock className="h-4 w-4 text-[#2864A6]" />
        <h2 className="text-base font-bold text-[#142D4F]">Immutable Chronological Audit Trail</h2>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 uppercase text-[#64748B]">
              <th className="py-2 pr-3">Timestamp (UTC)</th>
              <th className="py-2 pr-3">Action</th>
              <th className="py-2 pr-3">Resource</th>
              <th className="py-2">Details</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.event_id} className="border-b border-slate-100">
                <td className="py-2.5 pr-3 font-mono text-[#64748B]">{log.created_at ?? "—"}</td>
                <td className="py-2.5 pr-3">
                  <span className="rounded bg-[#142D4F]/10 px-2 py-0.5 font-mono text-[11px] font-bold text-[#142D4F]">
                    {log.action}
                  </span>
                </td>
                <td className="py-2.5 pr-3 font-medium text-[#172B45]">{log.resource_type}</td>
                <td className="py-2.5 font-mono text-[11px] text-[#64748B]">{JSON.stringify(log.details)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
