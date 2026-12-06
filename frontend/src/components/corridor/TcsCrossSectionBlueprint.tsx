"use client";

import { buildChainageSnapshot, formatChainage } from "@/lib/chainage";
import type { CorridorData } from "@/lib/types";

interface TcsCrossSectionBlueprintProps {
  corridor: CorridorData;
  selectedChainageM: number;
}

export function TcsCrossSectionBlueprint({
  corridor,
  selectedChainageM,
}: TcsCrossSectionBlueprintProps) {
  const snap = buildChainageSnapshot(corridor, selectedChainageM);
  const hasLeftAux = snap.lhsService.length > 0 || snap.lhsSlip.length > 0;
  const hasRightAux = snap.rhsService.length > 0 || snap.rhsSlip.length > 0;
  const leftRoad = snap.lhsService[0] ?? snap.lhsSlip[0] ?? null;
  const rightRoad = snap.rhsService[0] ?? snap.rhsSlip[0] ?? null;

  const lhsSep = snap.separators.find((s) => {
    const up = s.side.toUpperCase();
    return up === "LHS" || up === "BHS" || up === "BOTH";
  });
  const rhsSep = snap.separators.find((s) => {
    const up = s.side.toUpperCase();
    return up === "RHS" || up === "BHS" || up === "BOTH";
  });

  const isDivided =
    (snap.activeTcs?.lane_config ?? "").includes("4") ||
    (snap.activeTcs?.lane_config ?? "").includes("6") ||
    (snap.activeTcs?.tcs_type ?? "").toLowerCase().includes("4");

  return (
    <section className="dpr-surface p-5" aria-label="Parametric Cross-Section Blueprint">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-[#142D4F]">
            Cross-Section Profile @ Km {formatChainage(selectedChainageM)}
          </h3>
          <p className="text-xs text-[#64748B]">
            Sourced strictly from TCS Schedule &amp; Schedule-B road tables intersecting this station.
          </p>
        </div>
        {snap.activeTcs ? (
          <span className="rounded-md border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-bold text-[#16835D]">
            {snap.activeTcs.label}
            {snap.activeTcs.lane_config ? ` · ${snap.activeTcs.lane_config}` : ""}
            {snap.activeTcs.terrain ? ` · ${snap.activeTcs.terrain}` : ""}
          </span>
        ) : snap.activeGap ? (
          <span className="rounded-md border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-bold text-[#DC3545]">
            NO ASSIGNED TCS — DEFICIT ZONE
          </span>
        ) : (
          <span className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold text-[#64748B]">
            Outside Covered TCS Extent
          </span>
        )}
      </div>

      <div className="mt-3 overflow-x-auto rounded-md border border-slate-200/80 bg-[#F8FAFC] p-3">
        <svg
          role="img"
          aria-label={`Cross-section schematic at chainage ${formatChainage(selectedChainageM)}`}
          viewBox="0 0 640 165"
          className="h-44 w-full min-w-[460px]"
        >
          <defs>
            <pattern
              id="tcsGapHatch"
              width="8"
              height="8"
              patternTransform="rotate(45 0 0)"
              patternUnits="userSpaceOnUse"
            >
              <line x1="0" y1="0" x2="0" y2="8" stroke="#DC3545" strokeWidth="2" strokeOpacity="0.28" />
            </pattern>
          </defs>

          {/* Datum Subgrade Line */}
          <line x1={20} y1={126} x2={620} y2={126} stroke="#94A3B8" strokeWidth={1.5} strokeDasharray="4 3" />
          <text x={320} y={145} textAnchor="middle" fontSize={9.5} fill="#64748B">
            Chainage Station Km {formatChainage(selectedChainageM)} (widths from Schedule-B / TCS where specified)
          </text>

          {/* Left Auxiliary Service / Slip Road */}
          {hasLeftAux && leftRoad ? (
            <g>
              <line x1={30} y1={42} x2={132} y2={42} stroke="#2864A6" strokeWidth={1} />
              <text x={81} y={36} textAnchor="middle" fontSize={9} fontWeight={700} fill="#2864A6">
                {leftRoad.kind === "SLIP_ROAD" ? "LHS Slip" : "LHS Service"}{" "}
                {leftRoad.width_m ? `${leftRoad.width_m.toFixed(2)}m` : ""}
              </text>
              <rect x={30} y={96} width={102} height={24} rx={2} fill="#DBEAFE" stroke="#2864A6" strokeWidth={1.2} />
              <text x={81} y={111} textAnchor="middle" fontSize={8.5} fontWeight={600} fill="#142D4F">
                {leftRoad.kind.replace(/_/g, " ")}
              </text>
            </g>
          ) : (
            <g opacity={0.45}>
              <rect
                x={30}
                y={104}
                width={96}
                height={16}
                rx={2}
                fill="none"
                stroke="#CBD5E1"
                strokeDasharray="3 2"
              />
              <text x={78} y={115} textAnchor="middle" fontSize={8} fill="#94A3B8">
                No LHS Aux Road
              </text>
            </g>
          )}

          {/* Left Separator */}
          {lhsSep && (
            <g>
              <rect x={140} y={92} width={22} height={28} rx={2} fill="#FEF3C7" stroke="#D97706" strokeWidth={1.2} />
              <text x={151} y={84} textAnchor="middle" fontSize={8} fontWeight={700} fill="#B45309">
                {lhsSep.width_m ? `${lhsSep.width_m.toFixed(2)}m` : "Sep"}
              </text>
            </g>
          )}

          {/* Main Carriageway */}
          {snap.activeTcs ? (
            <g>
              <line x1={174} y1={42} x2={466} y2={42} stroke="#142D4F" strokeWidth={1.2} />
              <text x={320} y={34} textAnchor="middle" fontSize={9.5} fontWeight={700} fill="#142D4F">
                Main Carriageway · {snap.activeTcs.label}{" "}
                {snap.activeTcs.lane_config ? `(${snap.activeTcs.lane_config})` : ""}
              </text>

              {isDivided ? (
                <>
                  {/* Left 2 lanes + paved shoulder */}
                  <rect x={174} y={92} width={132} height={28} rx={2} fill="#142D4F" />
                  <line x1={194} y1={106} x2={298} y2={106} stroke="#FFFFFF" strokeWidth={1.2} strokeDasharray="6 5" />
                  {/* Median */}
                  <rect x={308} y={88} width={24} height={32} rx={2} fill="#E6A23C" fillOpacity={0.28} stroke="#E6A23C" />
                  <text x={320} y={107} textAnchor="middle" fontSize={7.5} fontWeight={700} fill="#92400E">
                    MED
                  </text>
                  {/* Right 2 lanes + paved shoulder */}
                  <rect x={334} y={92} width={132} height={28} rx={2} fill="#142D4F" />
                  <line x1={342} y1={106} x2={446} y2={106} stroke="#FFFFFF" strokeWidth={1.2} strokeDasharray="6 5" />
                </>
              ) : (
                <>
                  <rect x={194} y={94} width={252} height={26} rx={2} fill="#142D4F" />
                  <line x1={204} y1={107} x2={436} y2={107} stroke="#E6A23C" strokeWidth={1.5} strokeDasharray="7 5" />
                </>
              )}
              <text x={320} y={76} textAnchor="middle" fontSize={8.5} fill="#16835D" fontWeight={600}>
                Assigned Span: {formatChainage(snap.activeTcs.start_m)} to {formatChainage(snap.activeTcs.end_m)}
              </text>
            </g>
          ) : (
            <g>
              <rect
                x={174}
                y={90}
                width={292}
                height={32}
                rx={3}
                fill="url(#tcsGapHatch)"
                stroke="#DC3545"
                strokeWidth={1.4}
                strokeDasharray="5 3"
              />
              <text x={320} y={105} textAnchor="middle" fontSize={9.5} fontWeight={700} fill="#B91C1C">
                NO ASSIGNED TCS AT THIS STATION
              </text>
              <text x={320} y={117} textAnchor="middle" fontSize={8} fill="#7F1D1D">
                {snap.activeGap
                  ? `Uncovered gap: ${formatChainage(snap.activeGap.start_m)} -> ${formatChainage(snap.activeGap.end_m)} (${(snap.activeGap.length_m / 1000).toFixed(2)} km)`
                  : "No typical cross-section record covers this chainage"}
              </text>
            </g>
          )}

          {/* Right Separator */}
          {rhsSep && (
            <g>
              <rect x={478} y={92} width={22} height={28} rx={2} fill="#FEF3C7" stroke="#D97706" strokeWidth={1.2} />
              <text x={489} y={84} textAnchor="middle" fontSize={8} fontWeight={700} fill="#B45309">
                {rhsSep.width_m ? `${rhsSep.width_m.toFixed(2)}m` : "Sep"}
              </text>
            </g>
          )}

          {/* Right Auxiliary Service / Slip Road */}
          {hasRightAux && rightRoad ? (
            <g>
              <line x1={508} y1={42} x2={610} y2={42} stroke="#2864A6" strokeWidth={1} />
              <text x={559} y={36} textAnchor="middle" fontSize={9} fontWeight={700} fill="#2864A6">
                {rightRoad.kind === "SLIP_ROAD" ? "RHS Slip" : "RHS Service"}{" "}
                {rightRoad.width_m ? `${rightRoad.width_m.toFixed(2)}m` : ""}
              </text>
              <rect x={508} y={96} width={102} height={24} rx={2} fill="#DBEAFE" stroke="#2864A6" strokeWidth={1.2} />
              <text x={559} y={111} textAnchor="middle" fontSize={8.5} fontWeight={600} fill="#142D4F">
                {rightRoad.kind.replace(/_/g, " ")}
              </text>
            </g>
          ) : (
            <g opacity={0.45}>
              <rect
                x={514}
                y={104}
                width={96}
                height={16}
                rx={2}
                fill="none"
                stroke="#CBD5E1"
                strokeDasharray="3 2"
              />
              <text x={562} y={115} textAnchor="middle" fontSize={8} fill="#94A3B8">
                No RHS Aux Road
              </text>
            </g>
          )}
        </svg>
      </div>
    </section>
  );
}
