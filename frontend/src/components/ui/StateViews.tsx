"use client";

import { BrandMark } from "./BrandMark";
import { IconAlertTriangle } from "./Icons";

export function DprLoadingState({
  label = "Loading verification workspace...",
  detail,
}: {
  label?: string;
  detail?: string;
}) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="dpr-surface dpr-enter flex flex-col items-center justify-center gap-3 p-10 text-center"
    >
      <BrandMark variant="loading" size={44} />
      <div>
        <div className="text-sm font-bold text-[#142D4F]">{label}</div>
        {detail && <div className="mt-1 text-xs text-[#64748B]">{detail}</div>}
      </div>
    </div>
  );
}

export function DprEmptyState({
  title,
  description,
  actionLabel,
  onAction,
}: {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <div className="dpr-surface dpr-enter flex flex-col items-center justify-center gap-3 p-10 text-center">
      <BrandMark variant="monochrome" size={42} />
      <div className="max-w-md space-y-1">
        <div className="text-sm font-bold text-[#142D4F]">{title}</div>
        <p className="text-xs leading-relaxed text-[#64748B]">{description}</p>
      </div>
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="dpr-primary-cta mt-1 rounded-lg px-4 py-2 text-xs font-bold"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}

export function DprErrorBanner({
  title = "Operation could not be completed",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="dpr-enter flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#DC3545]/30 bg-red-50/90 p-4 text-xs text-[#DC3545]"
    >
      <div className="flex items-start gap-2.5">
        <IconAlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
        <div>
          <div className="font-bold">{title}</div>
          <div className="mt-0.5 text-[#172B45]">{message}</div>
        </div>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-md border border-[#DC3545]/40 bg-white px-3 py-1.5 font-semibold text-[#DC3545] transition hover:bg-red-50"
        >
          Retry
        </button>
      )}
    </div>
  );
}
