"use client";

import { useEffect, useRef, useState } from "react";
import { documentFileUrl, evidenceRenderUrl, getStoredToken } from "@/lib/api-client";
import type { DocumentItem, FindingItem, SevenPointEvidence } from "@/lib/types";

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
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const evidences = finding.evidence_json || [];
  const ev: SevenPointEvidence | undefined = evidences[evIdx] ?? evidences[0];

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
    return () => {
      cancelled = true;
    };
  }, [projectId, matchedDoc, ev]);

  if (!ev) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-500">
        No source evidence attached to this finding.
      </div>
    );
  }

  return (
    <div className="space-y-4 rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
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

      {ev.page && matchedDoc && matchedDoc.doc_name.toLowerCase().endsWith(".pdf") ? (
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
      ) : (
        <p className="text-xs text-slate-500">Spreadsheet / tabular reference — verified directly from workbook row.</p>
      )}
    </div>
  );
}
