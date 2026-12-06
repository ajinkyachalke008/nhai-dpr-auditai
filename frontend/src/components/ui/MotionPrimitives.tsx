"use client";

import { useEffect, useState } from "react";
import { IconAlertTriangle, IconCheckCircle } from "./Icons";

export function AnimatedNumber({
  value,
  durationMs = 220,
}: {
  value: number;
  durationMs?: number;
}) {
  const [display, setDisplay] = useState<number>(value);

  useEffect(() => {
    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      setDisplay(value);
      return;
    }
    const startVal = display;
    const diff = value - startVal;
    if (diff === 0) return;
    let rafId = 0;
    const t0 = performance.now();
    const tick = (now: number) => {
      const p = Math.min(1, (now - t0) / durationMs);
      const eased = 1 - Math.pow(1 - p, 3);
      setDisplay(Math.round(startVal + diff * eased));
      if (p < 1) {
        rafId = requestAnimationFrame(tick);
      }
    };
    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value, durationMs]);

  return <span className="tabular-nums">{display.toLocaleString("en-IN")}</span>;
}

const SEV_CONFIG: Record<string, { cls: string; mark: string }> = {
  Critical: {
    cls: "border-[#DC3545]/30 bg-red-50 text-[#DC3545]",
    mark: "!",
  },
  Major: {
    cls: "border-[#D97706]/30 bg-amber-50 text-[#B45309]",
    mark: "▲",
  },
  Minor: {
    cls: "border-[#2563EB]/30 bg-blue-50 text-[#1D4ED8]",
    mark: "●",
  },
  Advisory: {
    cls: "border-slate-300 bg-slate-100 text-[#64748B]",
    mark: "i",
  },
};

export function SeverityBadge({ severity }: { severity: string }) {
  const cfg = SEV_CONFIG[severity] ?? SEV_CONFIG.Advisory;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide ${cfg.cls}`}
    >
      <span aria-hidden="true" className="text-[10px]">
        {cfg.mark}
      </span>
      {severity}
    </span>
  );
}

const STATUS_STYLE: Record<string, string> = {
  "Evidence verified": "border-[#16835D]/30 bg-emerald-50 text-[#16835D]",
  Accepted: "border-[#16835D]/40 bg-emerald-100/80 text-[#116648]",
  Rejected: "border-slate-300 bg-slate-100 text-slate-700 line-through",
  "Needs manual verification": "border-[#D97706]/30 bg-amber-50 text-[#B45309]",
  "Not verifiable": "border-slate-300 bg-slate-100 text-[#64748B]",
  "Potential discrepancy": "border-[#2864A6]/30 bg-blue-50 text-[#2864A6]",
};

export function StatusBadge({ status }: { status: string }) {
  const cls = STATUS_STYLE[status] ?? "border-slate-200 bg-slate-50 text-slate-700";
  const isPositive = status === "Evidence verified" || status === "Accepted";
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-semibold ${cls}`}
    >
      {isPositive ? (
        <IconCheckCircle className="h-3 w-3" />
      ) : (
        <IconAlertTriangle className="h-3 w-3 opacity-80" />
      )}
      {status}
    </span>
  );
}
