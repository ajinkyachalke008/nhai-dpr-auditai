"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { computeAxisTicks, formatChainage } from "@/lib/chainage";
import type { CorridorData, CorridorFindingPin, CorridorStructurePoint } from "@/lib/types";
import { AlignmentProfileChart } from "./corridor/AlignmentProfileChart";
import { DxfCadPreview } from "./corridor/DxfCadPreview";
import { StructureClearanceDiagram } from "./corridor/StructureClearanceDiagram";
import { TcsCrossSectionBlueprint } from "./corridor/TcsCrossSectionBlueprint";

interface CorridorStripViewerProps {
  projectId: string;
  corridor: CorridorData;
}

const SEV_COLOR: Record<string, string> = {
  Critical: "#DC2626",
  Major: "#EA580C",
  Minor: "#D97706",
  Advisory: "#2563EB",
};

const TCS_PALETTE: Record<string, string> = {
  "TCS-1": "#10B981",
  "TCS-2": "#059669",
  "TCS-3": "#0D9488",
};

type SelectedItem =
  | { kind: "structure"; item: CorridorStructurePoint }
  | { kind: "finding"; item: CorridorFindingPin }
  | { kind: "gap"; start_m: number; end_m: number; length_m: number }
  | {
      kind: "curve";
      curve_no: string;
      start_m: number | null;
      end_m: number | null;
      radius_m: number | null;
      min_radius_m: number | null;
      speed_kmh: number | null;
    }
  | null;

