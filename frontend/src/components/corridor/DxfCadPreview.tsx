"use client";

import { useMemo, useState } from "react";
import { formatChainage } from "@/lib/chainage";
import type { CorridorData, DxfAnnotationPin } from "@/lib/types";

interface DxfCadPreviewProps {
  corridor: CorridorData;
  onSelectChainage: (chM: number) => void;
}

const ACI_HEX: Record<number, string> = {
  1: "#F87171",
  2: "#FACC15",
  3: "#4ADE80",
  4: "#22D3EE",
  5: "#60A5FA",
  6: "#E879F9",
  7: "#E2E8F0",
};

export function DxfCadPreview({ corridor, onSelectChainage }: DxfCadPreviewProps) {
  const drawings = corridor.dxf_drawings ?? [];
  const [drawingIdx, setDrawingIdx] = useState(0);
  const [hiddenLayers, setHiddenLayers] = useState<Record<string, boolean>>({});
  const [selectedPin, setSelectedPin] = useState<DxfAnnotationPin | null>(null);

  const activeDrawing = drawings[drawingIdx] ?? drawings[0] ?? null;

  const projection = useMemo(() => {
    if (!activeDrawing?.bounds) return null;
    const { min_x, min_y, max_x, max_y } = activeDrawing.bounds;
    const spanX = Math.max(1, max_x - min_x);
    const spanY = Math.max(1, max_y - min_y);
    const toSvg = (x: number, y: number): [number, number] => [
      24 + ((x - min_x) / spanX) * 592,
      236 - ((y - min_y) / spanY) * 212,
    ];

    const layerColorMap = new Map(
      activeDrawing.layers.map((l) => [l.name, ACI_HEX[l.color] ?? "#38BDF8"])
    );

    const paths = activeDrawing.vector_paths
      .filter((vp) => !hiddenLayers[vp.layer])
      .map((vp) => ({
        layer: vp.layer,
        closed: vp.closed,
        color: layerColorMap.get(vp.layer) ?? "#38BDF8",
        pointsAttr: vp.points.map((p) => toSvg(p[0], p[1]).join(",")).join(" "),
      }));

    const pins = activeDrawing.detected_structure_pins
      .filter((pin) => !hiddenLayers[pin.layer])
      .map((pin) => {
        const [sx, sy] = toSvg(pin.x, pin.y);
        return { ...pin, sx, sy };
      });

    return { paths, pins };
  }, [activeDrawing, hiddenLayers]);

  if (!activeDrawing) return null;

  return (
    <section className="dpr-surface p-5" aria-label="DXF CAD Drawing Vector Viewer">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold text-[#142D4F]">
            Uploaded CAD Drawing (.dxf) Geometry &amp; Structure Callouts
          </h3>
          <p className="text-xs text-[#64748B]">
            {activeDrawing.filename} · {activeDrawing.entity_count} entity(s) ·{" "}
            {activeDrawing.layers.length} layer(s) · {activeDrawing.detected_chainages_m.length} CAD chainage callout(s)
          </p>
        </div>
        {drawings.length > 1 && (
          <div className="flex flex-wrap gap-1.5 text-xs">
            {drawings.map((d, idx) => (
              <button
                key={d.filename}
                type="button"
                onClick={() => setDrawingIdx(idx)}
                className={`rounded px-2.5 py-1 font-semibold ${
                  idx === drawingIdx
                    ? "bg-[#142D4F] text-white"
                    : "border border-slate-300 bg-white text-[#172B45]"
                }`}
              >
                {d.filename}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Layer toggles */}
      {activeDrawing.layers.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5 text-[11px]">
          {activeDrawing.layers.map((ly) => {
            const isHidden = !!hiddenLayers[ly.name];
            return (
              <button
                key={ly.name}
                type="button"
                onClick={() =>
                  setHiddenLayers((prev) => ({ ...prev, [ly.name]: !prev[ly.name] }))
                }
                className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono transition ${
                  isHidden
                    ? "border-slate-200 bg-slate-100 text-slate-400 line-through"
                    : "border-slate-300 bg-[#F8FAFC] text-[#142D4F]"
                }`}
              >
                <span
                  className="inline-block h-2 w-2 rounded-sm"
                  style={{ backgroundColor: ACI_HEX[ly.color] ?? "#38BDF8" }}
                />
                {ly.name} ({ly.entity_count})
              </button>
            );
          })}
        </div>
      )}

      {projection ? (
        <div className="mt-3 rounded-md border border-slate-200 bg-slate-950 p-3">
          <svg
            role="img"
            aria-label={`CAD vector geometry for ${activeDrawing.filename}`}
            viewBox="0 0 640 260"
            className="h-64 w-full"
          >
            {projection.paths.map((p, idx) =>
              p.closed ? (
                <polygon
                  key={`dxf-p-${idx}`}
                  fill="none"
                  stroke={p.color}
                  strokeWidth={1.6}
                  points={p.pointsAttr}
                />
              ) : (
                <polyline
                  key={`dxf-p-${idx}`}
                  fill="none"
                  stroke={p.color}
                  strokeWidth={1.6}
                  points={p.pointsAttr}
                />
              )
            )}
            {projection.pins.map((pin, idx) => (
              <g
                key={`dxf-pin-${idx}`}
                className="cursor-pointer"
                onClick={() => {
                  setSelectedPin(pin);
                  if (pin.chainage_m !== null) onSelectChainage(pin.chainage_m);
                }}
              >
                <rect
                  x={pin.sx - 4}
                  y={pin.sy - 4}
                  width={8}
                  height={8}
                  rx={1.5}
                  fill="#E6A23C"
                  stroke="#0B1B32"
                  strokeWidth={1}
                />
                <text x={pin.sx + 7} y={pin.sy + 3} fontSize={8.5} fill="#F8FAFC">
                  {pin.text}
                </text>
              </g>
            ))}
          </svg>
        </div>
      ) : (
        <p className="mt-3 text-xs text-[#64748B]">
          No vector coordinate bounds found in {activeDrawing.filename}.
        </p>
      )}

      {selectedPin && (
        <div className="mt-3 rounded border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-[#172B45]">
          <span className="font-mono font-bold text-[#142D4F]">Layer {selectedPin.layer}:</span>{" "}
          {selectedPin.text}
          {selectedPin.structure_hint && ` · Hint: ${selectedPin.structure_hint}`}
          {selectedPin.chainage_m !== null && ` · Chainage: ${formatChainage(selectedPin.chainage_m)}`}
        </div>
      )}
    </section>
  );
}
