"use client";

import { useState } from "react";
import { formatChainage } from "@/lib/chainage";
import type { CorridorData, HorizontalCurvePoint, VerticalCurvePoint } from "@/lib/types";

interface AlignmentProfileChartProps {
  corridor: CorridorData;
  selectedChainageM: number;
  onSelectChainage: (chM: number) => void;
}

export function AlignmentProfileChart({
  corridor,
  selectedChainageM,
  onSelectChainage,
}: AlignmentProfileChartProps) {
  const [selectedHc, setSelectedHc] = useState<HorizontalCurvePoint | null>(null);
  const [selectedVc, setSelectedVc] = useState<VerticalCurvePoint | null>(null);

  const hcurves = corridor.curves_summary.hcurves ?? [];
  const vcurves = corridor.curves_summary.vcurves ?? [];
  const startM = corridor.extent.start_m;
  const endM = Math.max(startM + 1000, corridor.extent.end_m);
  const spanM = Math.max(1000, endM - startM);

  const maxRadius = Math.max(
    600,
    ...hcurves.map((c) => Math.max(c.radius_m ?? 0, c.min_radius_m ?? 0))
  );
  const maxK = Math.max(
    60,
    ...vcurves.map((v) => Math.max(v.k_value, v.required_k ?? 0))
  );

  const plottedVcurves = vcurves.filter((v) => v.chainage_m !== null);

  return (
    <section className="dpr-surface space-y-4 p-5" aria-label="Geometric Alignment Profile">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-[#142D4F]">
            Longitudinal Horizontal &amp; Vertical Alignment Profile
          </h3>
          <p className="text-xs text-[#64748B]">
            {corridor.curves_summary.total_hcurves} Horizontal Curve(s) &amp;{" "}
            {corridor.curves_summary.total_vcurves} Vertical Crest/Sag Curve(s) verified against IRC:SP:84-2019.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-[11px] font-semibold">
          <span className="rounded bg-blue-50 px-2.5 py-0.5 text-[#2864A6]">
            Compliant Envelope
          </span>
          <span className="rounded bg-red-50 px-2.5 py-0.5 text-[#DC3545]">
            Sub-Minimum / Sharp Zone
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Horizontal Curve Radius Envelope */}
        <div className="rounded-md border border-slate-200/80 bg-[#F8FAFC] p-3">
          <div className="mb-2 flex items-center justify-between text-xs">
            <span className="font-bold text-[#142D4F]">
              Horizontal Curve Radius vs. IRC Min (m)
            </span>
            <span className="text-[11px] text-[#64748B]">{hcurves.length} indexed curves</span>
          </div>

          {hcurves.length === 0 ? (
            <p className="py-8 text-center text-xs text-[#64748B]">
              No detailed horizontal curve table rows serialized for this run.
            </p>
          ) : (
            <svg
              role="img"
              aria-label="Horizontal curve radius vs IRC minimum envelope"
              viewBox="0 0 420 150"
              className="h-36 w-full"
            >
              <line x1={34} y1={122} x2={406} y2={122} stroke="#CBD5E1" strokeWidth={1} />
              <line x1={34} y1={18} x2={34} y2={122} stroke="#CBD5E1" strokeWidth={1} />
              <text x={30} y={24} textAnchor="end" fontSize={8} fill="#64748B">
                {Math.round(maxRadius)}m
              </text>
              <text x={30} y={122} textAnchor="end" fontSize={8} fill="#64748B">
                0
              </text>
              {hcurves.map((hc, idx) => {
                const slotW = 360 / Math.max(1, hcurves.length);
                const barW = Math.min(26, Math.max(6, slotW * 0.58));
                const bx = 42 + idx * slotW + (slotW - barW) / 2;
                const rad = hc.radius_m ?? 0;
                const bh = Math.max(4, (rad / maxRadius) * 96);
                const minY = hc.min_radius_m
                  ? 122 - (hc.min_radius_m / maxRadius) * 96
                  : null;
                const fill = hc.compliant ? "#2864A6" : "#DC3545";
                return (
                  <g
                    key={`${hc.curve_no}-${idx}`}
                    className="cursor-pointer"
                    onClick={() => {
                      setSelectedHc(hc);
                      if (hc.start_m !== null) onSelectChainage(hc.start_m);
                    }}
                  >
                    <rect
                      x={bx}
                      y={122 - bh}
                      width={barW}
                      height={bh}
                      rx={2}
                      fill={fill}
                      opacity={selectedHc?.curve_no === hc.curve_no ? 1 : 0.85}
                    >
                      <title>{`${hc.curve_no}: R=${hc.radius_m ?? "?"}m vs Min ${hc.min_radius_m ?? "?"}m (${hc.speed_kmh ?? "?"} km/h)`}</title>
                    </rect>
                    {minY !== null && (
                      <line
                        x1={bx - 2}
                        y1={minY}
                        x2={bx + barW + 2}
                        y2={minY}
                        stroke="#E6A23C"
                        strokeWidth={2}
                      />
                    )}
                    {hcurves.length <= 14 && (
                      <text
                        x={bx + barW / 2}
                        y={136}
                        textAnchor="middle"
                        fontSize={7.5}
                        fill="#475569"
                      >
                        {hc.curve_no}
                      </text>
                    )}
                  </g>
                );
              })}
            </svg>
          )}
          {selectedHc && (
            <div className="mt-2 rounded border border-blue-200 bg-white px-2.5 py-1.5 text-[11px] text-[#172B45]">
              <span className="font-mono font-bold text-[#142D4F]">{selectedHc.curve_no}</span> · R=
              {selectedHc.radius_m ?? "?"}m (Min {selectedHc.min_radius_m ?? "?"}m) · L=
              {selectedHc.length_m ?? "?"}m · {selectedHc.speed_kmh ?? "?"} km/h
              {selectedHc.start_m !== null ? ` @ Km ${formatChainage(selectedHc.start_m)}` : ""}
            </div>
          )}
        </div>

        {/* Vertical Curve Crest / Sag K-Value Profile */}
        <div className="rounded-md border border-slate-200/80 bg-[#F8FAFC] p-3">
          <div className="mb-2 flex items-center justify-between text-xs">
            <span className="font-bold text-[#142D4F]">
              Vertical Curves (Crest / Sag K-Value vs. Chainage)
            </span>
            <span className="text-[11px] text-[#64748B]">{plottedVcurves.length} PVI stations</span>
          </div>

          {plottedVcurves.length === 0 ? (
            <p className="py-8 text-center text-xs text-[#64748B]">
              No chainage-indexed vertical profile curves serialized for this run.
            </p>
          ) : (
            <svg
              role="img"
              aria-label="Vertical curve Crest and Sag profile along chainage"
              viewBox="0 0 420 150"
              className="h-36 w-full"
            >
              <line x1={30} y1={82} x2={406} y2={82} stroke="#94A3B8" strokeWidth={1.2} strokeDasharray="3 3" />
              {/* Synchronized chainage cursor */}
              {(() => {
                const cursorX =
                  34 + ((Math.min(endM, Math.max(startM, selectedChainageM)) - startM) / spanM) * 366;
                return (
                  <line x1={cursorX} y1={12} x2={cursorX} y2={132} stroke="#E6A23C" strokeWidth={1.5} />
                );
              })()}

              {plottedVcurves.map((vc, idx) => {
                const ch = vc.chainage_m ?? startM;
                const cx = 34 + ((Math.min(endM, Math.max(startM, ch)) - startM) / spanM) * 366;
                const mag = Math.max(14, Math.min(54, (vc.k_value / maxK) * 54));
                const isCrest = vc.ctype.toLowerCase() === "crest";
                const dy = isCrest ? -mag : mag;
                const color = vc.compliant ? (isCrest ? "#16835D" : "#2864A6") : "#DC3545";
                const pathD = `M ${cx - 14} 82 Q ${cx} ${82 + dy} ${cx + 14} 82`;
                return (
                  <g
                    key={`${vc.station}-${idx}`}
                    className="cursor-pointer"
                    onClick={() => {
                      setSelectedVc(vc);
                      onSelectChainage(ch);
                    }}
                  >
                    <path d={pathD} fill={color} fillOpacity={0.14} stroke={color} strokeWidth={2}>
                      <title>{`${vc.station} (${vc.ctype}, ${vc.sight}): K=${vc.k_value} vs Min ${vc.required_k ?? "?"}`}</title>
                    </path>
                    <rect
                      x={cx - 3}
                      y={82 + dy * 0.5 - 3}
                      width={6}
                      height={6}
                      rx={1}
                      fill={color}
                    />
                  </g>
                );
              })}

              <text x={34} y={142} fontSize={8} fill="#475569">
                {formatChainage(startM)}
              </text>
              <text x={400} y={142} textAnchor="end" fontSize={8} fill="#475569">
                {formatChainage(endM)}
              </text>
              <text x={217} y={142} textAnchor="middle" fontSize={7.5} fill="#64748B">
                Above datum: Crest · Below datum: Sag (click PVI to sync)
              </text>
            </svg>
          )}
          {selectedVc && (
            <div className="mt-2 rounded border border-blue-200 bg-white px-2.5 py-1.5 text-[11px] text-[#172B45]">
              <span className="font-mono font-bold text-[#142D4F]">PVI {selectedVc.station}</span> ·{" "}
              <span className="capitalize">{selectedVc.ctype}</span> ({selectedVc.sight}) · K=
              {selectedVc.k_value} (IRC Min {selectedVc.required_k ?? "N/A"}) ·{" "}
              {selectedVc.speed_kmh} km/h
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
