import type {
  BypassInterval,
  CorridorData,
  CorridorFindingPin,
  CorridorStructurePoint,
  RoadTableSegment,
  TcsGap,
  TcsInterval,
  VerticalCurvePoint,
} from "./types";

export function formatChainage(metres: number): string {
  const m = Math.max(0, Math.round(metres));
  const km = Math.floor(m / 1000);
  const rem = m % 1000;
  return `${km}+${String(rem).padStart(3, "0")}`;
}

export function computeAxisTicks(startM: number, endM: number): number[] {
  const spanM = Math.max(1000, endM - startM);
  const step =
    spanM > 40000 ? 10000 : spanM > 15000 ? 5000 : spanM > 6000 ? 2000 : 1000;
  const firstTick = Math.ceil(startM / step) * step;
  const margin = Math.max(300, step * 0.22);
  const list: number[] = [startM];
  for (let t = firstTick; t < endM; t += step) {
    if (t - startM > margin && endM - t > margin) {
      list.push(t);
    }
  }
  list.push(endM);
  return list;
}

export interface ChainageSnapshot {
  chainageM: number;
  activeTcs: TcsInterval | null;
  activeGap: TcsGap | null;
  lhsService: RoadTableSegment[];
  rhsService: RoadTableSegment[];
  lhsSlip: RoadTableSegment[];
  rhsSlip: RoadTableSegment[];
  separators: RoadTableSegment[];
  nearbyStructures: CorridorStructurePoint[];
  activeVcurve: VerticalCurvePoint | null;
  activeBypass: BypassInterval | null;
  nearbyFindings: CorridorFindingPin[];
}

function matchesSide(side: string, target: "LHS" | "RHS"): boolean {
  const up = side.toUpperCase();
  if (up === "BHS" || up === "BOTH") return true;
  return up === target;
}

export function buildChainageSnapshot(corridor: CorridorData, chainageM: number): ChainageSnapshot {
  const activeTcs =
    corridor.tcs_intervals.find((s) => s.start_m <= chainageM && chainageM <= s.end_m) ?? null;
  const activeGap =
    corridor.tcs_gaps.find((g) => g.start_m <= chainageM && chainageM <= g.end_m) ?? null;

  const roads = (corridor.road_tables ?? []).filter(
    (r) => r.start_m <= chainageM && chainageM <= r.end_m
  );

  const lhsService = roads.filter((r) => r.kind === "SERVICE_ROAD" && matchesSide(r.side, "LHS"));
  const rhsService = roads.filter((r) => r.kind === "SERVICE_ROAD" && matchesSide(r.side, "RHS"));
  const lhsSlip = roads.filter((r) => r.kind === "SLIP_ROAD" && matchesSide(r.side, "LHS"));
  const rhsSlip = roads.filter((r) => r.kind === "SLIP_ROAD" && matchesSide(r.side, "RHS"));
  const separators = roads.filter((r) => r.kind === "SEPARATOR");

  const nearbyStructures = corridor.structures
    .filter((s) => Math.abs(s.chainage_m - chainageM) <= 1000)
    .slice()
    .sort((a, b) => Math.abs(a.chainage_m - chainageM) - Math.abs(b.chainage_m - chainageM))
    .slice(0, 5);

  const vcurves = corridor.curves_summary.vcurves ?? [];
  const activeVcurve =
    vcurves
      .filter((v) => v.chainage_m !== null && Math.abs(v.chainage_m - chainageM) <= 1500)
      .sort(
        (a, b) =>
          Math.abs((a.chainage_m ?? 0) - chainageM) - Math.abs((b.chainage_m ?? 0) - chainageM)
      )[0] ?? null;

  const activeBypass =
    (corridor.bypasses ?? []).find(
      (b) =>
        b.design_start_m !== null &&
        b.design_end_m !== null &&
        b.design_start_m <= chainageM &&
        chainageM <= b.design_end_m
    ) ?? null;

  const nearbyFindings = corridor.findings.filter((f) => {
    if (f.chainage_m !== null && Math.abs(f.chainage_m - chainageM) <= 1000) return true;
    if (
      f.affected_ranges?.some(([rs, re]) => rs <= chainageM && chainageM <= re)
    ) {
      return true;
    }
    if (f.affected_chainages?.some((ch) => Math.abs(ch - chainageM) <= 500)) {
      return true;
    }
    return false;
  });

  return {
    chainageM,
    activeTcs,
    activeGap,
    lhsService,
    rhsService,
    lhsSlip,
    rhsSlip,
    separators,
    nearbyStructures,
    activeVcurve,
    activeBypass,
    nearbyFindings,
  };
}
