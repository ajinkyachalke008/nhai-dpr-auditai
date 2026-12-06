"use client";

import { useState } from "react";
import type { UncertainMatchItem, UserRole } from "@/lib/types";
import { canResolveDisambiguation } from "@/lib/rbac";

interface DisambiguationQueueProps {
  items: UncertainMatchItem[];
  userRole: UserRole;
  onResolve: (
    matchId: string,
    resolution: "linked" | "split" | "ignored",
    structureId: string | null,
    note: string
  ) => Promise<void>;
}

export function DisambiguationQueue({ items, userRole, onResolve }: DisambiguationQueueProps) {
  const [notes, setNotes] = useState<Record<string, string>>({});
  const canBind = canResolveDisambiguation(userRole);

  if (items.length === 0) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-500">
        No ambiguous structure matches queued.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {items.map((item) => (
        <div key={item.match_id} className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="rounded bg-[#1F3864] px-2 py-0.5 text-xs font-semibold text-white">
                {item.source_record.structure_type}
              </span>
              <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs">
                {item.source_record.chainage_label}
              </span>
              <span className="rounded bg-amber-50 px-2 py-0.5 text-xs font-semibold uppercase text-amber-800">
                {item.source_record.chainage_basis}
              </span>
              <span className="rounded bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-800">
                {item.source_record.side}
              </span>
            </div>
            <span className="text-xs text-slate-500">
              {item.uncertainty_reason} · confidence {(item.confidence * 100).toFixed(0)}% · status:{" "}
              <strong>{item.status}</strong>
            </span>
          </div>

          <div className="mb-3 space-y-1.5">
            {item.candidate_structures.map((cand) => (
              <div
                key={cand.structure_id}
                className="flex flex-wrap items-center justify-between rounded border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
              >
                <div className="flex items-center gap-2">
                  <span className="font-mono font-semibold text-slate-800">{cand.canonical_key}</span>
                  <span className="rounded bg-white px-1.5 py-0.5 uppercase text-slate-600">{cand.chainage_basis}</span>
                  <span className="rounded bg-white px-1.5 py-0.5 text-slate-600">{cand.side}</span>
                  <span className="text-slate-500">delta {cand.delta_m} m</span>
                </div>
                {canBind && item.status === "pending" && (
                  <button
                    type="button"
                    onClick={() => onResolve(item.match_id, "linked", cand.structure_id, notes[item.match_id] ?? "")}
                    className="rounded bg-emerald-700 px-2.5 py-1 font-semibold text-white hover:bg-emerald-800"
                  >
                    Link to Candidate
                  </button>
                )}
              </div>
            ))}
          </div>

          {item.status === "pending" && (
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="text"
                value={notes[item.match_id] ?? ""}
                onChange={(e) => setNotes((prev) => ({ ...prev, [item.match_id]: e.target.value }))}
                placeholder="Officer disambiguation note..."
                className="min-w-[220px] flex-1 rounded border border-slate-300 px-2.5 py-1 text-xs"
              />
              {canBind && (
                <>
                  <button
                    type="button"
                    onClick={() => onResolve(item.match_id, "split", null, notes[item.match_id] ?? "")}
                    className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Keep Separate (Split)
                  </button>
                  <button
                    type="button"
                    onClick={() => onResolve(item.match_id, "ignored", null, notes[item.match_id] ?? "")}
                    className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-500 hover:bg-slate-50"
                  >
                    Ignore
                  </button>
                </>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
