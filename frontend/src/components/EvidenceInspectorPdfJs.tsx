"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { documentFileUrl, evidenceRenderUrl, getStoredToken, inspectEvidence } from "@/lib/api-client";
import type { DocumentItem, EvidenceInspectPayload, FindingItem, SevenPointEvidence } from "@/lib/types";

interface EvidenceInspectorPdfJsProps {
  projectId: string;
  finding: FindingItem;
  documents: DocumentItem[];
}

export function EvidenceInspectorPdfJs({
  projectId,
  finding,
  documents,
}: EvidenceInspectorPdfJsProps) {
  const [evIdx, setEvIdx] = useState(0);
  const [pdfRenderOk, setPdfRenderOk] = useState(false);
  const [renderError, setRenderError] = useState<string | null>(null);
  const [inspectData, setInspectData] = useState<EvidenceInspectPayload | null>(null);
  const [inspectLoading, setInspectLoading] = useState(false);
  const [inspectError, setInspectError] = useState<string | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const evidences = finding.evidence_json || [];
  const ev: SevenPointEvidence | undefined = evidences[evIdx] ?? evidences[0];
  const evDocName = ev?.document_name ?? "";
  const isPdfDoc = evDocName.toLowerCase().endsWith(".pdf");
  const isXlsxDoc = evDocName.toLowerCase().endsWith(".xlsx") || evDocName.toLowerCase().endsWith(".xlsm");
  const isDxfDoc = evDocName.toLowerCase().endsWith(".dxf");

  const matchedDoc = ev
    ? documents.find((d) => d.doc_name === ev.document_name) ??
      documents.find((d) => d.document_id === ev.document_id)
    : undefined;

  useEffect(() => {
    setEvIdx(0);
  }, [finding.finding_id]);

  useEffect(() => {
    let cancelled = false;
    setPdfRenderOk(false);
    setRenderError(null);
    setInspectData(null);
    setInspectError(null);

    async function renderWithPdfJs() {
      if (!ev || !matchedDoc || !matchedDoc.doc_name.toLowerCase().endsWith(".pdf") || !ev.page) {
        return;
      }
      try {
        const pdfjsLib = await import("pdfjs-dist");
        pdfjsLib.GlobalWorkerOptions.workerSrc = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjsLib.version}/pdf.worker.min.mjs`;
        const token = getStoredToken();
        const loadingTask = pdfjsLib.getDocument({
          url: documentFileUrl(projectId, matchedDoc.document_id),
          httpHeaders: token ? { Authorization: `Bearer ${token}` } : undefined,
          rangeChunkSize: 65536,
          disableAutoFetch: true,
        });
        const pdf = await loadingTask.promise;
        if (cancelled) return;
        const page = await pdf.getPage(ev.page);
        if (cancelled || !canvasRef.current) return;
        const viewport = page.getViewport({ scale: 1.25 });
        const canvas = canvasRef.current;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        canvas.height = viewport.height;
        canvas.width = viewport.width;
        await page.render({ canvasContext: ctx, viewport }).promise;

        // Draw bounding-box overlay if PDF coordinates exist
        if (ev.bbox && ev.bbox.length === 4) {
          const [x0, y0, x1, y1] = ev.bbox;
          const rect = viewport.convertToViewportRectangle([x0, y0, x1, y1]);
          const rx = Math.min(rect[0], rect[2]);
          const ry = Math.min(rect[1], rect[3]);
          const rw = Math.abs(rect[2] - rect[0]);
          const rh = Math.abs(rect[3] - rect[1]);
          ctx.fillStyle = "rgba(255, 214, 0, 0.35)";
          ctx.fillRect(rx, ry, rw, rh);
          ctx.strokeStyle = "#C81E1E";
          ctx.lineWidth = 2.5;
          ctx.strokeRect(rx, ry, rw, rh);
        }
        if (!cancelled) setPdfRenderOk(true);
      } catch (err) {
        if (!cancelled) setRenderError(err instanceof Error ? err.message : "PDF.js range render fallback");
      }
    }
    void renderWithPdfJs();

    async function loadStructuredEvidence() {
      if (!ev || (!isXlsxDoc && !isDxfDoc)) return;
      setInspectLoading(true);
      try {
        const res = await inspectEvidence(projectId, finding.finding_id, evIdx);
        if (!cancelled) setInspectData(res);
      } catch (err) {
        if (!cancelled) setInspectError(err instanceof Error ? err.message : "Failed to inspect source artifact");
      } finally {
        if (!cancelled) setInspectLoading(false);
      }
    }
    void loadStructuredEvidence();

    return () => {
      cancelled = true;
    };
  }, [projectId, finding.finding_id, evIdx, matchedDoc, ev, isXlsxDoc, isDxfDoc]);

  const dxfProjection = useMemo(() => {
    const drawing = inspectData?.kind === "dxf" ? inspectData.drawing : null;
    if (!drawing?.bounds) return null;
    const { min_x, min_y, max_x, max_y } = drawing.bounds;
    const spanX = Math.max(1, max_x - min_x);
    const spanY = Math.max(1, max_y - min_y);
    const toSvg = (x: number, y: number): [number, number] => [
      20 + ((x - min_x) / spanX) * 560,
      200 - ((y - min_y) / spanY) * 180,
    ];
    const paths = (drawing.vector_paths ?? []).map((vp) => ({
      layer: vp.layer,
      closed: vp.closed,
      pointsAttr: vp.points.map((p) => toSvg(p[0], p[1]).join(",")).join(" "),
    }));
    const pins = (drawing.detected_structure_pins ?? []).map((pin) => {
      const [sx, sy] = toSvg(pin.x, pin.y);
      const isTarget =
        inspectData?.target_chainage_m != null &&
        pin.chainage_m != null &&
        Math.abs(pin.chainage_m - inspectData.target_chainage_m) <= 250;
      return { ...pin, sx, sy, isTarget };
    });
    return { paths, pins, drawing };
  }, [inspectData]);

  if (!ev) {
    return (
      <div className="dpr-surface p-4 text-sm text-slate-500">
        No source evidence attached to this finding.
      </div>
    );
  }

  return (
    <div className="dpr-surface space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-bold text-[#142D4F]">7-Point Evidence Verifier & Source Viewer</h3>
        {evidences.length > 1 && (
          <div className="flex flex-wrap gap-1.5">
            {evidences.map((item, idx) => (
              <button
                key={`${item.document_name}-${idx}`}
                type="button"
                onClick={() => setEvIdx(idx)}
                className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                  idx === evIdx
                    ? "bg-[#142D4F] text-white"
                    : "border border-slate-200 bg-[#F4F7FB] text-[#64748B] hover:text-[#172B45]"
                }`}
              >
                Ref #{idx + 1}: {item.document_name}
              </button>
            ))}
          </div>
        )}
      </div>

      {evidences.length > 1 && (
        <div className="grid grid-cols-1 gap-2 rounded-lg border border-slate-200 bg-[#F4F7FB] p-3 text-xs sm:grid-cols-2">
          {evidences.slice(0, 2).map((refItem, idx) => (
            <button
              key={`pair-${idx}`}
              type="button"
              onClick={() => setEvIdx(idx)}
              className={`rounded border p-2.5 text-left transition ${
                evIdx === idx ? "border-[#2864A6] bg-white shadow-2xs" : "border-slate-200 bg-white/70"
              }`}
            >
              <div className="font-bold text-[#142D4F]">
                Source #{idx + 1} · {refItem.document_name}
              </div>
              <div className="mt-0.5 font-mono text-[11px] text-[#172B45]">
                Value: {String(refItem.value)} ({refItem.unit}) · {refItem.page ? `Page ${refItem.page}` : refItem.sheet_name ?? "Doc"}
              </div>
            </button>
          ))}
        </div>
      )}

      {/* 7-Point Verification Checklist */}
      <dl className="grid grid-cols-1 gap-2 rounded bg-slate-50 p-3 text-xs sm:grid-cols-2">
        <div>
          <dt className="font-semibold text-slate-500">1. Document</dt>
          <dd className="font-medium text-slate-900">{ev.document_name}</dd>
        </div>
        <div>
          <dt className="font-semibold text-slate-500">2. Page / Sheet</dt>
          <dd className="font-medium text-slate-900">{ev.page ? `Page ${ev.page}` : ev.sheet_name ?? "—"}</dd>
        </div>
        <div>
          <dt className="font-semibold text-slate-500">3. Extracted Value</dt>
          <dd className="font-mono text-slate-900">{String(ev.value)}</dd>
        </div>
        <div>
          <dt className="font-semibold text-slate-500">4. Table / Element Ref</dt>
          <dd className="text-slate-900">{ev.table_or_element_ref}</dd>
        </div>
        <div>
          <dt className="font-semibold text-slate-500">5. Unit</dt>
          <dd className="text-slate-900">{ev.unit}</dd>
        </div>
        <div>
          <dt className="font-semibold text-slate-500">6. Mode & Verifier Gate</dt>
          <dd className={ev.verified ? "font-semibold text-emerald-700" : "font-semibold text-amber-700"}>
            {ev.verification_mode} · {ev.verified ? "Verified" : ev.verification_failure_reason ?? "Manual check"}
          </dd>
        </div>
        <div className="sm:col-span-2">
          <dt className="font-semibold text-slate-500">7. Comparison & Tolerance</dt>
          <dd className="font-mono text-[11px] text-slate-800">
            {JSON.stringify(ev.comparison_pair)} | tol={JSON.stringify(ev.tolerance)}
          </dd>
        </div>
      </dl>

      <pre className="overflow-x-auto rounded border border-slate-200 bg-slate-950 p-2.5 text-xs text-slate-100">
        {ev.quote}
      </pre>

      {ev.page && matchedDoc && isPdfDoc ? (
        <div className="space-y-2">
          <canvas ref={canvasRef} className={pdfRenderOk ? "w-full rounded border border-slate-300" : "hidden"} />
          {!pdfRenderOk && (
            <div className="space-y-2">
              {renderError && <p className="text-xs text-slate-500">Server PNG view ({renderError})</p>}
              <img
                src={evidenceRenderUrl(projectId, finding.finding_id, evIdx, "page")}
                alt={`Evidence page ${ev.page}`}
                className="w-full rounded border border-slate-300"
              />
            </div>
          )}
        </div>
      ) : isXlsxDoc ? (
        <div className="space-y-2 rounded-lg border border-slate-200 bg-white p-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-[#142D4F]">
              XLSX Workbook Evidence Inspector · {inspectData?.sheet_name ?? ev.sheet_name ?? "Sheet"}
            </span>
            {inspectData?.target_row != null && (
              <span className="rounded bg-amber-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-amber-900">
                Highlighted Row #{inspectData.target_row}
              </span>
            )}
          </div>
          {inspectLoading && <p className="text-xs text-slate-500">Loading workbook slice from Vault...</p>}
          {inspectError && <p className="text-xs text-amber-700">Workbook preview unavailable ({inspectError}).</p>}
          {inspectData?.kind === "xlsx" && inspectData.rows && inspectData.rows.length > 0 && (
            <div className="max-h-72 overflow-auto rounded border border-slate-200">
              <table className="min-w-full border-collapse text-xs">
                <tbody>
                  {inspectData.rows.map((r) => {
                    const isTarget = inspectData.target_row != null && r.row_num === inspectData.target_row;
                    return (
                      <tr
                        key={r.row_num}
                        className={
                          isTarget
                            ? "bg-amber-100/90 font-semibold text-slate-950"
                            : r.is_header
                            ? "bg-slate-100 font-semibold text-slate-800"
                            : "border-t border-slate-100 text-slate-700"
                        }
                      >
                        <td className="border-r border-slate-200 px-2 py-1 font-mono text-[11px] text-slate-500">
                          {r.row_num}
                        </td>
                        {r.cells.map((cell, cIdx) => (
                          <td key={cIdx} className="max-w-[220px] truncate border-r border-slate-100 px-2 py-1">
                            {cell}
                          </td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : isDxfDoc ? (
        <div className="space-y-2 rounded-lg border border-slate-200 bg-white p-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-[#142D4F]">
              DXF CAD Drawing Evidence Inspector · {inspectData?.document_name ?? ev.document_name}
            </span>
            {dxfProjection && (
              <span className="font-mono text-[11px] text-slate-600">
                {dxfProjection.drawing.entity_count} entities · {dxfProjection.pins.length} structure callout(s)
              </span>
            )}
          </div>
          {inspectLoading && <p className="text-xs text-slate-500">Loading CAD vector geometry from Vault...</p>}
          {inspectError && <p className="text-xs text-amber-700">DXF preview unavailable ({inspectError}).</p>}
          {dxfProjection && (
            <svg
              viewBox="0 0 600 220"
              className="h-56 w-full rounded border border-slate-800 bg-slate-950"
              role="img"
              aria-label="DXF CAD evidence vector canvas"
            >
              {dxfProjection.paths.map((p, i) =>
                p.closed ? (
                  <polygon key={i} points={p.pointsAttr} fill="none" stroke="#38BDF8" strokeWidth={1.2} />
                ) : (
                  <polyline key={i} points={p.pointsAttr} fill="none" stroke="#38BDF8" strokeWidth={1.2} />
                )
              )}
              {dxfProjection.pins.map((pin, idx) => (
                <g key={idx}>
                  <circle
                    cx={pin.sx}
                    cy={pin.sy}
                    r={pin.isTarget ? 6 : 4}
                    fill={pin.isTarget ? "#F59E0B" : "#10B981"}
                    stroke="#FFFFFF"
                    strokeWidth={1}
                  />
                  <text
                    x={pin.sx + 7}
                    y={pin.sy + 3}
                    fontSize={9}
                    fill={pin.isTarget ? "#FDE68A" : "#E2E8F0"}
                  >
                    {pin.text.slice(0, 26)}
                  </text>
                </g>
              ))}
            </svg>
          )}
        </div>
      ) : (
        <p className="text-xs text-slate-500">Tabular / auxiliary evidence reference — verified directly from extracted dataset.</p>
      )}
    </div>
  );
}
