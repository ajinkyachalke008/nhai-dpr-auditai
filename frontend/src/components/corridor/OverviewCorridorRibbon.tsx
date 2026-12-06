"use client";

import { formatChainage } from "@/lib/chainage";
import type { CorridorData } from "@/lib/types";

interface OverviewCorridorRibbonProps {
  corridor: CorridorData;
  onOpenCorridor: () => void;
}

export function OverviewCorridorRibbon({
  corridor,
  onOpenCorridor,
}: OverviewCorridorRibbonProps) {
  const startM = corridor.extent.start_m;
  const endM = Math.max(startM + 1000, corridor.extent.end_m);
  const spanM = Math.max(1000, endM - startM);
  const xFor = (ch: number) => 16 + ((Math.min(endM, Math.max(startM, ch)) - startM) / spanM) * 648;

  const coveredM = corridor.tcs_intervals.reduce(
    (acc, s) => acc + Math.max(0, Math.min(endM, s.end_m) - Math.max(startM, s.start_m)),
    0
  );
  const coveragePct = Math.min(100, Math.round((coveredM / spanM) * 100));

  return (
    <div className="mt-3 rounded-md border border-slate-200/80 bg-[#F8FAFC] px-3 py-2.5">
      <div className="mb-1 flex flex-wrap items-center justify-between gap-2 text-[11px]">
        <div className="flex items-center gap-2">
          <span className="font-bold text-[#142D4F]">Corridor Digital Twin Strip</span>
          <span className="rounded bg-emerald-50 px-1.5 py-0.5 font-mono font-semibold text-[#16835D]">
            {coveragePct}% TCS Covered
          </span>
          {corridor.tcs_gaps.length > 0 && (
            <span className="rounded bg-red-50 px-1.5 py-0.5 font-mono font-semibold text-[#DC3545]">
              {corridor.tcs_gaps.length} TCS Gap(s)
            </span>
          )}
        </div>
        <button
          type="button"
          onClick={onOpenCorridor}
          className="font-semibold text-[#2864A6] transition hover:text-[#142D4F]"
        >
          Open Corridor SLD &amp; Geometry -&gt;
        </button>
      </div>

      <svg
        role="img"
        aria-label="Compact corridor TCS coverage and structure overview strip"
        viewBox="0 0 680 42"
        className="h-9 w-full"
      >
        <line x1={16} y1={18} x2={664} y2={18} stroke="#CBD5E1" strokeWidth={2} />
        {corridor.tcs_intervals.map((seg, i) => {
          const x1 = xFor(seg.start_m);
          const x2 = xFor(seg.end_m);
          return (
            <rect
              key={`ov-tcs-${i}`}
              x={x1}
              y={11}
              width={Math.max(2, x2 - x1)}
              height={12}
              rx={2}
              fill="#16835D"
              opacity={0.78}
            />
          );
        })}
        {corridor.tcs_gaps.map((gap, i) => {
          const x1 = xFor(gap.start_m);
          const x2 = xFor(gap.end_m);
          return (
            <rect
              key={`ov-gap-${i}`}
              x={x1}
              y={11}
              width={Math.max(3, x2 - x1)}
              height={12}
              rx={2}
              fill="#DC3545"
              opacity={0.85}
            />
          );
        })}
        {corridor.structures
          .filter((s) => s.chainage_basis.toUpperCase() === "DESIGN")
          .map((s) => (
            <line
              key={`ov-st-${s.structure_id}`}
              x1={xFor(s.chainage_m)}
              y1={6}
              x2={xFor(s.chainage_m)}
              y2={11}
              stroke="#142D4F"
              strokeWidth={1.5}
            />
          ))}
        {corridor.curves_summary.flagged_curves.map((fc, i) => {
          const ch = fc.start_m ?? startM;
          return (
            <rect
              key={`ov-sc-${i}`}
              x={xFor(ch) - 2}
              y={25}
              width={4}
              height={4}
              fill="#D97706"
            />
          );
        })}
        <text x={16} y={39} fontSize={8.5} fontWeight={600} fill="#142D4F">
          Km {formatChainage(startM)}
        </text>
        <text x={664} y={39} textAnchor="end" fontSize={8.5} fontWeight={600} fill="#142D4F">
          Km {formatChainage(endM)}
        </text>
      </svg>
    </div>
  );
}
