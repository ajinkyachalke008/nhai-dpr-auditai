"use client";

interface BrandMarkProps {
  variant?: "primary" | "compact" | "wordmark" | "loading" | "monochrome";
  size?: number;
  subtitle?: string;
}

export function BrandMark({
  variant = "compact",
  size = 36,
  subtitle = "NHAI Verification Workbench",
}: BrandMarkProps) {
  const isMono = variant === "monochrome";
  const isLoading = variant === "loading";

  const svgSymbol = (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
      className={`shrink-0 ${isLoading ? "dpr-brand-pulse" : ""}`}
    >
      <rect
        x="2"
        y="2"
        width="60"
        height="60"
        rx="14"
        fill={isMono ? "#E2E8F0" : "#0B1B32"}
        stroke={isMono ? "#94A3B8" : "#2864A6"}
        strokeOpacity={isMono ? 0.8 : 0.55}
        strokeWidth="1.5"
      />
      {/* Corner-folded engineering ledger plate */}
      <path
        d="M18 13H39L47 21V50H18V13Z"
        fill={isMono ? "#F8FAFC" : "#142D4F"}
        stroke={isMono ? "#64748B" : "#94A3B8"}
        strokeOpacity={0.55}
        strokeWidth="1.5"
      />
      <path
        d="M39 13V21H47"
        stroke={isMono ? "#64748B" : "#94A3B8"}
        strokeOpacity={0.55}
        strokeWidth="1.5"
      />
      {/* Dual-lane highway alignment motif */}
      <path
        d="M21 43C26 34 32 29 43 25"
        stroke={isMono ? "#475569" : "#2864A6"}
        strokeWidth="3.5"
        strokeLinecap="round"
      />
      <path
        d="M21 43C26 34 32 29 43 25"
        stroke={isMono ? "#CBD5E1" : "#E6A23C"}
        strokeWidth="1.3"
        strokeDasharray="3 3"
        strokeLinecap="round"
      />
      {/* Precision engineering node */}
      <circle cx="22.5" cy="23" r="2.2" fill={isMono ? "#64748B" : "#E6A23C"} />
      {/* Verification crest */}
      <circle
        cx="43"
        cy="43"
        r="9.5"
        fill={isMono ? "#475569" : "#16835D"}
        stroke={isMono ? "#F8FAFC" : "#0B1B32"}
        strokeWidth="2"
      />
      <path
        d="M39 43L41.8 45.8L47.2 40.2"
        stroke="#FFFFFF"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );

  if (variant === "compact" || variant === "loading" || variant === "monochrome") {
    return svgSymbol;
  }

  return (
    <div className="inline-flex items-center gap-2.5">
      {svgSymbol}
      <div className="min-w-0">
        <div className="flex items-baseline gap-1 text-sm font-extrabold tracking-tight">
          <span className={variant === "wordmark" ? "text-[#142D4F]" : "text-white"}>DPR-Audit</span>
          <span className="text-[#E6A23C]">AI</span>
        </div>
        {subtitle && (
          <div
            className={`truncate text-[10px] font-medium tracking-wide ${
              variant === "wordmark" ? "text-[#64748B]" : "text-slate-400"
            }`}
          >
            {subtitle}
          </div>
        )}
      </div>
    </div>
  );
}
