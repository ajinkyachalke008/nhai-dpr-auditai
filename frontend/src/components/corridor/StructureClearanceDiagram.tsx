"use client";

import { formatChainage } from "@/lib/chainage";
import type { CorridorData } from "@/lib/types";

interface StructureClearanceDiagramProps {
  corridor: CorridorData;
  onSelectChainage: (chM: number) => void;
}

export function StructureClearanceDiagram({
  corridor,
  onSelectChainage,
}: StructureClearanceDiagramProps) {
  const specs = corridor.clearance_spec ?? [];
  const specMap = new Map(specs.map((s) => [s.structure_type.toUpperCase(), s]));

  const underpasses = corridor.structures.filter((s) =>
    ["VUP", "LVUP", "SVUP", "PUP"].includes(s.structure_type.toUpperCase())
  );
  const pups = corridor.structures.filter(
    (s) => s.structure_type.toUpperCase() === "PUP"
  );
  const flyovers = corridor.structures.filter((s) =>
    ["FLYOVER", "MAJOR_BRIDGE", "ROB"].includes(s.structure_type.toUpperCase())
  );

  // Representative clearance card per underpass class (sourced from actual structures + spec)
  const classes = ["VUP", "LVUP", "SVUP", "PUP"]
    .map((cls) => {
      const items = underpasses.filter((u) => u.structure_type.toUpperCase() === cls);
      const spec = specMap.get(cls);
      if (items.length === 0 && !spec) return null;
      const sampleClr = items
        .map((i) => Number(i.engineering_details?.clearance_m))
        .find((n) => Number.isFinite(n) && n > 0);
      return {
        cls,
        count: items.length,
        builtClearanceM: sampleClr ?? null,
        minVerticalM: spec?.min_vertical_m ?? null,
        minHorizontalM: spec?.min_horizontal_m ?? null,
        firstChainageM: items[0]?.chainage_m ?? null,
      };
    })
    .filter((x): x is NonNullable<typeof x> => x !== null);

  return (
    <section
      className="grid grid-cols-1 gap-4 lg:grid-cols-12"
      aria-label="Underpass Clearance and Span Audit"
    >
      {/* Left: Clearance Specification Gate vs. Built */}
      <div className="dpr-surface p-5 lg:col-span-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-[#142D4F]">
              Underpass Vertical Clearance Compliance
            </h3>
            <p className="text-xs text-[#64748B]">
              Schedule-B §2.6.2 minimum clearances vs. built underpass dimensions.
            </p>
          </div>
          <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-[#142D4F]">
            {underpasses.length} total underpasses
          </span>
        </div>

        {classes.length === 0 ? (
          <p className="mt-4 text-xs text-[#64748B]">No underpass structures indexed in this bundle.</p>
        ) : (
          <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {classes.map((c) => {
              const missingSpec = c.count > 0 && c.minVerticalM === null;
              const belowSpec =
                c.builtClearanceM !== null &&
                c.minVerticalM !== null &&
                c.builtClearanceM + 1e-6 < c.minVerticalM;
              const barPct = Math.min(100, ((c.builtClearanceM ?? c.minVerticalM ?? 0) / 6.5) * 100);
              return (
                <button
                  key={c.cls}
                  type="button"
                  onClick={() => c.firstChainageM !== null && onSelectChainage(c.firstChainageM)}
                  className={`rounded-md border p-3 text-left transition ${
                    missingSpec || belowSpec
                      ? "border-[#D97706]/50 bg-amber-50/50 hover:border-[#D97706]"
                      : "border-slate-200 bg-[#F8FAFC] hover:border-[#2864A6]"
                  }`}
                >
                  <div className="flex items-center justify-between text-xs font-bold text-[#142D4F]">
                    <span>{c.cls}</span>
                    <span className="font-mono text-[10px] text-[#64748B]">n={c.count}</span>
                  </div>
                  <div className="mt-2 h-16 flex items-end gap-2 rounded bg-white p-1.5 border border-slate-100">
                    <div className="flex-1 flex flex-col items-center justify-end h-full">
                      <div
                        className={`w-5 rounded-t ${
                          missingSpec || belowSpec ? "bg-[#D97706]" : "bg-[#16835D]"
                        }`}
                        style={{ height: `${Math.max(12, barPct)}%` }}
                      />
                    </div>
                  </div>
                  <div className="mt-2 space-y-0.5 text-[11px]">
                    <div className="font-semibold text-[#172B45]">
                      Built: {c.builtClearanceM !== null ? `${c.builtClearanceM.toFixed(2)} m` : "Spec only"}
                    </div>
                    <div className={missingSpec ? "font-bold text-[#B45309]" : "text-[#64748B]"}>
                      {c.minVerticalM !== null
                        ? `Min Spec: ${c.minVerticalM.toFixed(2)} m`
                        : "Unscheduled in §2.6.2"}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Right: PUP Roadway Width Dispersion + Flyover Spans */}
      <div className="dpr-surface p-5 lg:col-span-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-[#142D4F]">
              PUP Roadway Widths &amp; Major Bridge Spans
            </h3>
            <p className="text-xs text-[#64748B]">
              Click any structure bar to jump the SLD cursor to its chainage.
            </p>
          </div>
          {flyovers.length > 0 && (
            <span className="rounded bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-[#2864A6]">
              {flyovers.length} flyover/major span(s)
            </span>
          )}
        </div>

        <div className="mt-3 space-y-2.5">
          {pups.length > 0 && (
            <div className="rounded-md border border-slate-200/80 bg-[#F8FAFC] p-3">
              <div className="mb-2 flex items-center justify-between text-xs font-semibold text-[#142D4F]">
                <span>PUP Widths Across Chainage ({pups.length} units)</span>
                <span className="font-mono text-[11px] text-[#64748B]">
                  {Math.min(...pups.map((p) => Number(p.engineering_details?.width_m) || 999))}m –{" "}
                  {Math.max(...pups.map((p) => Number(p.engineering_details?.width_m) || 0))}m
                </span>
              </div>
              <div className="flex h-16 items-end gap-1.5">
                {pups.map((p) => {
                  const w = Number(p.engineering_details?.width_m) || 0;
                  const pct = Math.min(100, Math.max(15, (w / 32) * 100));
                  return (
                    <button
                      key={p.structure_id}
                      type="button"
                      title={`PUP @ Km ${formatChainage(p.chainage_m)} — Width ${w.toFixed(2)} m`}
                      onClick={() => onSelectChainage(p.chainage_m)}
                      className="group flex flex-1 flex-col items-center justify-end h-full"
                    >
                      <span className="mb-0.5 text-[9px] font-mono text-[#64748B] opacity-0 group-hover:opacity-100">
                        {w ? `${w}m` : ""}
                      </span>
                      <div
                        className="w-full rounded-t bg-[#2864A6]/80 transition group-hover:bg-[#E6A23C]"
                        style={{ height: `${pct}%` }}
                      />
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {flyovers.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {flyovers.map((fl) => {
                const totalLen = fl.engineering_details?.total_len_m;
                const spanArr = fl.engineering_details?.span_arr;
                return (
                  <button
                    key={fl.structure_id}
                    type="button"
                    onClick={() => onSelectChainage(fl.chainage_m)}
                    className="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-left text-xs transition hover:border-[#2864A6]"
                  >
                    <span className="font-mono font-bold text-[#142D4F]">
                      {fl.structure_type} @ {formatChainage(fl.chainage_m)}
                    </span>
                    <span className="ml-2 text-[#64748B]">
                      {spanArr ? String(spanArr) : ""}{" "}
                      {totalLen ? `(${String(totalLen)} m)` : ""}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