export function CorridorStripViewer({ projectId, corridor }: CorridorStripViewerProps) {
  const startM = corridor.extent.start_m;
  const endM = Math.max(startM + 1000, corridor.extent.end_m);
  const spanM = Math.max(1000, endM - startM);

  const initialCursor = useMemo(() => {
    if (corridor.tcs_intervals.length > 0) {
      const seg = corridor.tcs_intervals[0];
      return Math.round((seg.start_m + seg.end_m) / 2);
    }
    return Math.round((startM + endM) / 2);
  }, [corridor.tcs_intervals, startM, endM]);

  const [basisFilter, setBasisFilter] = useState<"ALL" | "DESIGN" | "EXISTING">("ALL");
  const [severityFilter, setSeverityFilter] = useState<string>("ALL");
  const [zoomPct, setZoomPct] = useState<number>(100);
  const [selectedChainageM, setSelectedChainageM] = useState<number>(initialCursor);
  const [selected, setSelected] = useState<SelectedItem>(null);

  const svgWidth = Math.round((960 * zoomPct) / 100);
  const padX = 54;
  const plotWidth = svgWidth - padX * 2;
  const xFor = (ch: number) =>
    padX + ((Math.min(endM, Math.max(startM, ch)) - startM) / spanM) * plotWidth;

  const visibleStructures = useMemo(
    () =>
      corridor.structures.filter((s) =>
        basisFilter === "ALL" ? true : s.chainage_basis.toUpperCase() === basisFilter
      ),
    [corridor.structures, basisFilter]
  );

  const visibleFindings = useMemo(
    () =>
      corridor.findings.filter(
        (f) =>
          f.chainage_m !== null &&
          (severityFilter === "ALL" ? true : f.severity === severityFilter)
      ),
    [corridor.findings, severityFilter]
  );

  const ticks = useMemo(() => computeAxisTicks(startM, endM), [startM, endM]);
  const roadSegments = corridor.road_tables ?? [];

  const totalTcsCoveredKm = useMemo(
    () =>
      corridor.tcs_intervals.reduce(
        (acc, seg) =>
          acc + Math.max(0, Math.min(endM, seg.end_m) - Math.max(startM, seg.start_m)) / 1000,
        0
      ),
    [corridor.tcs_intervals, startM, endM]
  );

  const kmzGeo = useMemo(() => {
    const allPts: [number, number][] = [];
    for (const tr of corridor.kmz_tracks) {
      allPts.push(...tr.points);
    }
    for (const mk of corridor.kmz_markers) {
      allPts.push([mk.lon, mk.lat]);
    }
    if (allPts.length === 0) return null;
    const lons = allPts.map((p) => p[0]);
    const lats = allPts.map((p) => p[1]);
    const minLon = Math.min(...lons);
    const maxLon = Math.max(...lons);
    const minLat = Math.min(...lats);
    const maxLat = Math.max(...lats);
    const spanLon = Math.max(0.001, maxLon - minLon);
    const spanLat = Math.max(0.001, maxLat - minLat);
    const toXY = (lon: number, lat: number): [number, number] => [
      24 + ((lon - minLon) / spanLon) * 512,
      216 - ((lat - minLat) / spanLat) * 184,
    ];
    return {
      tracks: corridor.kmz_tracks.map((tr) => ({
        name: tr.name,
        length_km: tr.length_km,
        polyline: tr.points.map((p) => toXY(p[0], p[1]).join(",")).join(" "),
      })),
      markers: corridor.kmz_markers.map((mk) => {
        const [cx, cy] = toXY(mk.lon, mk.lat);
        return { ...mk, cx, cy };
      }),
    };
  }, [corridor.kmz_tracks, corridor.kmz_markers]);

  const cursorX = xFor(selectedChainageM);

  return (
    <div className="dpr-enter space-y-6">
      <section className="dpr-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-[#142D4F]">
              Chainage Straight-Line Diagram (SLD) — {corridor.project_code}
            </h2>
            <p className="text-xs text-slate-600">
              Extent: <span className="font-mono font-semibold">{formatChainage(startM)}</span> to{" "}
              <span className="font-mono font-semibold">{formatChainage(endM)}</span> (
              {(spanM / 1000).toFixed(3)} km) · {corridor.structures.length} structures ·{" "}
              {corridor.tcs_gaps.length} TCS gap(s) ·{" "}
              {corridor.curves_summary.flagged_curves.length} sharp curve(s)
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {(["ALL", "DESIGN", "EXISTING"] as const).map((b) => (
              <button
                key={b}
                type="button"
                onClick={() => setBasisFilter(b)}
                className={`rounded px-2.5 py-1 font-semibold transition ${
                  basisFilter === b
                    ? "bg-[#142D4F] text-white"
                    : "border border-slate-300 text-slate-700 hover:bg-slate-50"
                }`}
              >
                {b === "ALL" ? "All Bases" : `${b} Basis`}
              </button>
            ))}
            <select
              aria-label="Severity filter"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="rounded border border-slate-300 px-2 py-1 text-xs"
            >
              <option value="ALL">All Severities</option>
              <option value="Critical">Critical</option>
              <option value="Major">Major</option>
              <option value="Minor">Minor</option>
              <option value="Advisory">Advisory</option>
            </select>
            <label className="flex items-center gap-1.5 text-slate-600">
              Zoom
              <input
                aria-label="Zoom corridor"
                type="range"
                min={100}
                max={400}
                step={25}
                value={zoomPct}
                onChange={(e) => setZoomPct(Number(e.target.value))}
              />
            </label>
          </div>
        </div>

        {/* Interactive Station Scrubber */}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-md border border-slate-200/80 bg-[#F8FAFC] px-3 py-2 text-xs">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-[#142D4F]">Synchronized Station Cursor:</span>
            <span className="rounded bg-[#142D4F] px-2 py-0.5 font-mono font-bold text-[#E6A23C]">
              Km {formatChainage(selectedChainageM)}
            </span>
          </div>
          <div className="flex flex-1 items-center gap-3 min-w-[200px]">
            <input
              aria-label="Inspect chainage station"
              type="range"
              min={startM}
              max={endM}
              step={100}
              value={selectedChainageM}
              onChange={(e) => setSelectedChainageM(Number(e.target.value))}
              className="w-full accent-[#2864A6]"
            />
            {corridor.tcs_gaps.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  const g = corridor.tcs_gaps[0];
                  setSelectedChainageM(Math.round((g.start_m + g.end_m) / 2));
                  setSelected({ kind: "gap", ...g });
                }}
                className="shrink-0 rounded border border-red-200 bg-red-50 px-2.5 py-1 text-[11px] font-semibold text-[#DC3545] hover:bg-red-100"
              >
                Focus TCS Gap
              </button>
            )}
          </div>
        </div>

        <div className="mt-3 overflow-x-auto rounded border border-slate-200 bg-slate-50/70 p-3">
          <svg
            role="img"
            aria-label="Highway chainage straight-line diagram"
            width={svgWidth}
            height={264}
            className="block"
            onClick={(ev) => {
              const rect = ev.currentTarget.getBoundingClientRect();
              const clickX = ev.clientX - rect.left;
              if (clickX >= padX && clickX <= svgWidth - padX) {
                const ratio = (clickX - padX) / plotWidth;
                setSelectedChainageM(Math.round(startM + ratio * spanM));
              }
            }}
          >
            <text x={6} y={32} fontSize={9.5} fill="#475569" fontWeight={600}>
              TCS Band
            </text>
            <text x={6} y={58} fontSize={9.5} fill="#475569" fontWeight={600}>
              Aux Roads
            </text>
            <text x={6} y={130} fontSize={9.5} fill="#475569" fontWeight={600}>
              Structures
            </text>
            <text x={6} y={182} fontSize={9.5} fill="#475569" fontWeight={600}>
              Findings
            </text>
            <text x={6} y={222} fontSize={9.5} fill="#475569" fontWeight={600}>
              Curves
            </text>

            {/* Base highway centerline */}
            <line x1={padX} y1={90} x2={svgWidth - padX} y2={90} stroke="#94A3B8" strokeWidth={2} />

            {/* TCS covered intervals */}
            {corridor.tcs_intervals.map((seg, i) => {
              const x1 = xFor(Math.max(startM, seg.start_m));
              const x2 = xFor(Math.min(endM, seg.end_m));
              const fill = TCS_PALETTE[seg.label.toUpperCase()] ?? "#10B981";
              return (
                <rect
                  key={`tcs-${i}`}
                  x={x1}
                  y={20}
                  width={Math.max(3, x2 - x1)}
                  height={16}
                  rx={3}
                  fill={fill}
                  opacity={0.8}
                  className="cursor-pointer"
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedChainageM(Math.round((seg.start_m + seg.end_m) / 2));
                  }}
                >
                  <title>{`${seg.label} (${seg.lane_config ?? "TCS"}): ${formatChainage(seg.start_m)} - ${formatChainage(seg.end_m)}`}</title>
                </rect>
              );
            })}

            {/* TCS uncovered gaps */}
            {corridor.tcs_gaps.map((gap, i) => {
              const x1 = xFor(gap.start_m);
              const x2 = xFor(gap.end_m);
              return (
                <rect
                  key={`gap-${i}`}
                  x={x1}
                  y={20}
                  width={Math.max(4, x2 - x1)}
                  height={16}
                  rx={3}
                  fill="#EF4444"
                  opacity={0.85}
                  className="cursor-pointer"
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedChainageM(Math.round((gap.start_m + gap.end_m) / 2));
                    setSelected({ kind: "gap", ...gap });
                  }}
                >
                  <title>{`TCS Gap (${(gap.length_m / 1000).toFixed(2)} km): ${formatChainage(gap.start_m)} - ${formatChainage(gap.end_m)}`}</title>
                </rect>
              );
            })}

            {/* Auxiliary Service Road / Slip Road / Separator LHS & RHS bands */}
            {roadSegments.map((rd, idx) => {
              const x1 = xFor(rd.start_m);
              const x2 = xFor(rd.end_m);
              const w = Math.max(4, x2 - x1);
              const sideUp = rd.side.toUpperCase();
              const color =
                rd.kind === "SEPARATOR"
                  ? "#F59E0B"
                  : rd.kind === "SLIP_ROAD"
                  ? "#0284C7"
                  : "#2864A6";
              const lanes =
                sideUp === "BHS" || sideUp === "BOTH"
                  ? [44, 62]
                  : sideUp === "RHS"
                  ? [62]
                  : [44];
              return lanes.map((ly) => (
                <rect
                  key={`rd-${idx}-${ly}`}
                  x={x1}
                  y={ly}
                  width={w}
                  height={8}
                  rx={2}
                  fill={color}
                  opacity={0.78}
                >
                  <title>{`${rd.kind} (${rd.side}, W=${rd.width_m ?? "?"}m): ${formatChainage(rd.start_m)} - ${formatChainage(rd.end_m)}`}</title>
                </rect>
              ));
            })}

            {/* Chainage ticks */}
            {ticks.map((ch) => {
              const tx = xFor(ch);
              return (
                <g key={`tick-${ch}`}>
                  <line x1={tx} y1={84} x2={tx} y2={98} stroke="#334155" strokeWidth={1.5} />
                  <text x={tx} y={110} textAnchor="middle" fontSize={9.5} fill="#334155">
                    {formatChainage(ch)}
                  </text>
                </g>
              );
            })}

            {/* Canonical Structures (Design vs. Existing swimlanes) */}
            <text x={padX} y={122} fontSize={8.5} fill="#142D4F" fontWeight={600}>
              Design
            </text>
            <text x={padX} y={146} fontSize={8.5} fill="#64748B" fontWeight={600}>
              Existing
            </text>
            {visibleStructures.map((s) => {
              const cx = xFor(Math.min(endM, Math.max(startM, s.chainage_m)));
              const isDesign = s.chainage_basis.toUpperCase() === "DESIGN";
              const cy = isDesign ? 122 : 144;
              const totalLen = Number(s.engineering_details?.total_len_m) || 0;
              const spanPx = totalLen > 40 ? Math.max(8, (totalLen / spanM) * plotWidth) : 0;
              return (
                <g key={s.structure_id}>
                  {spanPx > 0 && (
                    <rect
                      x={cx - spanPx / 2}
                      y={cy - 2}
                      width={spanPx}
                      height={4}
                      rx={1}
                      fill="#2864A6"
                      opacity={0.5}
                    />
                  )}
                  <circle
                    cx={cx}
                    cy={cy}
                    r={5.5}
                    fill={isDesign ? "#1F3864" : "#64748B"}
                    stroke="#FFFFFF"
                    strokeWidth={1.2}
                    className="cursor-pointer"
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedChainageM(s.chainage_m);
                      setSelected({ kind: "structure", item: s });
                    }}
                  >
                    <title>{`${s.structure_type} @ ${formatChainage(s.chainage_m)} (${s.chainage_basis}, ${s.side})`}</title>
                  </circle>
                </g>
              );
            })}

            {/* Range brackets for multi-span findings + Finding Severity Diamonds */}
            {visibleFindings.map((f) => {
              const cx = xFor(Math.min(endM, Math.max(startM, f.chainage_m ?? startM)));
              const fill = SEV_COLOR[f.severity] ?? "#475569";
              const cy = 178;
              return (
                <g key={f.finding_id}>
                  {(f.affected_ranges ?? []).map(([rs, re], rIdx) => {
                    const rx1 = xFor(rs);
                    const rx2 = xFor(re);
                    return (
                      <rect
                        key={`rng-${f.finding_id}-${rIdx}`}
                        x={rx1}
                        y={175}
                        width={Math.max(4, rx2 - rx1)}
                        height={6}
                        rx={2}
                        fill={fill}
                        opacity={0.22}
                      />
                    );
                  })}
                  <polygon
                    points={`${cx},${cy - 7} ${cx + 7},${cy} ${cx},${cy + 7} ${cx - 7},${cy}`}
                    fill={fill}
                    stroke="#FFFFFF"
                    strokeWidth={1}
                    className="cursor-pointer"
                    onClick={(e) => {
                      e.stopPropagation();
                      if (f.chainage_m !== null) setSelectedChainageM(f.chainage_m);
                      setSelected({ kind: "finding", item: f });
                    }}
                  >
                    <title>{`[${f.severity}] ${f.rule_id}: ${f.title}`}</title>
                  </polygon>
                </g>
              );
            })}

            {/* Flagged sharp horizontal curves */}
            {corridor.curves_summary.flagged_curves.map((c, idx) => {
              const midCh =
                c.start_m !== null && c.end_m !== null
                  ? (c.start_m + c.end_m) / 2
                  : c.start_m ?? startM;
              const cx = xFor(Math.min(endM, Math.max(startM, midCh)));
              return (
                <rect
                  key={`curve-${idx}`}
                  x={cx - 4}
                  y={214}
                  width={8}
                  height={8}
                  fill="#F59E0B"
                  stroke="#78350F"
                  strokeWidth={1}
                  className="cursor-pointer"
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedChainageM(Math.round(midCh));
                    setSelected({ kind: "curve", ...c });
                  }}
                >
                  <title>{`Curve ${c.curve_no || idx + 1} (R=${c.radius_m ?? "?"}m, V=${c.speed_kmh ?? "?"} km/h)`}</title>
                </rect>
              );
            })}

            {/* Synchronized vertical crosshair cursor */}
            <line
              x1={cursorX}
              y1={14}
              x2={cursorX}
              y2={244}
              stroke="#E6A23C"
              strokeWidth={1.6}
              strokeDasharray="4 3"
              pointerEvents="none"
            />
          </svg>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-4 text-[11px] text-slate-600">
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-4 rounded bg-emerald-500" /> TCS Covered
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-4 rounded bg-red-500" /> TCS Coverage Gap
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-4 rounded bg-[#2864A6]" /> Service / Slip Road
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-4 rounded bg-amber-500" /> Separator
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#1F3864]" /> Design Structure
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rotate-45 bg-red-600" /> Finding Pin
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 bg-amber-500" /> Sharp Curve
          </span>
        </div>

        {selected && (
          <div className="mt-4 rounded border border-blue-200 bg-blue-50/50 p-3 text-xs text-slate-800">
            {selected.kind === "finding" && (
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono font-bold text-[#1F3864]">{selected.item.rule_id}</span> ·{" "}
                  <span className="font-semibold">{selected.item.title}</span> (
                  {selected.item.chainage_m !== null
                    ? formatChainage(selected.item.chainage_m)
                    : "N/A"}
                  )
                </div>
                <Link
                  href={`/projects/${projectId}/review?findingId=${selected.item.finding_id}`}
                  className="rounded bg-[#1F3864] px-3 py-1 font-semibold text-white hover:bg-[#162848]"
                >
                  Open Evidence Inspector
                </Link>
              </div>
            )}
            {selected.kind === "structure" && (
              <div>
                <span className="font-mono font-bold text-[#1F3864]">
                  {selected.item.canonical_key}
                </span>{" "}
                · Type: {selected.item.structure_type} · Basis: {selected.item.chainage_basis} · Side:{" "}
                {selected.item.side}
              </div>
            )}
            {selected.kind === "gap" && (
              <div>
                <span className="font-bold text-red-700">Uncovered TCS Gap:</span>{" "}
                {formatChainage(selected.start_m)} to {formatChainage(selected.end_m)} (
                {(selected.length_m / 1000).toFixed(3)} km)
              </div>
            )}
            {selected.kind === "curve" && (
              <div>
                <span className="font-bold text-amber-800">Curve {selected.curve_no}:</span> Radius{" "}
                {selected.radius_m ?? "?"} m (Min: {selected.min_radius_m ?? "?"} m) · Speed{" "}
                {selected.speed_kmh ?? "?"} km/h
              </div>
            )}
          </div>
        )}
      </section>

      {/* Dynamic Parametric Cross-Section Profile at Cursor */}
      <TcsCrossSectionBlueprint corridor={corridor} selectedChainageM={selectedChainageM} />

      {/* Geometric Alignment Profile (Horizontal & Vertical Curves) */}
      <AlignmentProfileChart
        corridor={corridor}
        selectedChainageM={selectedChainageM}
        onSelectChainage={setSelectedChainageM}
      />

      {/* Underpass Clearances & Width / Span Compliance */}
      <StructureClearanceDiagram
        corridor={corridor}
        onSelectChainage={setSelectedChainageM}
      />

      {/* Uploaded CAD (.dxf) Vector Preview & Callout Cross-Check */}
      {(corridor.dxf_drawings ?? []).length > 0 && (
        <DxfCadPreview corridor={corridor} onSelectChainage={setSelectedChainageM} />
      )}

      {/* Offline KMZ Geo-Alignment or Length Reconciliation Ledger */}
      <section className="dpr-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-[#142D4F]">
              Offline KMZ Geo-Alignment &amp; Chainage Reconciliation
            </h3>
            <p className="text-xs text-slate-600">
              Air-gapped alignment telemetry (zero external map tiles) + design vs. existing length verification.
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            <span className="rounded bg-slate-100 px-2.5 py-1 font-semibold text-slate-800">
              KMZ Haversine Length: {corridor.kmz_length_km.toFixed(3)} km
            </span>
            {corridor.design_length_km !== null && (
              <span className="rounded bg-slate-100 px-2.5 py-1 font-semibold text-slate-800">
                Design Length: {corridor.design_length_km.toFixed(3)} km
              </span>
            )}
          </div>
        </div>

        {kmzGeo ? (
          <div className="mt-3 rounded border border-slate-200 bg-slate-950 p-3">
            <svg
              role="img"
              aria-label="Offline KMZ alignment geo plot"
              viewBox="0 0 560 240"
              className="h-60 w-full"
            >
              {kmzGeo.tracks.map((tr, i) => (
                <polyline
                  key={`kmz-tr-${i}`}
                  className="dpr-route-draw"
                  fill="none"
                  stroke="#38BDF8"
                  strokeWidth={2.5}
                  points={tr.polyline}
                >
                  <title>{`${tr.name} (${tr.length_km} km)`}</title>
                </polyline>
              ))}
              {kmzGeo.markers.map((mk, i) => (
                <g key={`kmz-mk-${i}`}>
                  <circle cx={mk.cx} cy={mk.cy} r={4} fill="#F59E0B" />
                  <text x={mk.cx + 6} y={mk.cy + 3} fontSize={9} fill="#E2E8F0">
                    {mk.name}
                  </text>
                </g>
              ))}
            </svg>
          </div>
        ) : (
          <div className="mt-3 grid grid-cols-1 gap-3 text-xs sm:grid-cols-3">
            <div className="rounded-md border border-slate-200/80 bg-[#F8FAFC] p-3">
              <div className="text-[11px] font-semibold uppercase text-[#64748B]">Design vs Existing Extent</div>
              <div className="mt-1 font-mono font-bold text-[#142D4F]">
                {formatChainage(startM)} -&gt; {formatChainage(endM)}
              </div>
              <div className="mt-0.5 text-[#64748B]">
                {corridor.existing_extent
                  ? `Existing: ${formatChainage(corridor.existing_extent.start_m)} -> ${formatChainage(corridor.existing_extent.end_m)}`
                  : "Existing extent not tabulated"}
              </div>
            </div>
            <div className="rounded-md border border-slate-200/80 bg-[#F8FAFC] p-3">
              <div className="text-[11px] font-semibold uppercase text-[#64748B]">TCS Assigned vs Gap</div>
              <div className="mt-1 font-mono font-bold text-[#16835D]">
                {totalTcsCoveredKm.toFixed(3)} km covered
              </div>
              <div className="mt-0.5 text-[#DC3545]">
                {(
                  corridor.tcs_gaps.reduce((acc, g) => acc + g.length_m, 0) / 1000
                ).toFixed(3)}{" "}
                km uncovered
              </div>
            </div>
            <div className="rounded-md border border-slate-200/80 bg-[#F8FAFC] p-3">
              <div className="text-[11px] font-semibold uppercase text-[#64748B]">Offline KMZ Geo Status</div>
              <div className="mt-1 font-semibold text-[#172B45]">No `.kmz` file bundled</div>
              <div className="mt-0.5 text-[#64748B]">
                Upload a `.kmz` alignment package to render coordinate vector geometry offline.
              </div>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
