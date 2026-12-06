"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import type { CorridorData, CorridorFindingPin, CorridorStructurePoint } from "@/lib/types";

interface CorridorStripViewerProps {
  projectId: string;
  corridor: CorridorData;
}

function formatChainage(metres: number): string {
  const m = Math.max(0, Math.round(metres));
  const km = Math.floor(m / 1000);
  const rem = m % 1000;
  return `${km}+${String(rem).padStart(3, "0")}`;
}

const SEV_COLOR: Record<string, string> = {
  Critical: "#DC2626",
  Major: "#EA580C",
  Minor: "#D97706",
  Advisory: "#2563EB",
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
  const [basisFilter, setBasisFilter] = useState<"ALL" | "DESIGN" | "EXISTING">("ALL");
  const [severityFilter, setSeverityFilter] = useState<string>("ALL");
  const [zoomPct, setZoomPct] = useState<number>(100);
  const [selected, setSelected] = useState<SelectedItem>(null);

  const startM = corridor.extent.start_m;
  const endM = Math.max(startM + 1000, corridor.extent.end_m);
  const spanM = Math.max(1, endM - startM);

  const svgWidth = Math.round((960 * zoomPct) / 100);
  const padX = 48;
  const plotWidth = svgWidth - padX * 2;
  const xFor = (ch: number) => padX + ((ch - startM) / spanM) * plotWidth;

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
        (f) => f.chainage_m !== null && (severityFilter === "ALL" ? true : f.severity === severityFilter)
      ),
    [corridor.findings, severityFilter]
  );

  const ticks = useMemo(() => {
    const step = spanM > 40000 ? 10000 : spanM > 15000 ? 5000 : 2000;
    const firstTick = Math.ceil(startM / step) * step;
    const list: number[] = [startM];
    for (let t = firstTick; t < endM; t += step) {
      if (t - startM > 400 && endM - t > 400) list.push(t);
    }
    list.push(endM);
    return list;
  }, [startM, endM, spanM]);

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

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-[#1F3864]">
              Chainage Straight-Line Diagram (SLD) — {corridor.project_code}
            </h2>
            <p className="text-xs text-slate-600">
              Extent: <span className="font-mono font-semibold">{formatChainage(startM)}</span> to{" "}
              <span className="font-mono font-semibold">{formatChainage(endM)}</span> (
              {(spanM / 1000).toFixed(3)} km) · {corridor.structures.length} structures ·{" "}
              {corridor.tcs_gaps.length} TCS gap(s) · {corridor.curves_summary.flagged_curves.length} sharp curve(s)
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {(["ALL", "DESIGN", "EXISTING"] as const).map((b) => (
              <button
                key={b}
                type="button"
                onClick={() => setBasisFilter(b)}
                className={`rounded px-2.5 py-1 font-semibold ${
                  basisFilter === b ? "bg-[#1F3864] text-white" : "border border-slate-300 text-slate-700"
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
                max={250}
                step={25}
                value={zoomPct}
                onChange={(e) => setZoomPct(Number(e.target.value))}
              />
            </label>
          </div>
        </div>

        <div className="mt-4 overflow-x-auto rounded border border-slate-200 bg-slate-50/70 p-3">
          <svg
            role="img"
            aria-label="Highway chainage straight-line diagram"
            width={svgWidth}
            height={220}
            className="block"
          >
            <text x={8} y={36} fontSize={10} fill="#475569" fontWeight={600}>
              TCS Band
            </text>
            <text x={8} y={96} fontSize={10} fill="#475569" fontWeight={600}>
              Structures
            </text>
            <text x={8} y={146} fontSize={10} fill="#475569" fontWeight={600}>
              Findings
            </text>
            <text x={8} y={184} fontSize={10} fill="#475569" fontWeight={600}>
              Curves
            </text>

            {/* Base highway centerline */}
            <line x1={padX} y1={56} x2={svgWidth - padX} y2={56} stroke="#94A3B8" strokeWidth={2} />

            {/* TCS covered intervals */}
            {corridor.tcs_intervals.map((seg, i) => {
              const x1 = xFor(Math.max(startM, seg.start_m));
              const x2 = xFor(Math.min(endM, seg.end_m));
              return (
                <rect
                  key={`tcs-${i}`}
                  x={x1}
                  y={24}
                  width={Math.max(3, x2 - x1)}
                  height={16}
                  rx={3}
                  fill="#10B981"
                  opacity={0.75}
                >
                  <title>{`${seg.label}: ${formatChainage(seg.start_m)} - ${formatChainage(seg.end_m)}`}</title>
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
                  y={24}
                  width={Math.max(4, x2 - x1)}
                  height={16}
                  rx={3}
                  fill="#EF4444"
                  opacity={0.85}
                  className="cursor-pointer"
                  onClick={() => setSelected({ kind: "gap", ...gap })}
                >
                  <title>{`TCS Gap (${(gap.length_m / 1000).toFixed(2)} km): ${formatChainage(gap.start_m)} - ${formatChainage(gap.end_m)}`}</title>
                </rect>
              );
            })}

            {/* Chainage ticks */}
            {ticks.map((ch) => {
              const tx = xFor(ch);
              return (
                <g key={`tick-${ch}`}>
                  <line x1={tx} y1={50} x2={tx} y2={64} stroke="#334155" strokeWidth={1.5} />
                  <text x={tx} y={76} textAnchor="middle" fontSize={9.5} fill="#334155">
                    {formatChainage(ch)}
                  </text>
                </g>
              );
            })}

            {/* Canonical Structures (Design vs. Existing swimlanes) */}
            <text x={48} y={88} fontSize={8.5} fill="#1F3864" fontWeight={600}>
              Design
            </text>
            <text x={48} y={111} fontSize={8.5} fill="#64748B" fontWeight={600}>
              Existing
            </text>
            {visibleStructures.map((s) => {
              const cx = xFor(Math.min(endM, Math.max(startM, s.chainage_m)));
              const isDesign = s.chainage_basis.toUpperCase() === "DESIGN";
              return (
                <circle
                  key={s.structure_id}
                  cx={cx}
                  cy={isDesign ? 86 : 108}
                  r={5.5}
                  fill={isDesign ? "#1F3864" : "#64748B"}
                  stroke="#FFFFFF"
                  strokeWidth={1.2}
                  className="cursor-pointer"
                  onClick={() => setSelected({ kind: "structure", item: s })}
                >
                  <title>{`${s.structure_type} @ ${formatChainage(s.chainage_m)} (${s.chainage_basis}, ${s.side})`}</title>
                </circle>
              );
            })}

            {/* Finding Severity Diamonds */}
            {visibleFindings.map((f) => {
              const cx = xFor(Math.min(endM, Math.max(startM, f.chainage_m ?? startM)));
              const fill = SEV_COLOR[f.severity] ?? "#475569";
              const cy = 142;
              return (
                <polygon
                  key={f.finding_id}
                  points={`${cx},${cy - 7} ${cx + 7},${cy} ${cx},${cy + 7} ${cx - 7},${cy}`}
                  fill={fill}
                  stroke="#FFFFFF"
                  strokeWidth={1}
                  className="cursor-pointer"
                  onClick={() => setSelected({ kind: "finding", item: f })}
                >
                  <title>{`[${f.severity}] ${f.rule_id}: ${f.title}`}</title>
                </polygon>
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
                  y={176}
                  width={8}
                  height={8}
                  fill="#F59E0B"
                  stroke="#78350F"
                  strokeWidth={1}
                  className="cursor-pointer"
                  onClick={() => setSelected({ kind: "curve", ...c })}
                >
                  <title>{`Curve ${c.curve_no || idx + 1} (R=${c.radius_m ?? "?"}m, V=${c.speed_kmh ?? "?"} km/h)`}</title>
                </rect>
              );
            })}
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
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#1F3864]" /> Design Structure
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rotate-45 bg-red-600" /> Finding Pin
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 bg-amber-500" /> Sharp / Non-Compliant Curve
          </span>
        </div>

        {selected && (
          <div className="mt-4 rounded border border-blue-200 bg-blue-50/50 p-3 text-xs text-slate-800">
            {selected.kind === "finding" && (
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono font-bold text-[#1F3864]">{selected.item.rule_id}</span> ·{" "}
                  <span className="font-semibold">{selected.item.title}</span> (
                  {selected.item.chainage_m !== null ? formatChainage(selected.item.chainage_m) : "N/A"})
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
                <span className="font-mono font-bold text-[#1F3864]">{selected.item.canonical_key}</span> · Type:{" "}
                {selected.item.structure_type} · Basis: {selected.item.chainage_basis} · Side: {selected.item.side}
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
                <span className="font-bold text-amber-800">Curve {selected.curve_no}:</span>{" "}
                Radius {selected.radius_m ?? "?"} m (Min: {selected.min_radius_m ?? "?"} m) · Speed{" "}
                {selected.speed_kmh ?? "?"} km/h
              </div>
            )}
          </div>
        )}
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-[#1F3864]">Offline KMZ Geo-Alignment Vector Plot</h3>
            <p className="text-xs text-slate-600">
              Air-gapped SVG projection from uploaded KMZ placemarks (zero external map tile calls).
            </p>
          </div>
          <div className="flex flex-wrap gap-3 text-xs">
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
            <svg role="img" aria-label="Offline KMZ alignment geo plot" viewBox="0 0 560 240" className="h-60 w-full">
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
          <p className="mt-3 text-xs text-slate-500">
            No KMZ polyline tracks indexed in the latest audit run. Upload a `.kmz` alignment file to visualize the route geometry offline.
          </p>
        )}
      </section>
    </div>
  );
}
