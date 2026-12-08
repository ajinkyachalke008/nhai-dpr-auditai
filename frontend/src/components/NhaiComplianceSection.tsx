"use client";

import { useState } from "react";
import { IconChevronRight, IconDownload, IconShieldCheck } from "@/components/ui/Icons";
import { complianceReportUrl, getStoredToken } from "@/lib/api-client";
import type {
  NhaiComplianceAudit,
  NhaiComplianceCharacteristic,
  NhaiComplianceDemoRequirement,
  NhaiComplianceRequirement,
} from "@/lib/types";

interface NhaiComplianceSectionProps {
  audit: NhaiComplianceAudit;
}

function StatusPill({ status, primary }: { status: string; primary: "YES" | "NO" }) {
  const isYes = primary === "YES";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-bold tracking-wide ${
        isYes
          ? "border-[#16835D]/30 bg-emerald-50 text-[#16835D]"
          : "border-[#DC3545]/35 bg-rose-50 text-[#B91C1C]"
      }`}
    >
      {status}
    </span>
  );
}

function SubStatusBadge({ status }: { status: string }) {
  const isYes = status.startsWith("YES");
  const isNotImpl = status.includes("NOT IMPLEMENTED") || status.includes("NOT VERIFIED");
  return (
    <span
      className={`inline-block rounded border px-2 py-0.5 text-[10px] font-bold ${
        isYes
          ? "border-[#16835D]/30 bg-emerald-50 text-[#16835D]"
          : isNotImpl
            ? "border-[#DC3545]/35 bg-rose-50 text-[#B91C1C]"
            : "border-amber-300 bg-amber-50 text-[#B45309]"
      }`}
    >
      {status}
    </span>
  );
}

export function NhaiComplianceSection({ audit }: NhaiComplianceSectionProps) {
  const [selectedReqId, setSelectedReqId] = useState<string>(audit.requirements[0]?.id ?? "REQ-1");
  const [selectedCharId, setSelectedCharId] = useState<string | null>(null);
  const [selectedDemoId, setSelectedDemoId] = useState<string | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  const activeReq: NhaiComplianceRequirement | undefined = audit.requirements.find(
    (r) => r.id === selectedReqId
  );

  async function handleExport(fmt: "md" | "json") {
    setExportError(null);
    try {
      const token = getStoredToken();
      const res = await fetch(complianceReportUrl(fmt), {
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        credentials: "include",
      });
      if (!res.ok) {
        throw new Error(`Export failed (HTTP ${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `NHAI_Compliance_Audit_Report.${fmt}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Failed to download compliance report");
    }
  }

  return (
    <div className="dpr-enter space-y-6">
      {/* Header Banner */}
      <section className="rounded-xl border border-[#142D4F]/20 bg-[#0B1B32] p-5 text-white shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-1.5">
            <div className="inline-flex items-center gap-1.5 rounded border border-white/15 bg-white/10 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#E6A23C]">
              <IconShieldCheck className="h-3 w-3" />
              Evidence-Based Technical Compliance Audit
            </div>
            <h2 className="text-lg font-extrabold tracking-tight">
              NHAI Problem Statement Compliance
            </h2>
            <p className="text-xs leading-relaxed text-slate-300">
              {audit.disclaimer}
            </p>
            <p className="text-[11px] text-slate-400">
              Team: <span className="font-semibold text-white">{audit.team}</span> · Verified on{" "}
              <span className="font-mono text-white">{audit.verification_date}</span>
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void handleExport("md")}
              className="inline-flex items-center gap-1.5 rounded-md border border-white/25 bg-white/10 px-3 py-1.5 text-xs font-bold text-white transition hover:bg-white/20"
            >
              <IconDownload className="h-3.5 w-3.5 text-[#E6A23C]" />
              Export Audit Report (.md)
            </button>
            <button
              type="button"
              onClick={() => void handleExport("json")}
              className="inline-flex items-center gap-1.5 rounded-md border border-white/25 bg-white/10 px-3 py-1.5 text-xs font-bold text-white transition hover:bg-white/20"
            >
              <IconDownload className="h-3.5 w-3.5 text-[#E6A23C]" />
              Export Audit Report (.json)
            </button>
          </div>
        </div>

        {exportError && (
          <p role="alert" className="mt-2 text-xs font-semibold text-rose-300">
            {exportError}
          </p>
        )}

        {/* Honest Summary Strip */}
        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
          <div className="rounded-lg border border-white/15 bg-white/5 p-3">
            <div className="text-[10px] font-semibold uppercase text-slate-300">Total Requirements</div>
            <div className="mt-1 text-xl font-extrabold text-white">
              {audit.summary.total_requirements}
            </div>
          </div>
          <div className="rounded-lg border border-emerald-400/30 bg-emerald-950/40 p-3">
            <div className="text-[10px] font-semibold uppercase text-emerald-200">YES (Verified)</div>
            <div className="mt-1 text-xl font-extrabold text-emerald-300">
              {audit.summary.yes_count}
            </div>
          </div>
          <div className="rounded-lg border border-rose-400/30 bg-rose-950/40 p-3">
            <div className="text-[10px] font-semibold uppercase text-rose-200">NO Count</div>
            <div className="mt-1 text-xl font-extrabold text-rose-300">
              {audit.summary.no_count}
            </div>
          </div>
          <div className="rounded-lg border border-amber-400/30 bg-amber-950/40 p-3">
            <div className="text-[10px] font-semibold uppercase text-amber-200">Partially Implemented</div>
            <div className="mt-1 text-xl font-extrabold text-[#E6A23C]">
              {audit.summary.partially_implemented_count}
            </div>
          </div>
          <div className="rounded-lg border border-white/15 bg-white/5 p-3">
            <div className="text-[10px] font-semibold uppercase text-slate-300">Not Verified</div>
            <div className="mt-1 text-xl font-extrabold text-white">
              {audit.summary.not_verified_count}
            </div>
          </div>
        </div>
      </section>

      {/* 5 Official NHAI Requirements Table + Click-to-Inspect Detail */}
      <section className="dpr-surface p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-[#142D4F]">
              Official NHAI Innovation Hackathon 8.0 Requirements (5)
            </h3>
            <p className="text-xs text-[#64748B]">
              Click any requirement row to inspect sub-requirements, source references, test evidence, and gaps.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 uppercase text-[#64748B]">
                <th className="py-2.5 pr-3">Official NHAI Requirement</th>
                <th className="py-2.5 pr-3">Status</th>
                <th className="py-2.5 text-right">Evidence</th>
              </tr>
            </thead>
            <tbody>
              {audit.requirements.map((req) => {
                const isSelected = req.id === selectedReqId;
                return (
                  <tr
                    key={req.id}
                    onClick={() => setSelectedReqId(req.id)}
                    className={`cursor-pointer border-b border-slate-100 transition ${
                      isSelected ? "bg-blue-50/70" : "hover:bg-slate-50"
                    }`}
                  >
                    <td className="py-3 pr-3">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[11px] font-bold text-[#2864A6]">{req.id}</span>
                        <span className="font-semibold text-[#142D4F]">{req.title}</span>
                      </div>
                    </td>
                    <td className="py-3 pr-3">
                      <StatusPill status={req.display_status} primary={req.primary_status} />
                    </td>
                    <td className="py-3 text-right">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedReqId(req.id);
                        }}
                        className={`inline-flex items-center gap-1 rounded px-2.5 py-1 text-xs font-semibold transition ${
                          isSelected
                            ? "bg-[#142D4F] text-white"
                            : "border border-slate-300 bg-white text-[#142D4F] hover:bg-slate-100"
                        }`}
                      >
                        View verification
                        <IconChevronRight className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Detailed 9-Point Verification View */}
        {activeReq && (
          <div
            aria-label={`Verification details for ${activeReq.title}`}
            className="mt-5 space-y-4 rounded-lg border border-[#2864A6]/30 bg-[#F4F7FB] p-5"
          >
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-3">
              <div>
                <div className="text-[11px] font-bold uppercase tracking-wider text-[#2864A6]">
                  {activeReq.id} · Requirement Verification Record
                </div>
                <h4 className="mt-0.5 text-base font-extrabold text-[#142D4F]">{activeReq.title}</h4>
              </div>
              <div className="flex flex-col items-end gap-1">
                <StatusPill status={activeReq.display_status} primary={activeReq.primary_status} />
                <span className="text-[11px] text-[#64748B]">
                  Last verified: <span className="font-mono font-semibold">{activeReq.last_verification_date}</span>
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <div className="rounded border border-slate-200 bg-white p-3.5">
                <div className="text-[11px] font-bold uppercase text-[#64748B]">
                  1. Official NHAI Requirement
                </div>
                <p className="mt-1 text-xs leading-relaxed text-[#172B45]">
                  {activeReq.official_requirement}
                </p>
              </div>
              <div className="rounded border border-slate-200 bg-white p-3.5">
                <div className="text-[11px] font-bold uppercase text-[#64748B]">
                  4. Implementation Description
                </div>
                <p className="mt-1 text-xs leading-relaxed text-[#172B45]">
                  {activeReq.implementation_description}
                </p>
              </div>
            </div>

            {(activeReq.supported_formats || activeReq.unsupported_formats) && (
              <div className="grid grid-cols-1 gap-3 rounded border border-slate-200 bg-white p-3.5 text-xs sm:grid-cols-2">
                <div>
                  <span className="font-bold text-[#16835D]">Supported Formats: </span>
                  <span className="font-mono text-[#172B45]">
                    {(activeReq.supported_formats ?? []).join(", ")}
                  </span>
                </div>
                <div>
                  <span className="font-bold text-[#B91C1C]">Unsupported Formats: </span>
                  <span className="font-mono text-[#172B45]">
                    {(activeReq.unsupported_formats ?? []).join(", ")}
                  </span>
                </div>
              </div>
            )}

            {/* 2. Specific Sub-Requirements */}
            <div className="rounded border border-slate-200 bg-white p-4">
              <div className="mb-2.5 text-[11px] font-bold uppercase text-[#64748B]">
                2. Specific Sub-Requirements ({activeReq.sub_requirements.length})
              </div>
              <div className="space-y-2.5">
                {activeReq.sub_requirements.map((sr) => (
                  <div
                    key={sr.name}
                    className="rounded border border-slate-100 bg-slate-50/70 p-3 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-bold text-[#142D4F]">{sr.name}</span>
                      <SubStatusBadge status={sr.status} />
                    </div>
                    <p className="mt-1.5 leading-relaxed text-[#172B45]">{sr.detail}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* 5 & 6: Source References & Test Evidence */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <div className="rounded border border-slate-200 bg-white p-3.5">
                <div className="mb-2 text-[11px] font-bold uppercase text-[#64748B]">
                  5. Actual Source Code References
                </div>
                <ul className="space-y-1 text-xs text-[#172B45]">
                  {activeReq.source_references.map((src) => (
                    <li key={src} className="font-mono text-[11px]">
                      • {src}
                    </li>
                  ))}
                </ul>
              </div>
              <div className="rounded border border-slate-200 bg-white p-3.5">
                <div className="mb-2 text-[11px] font-bold uppercase text-[#64748B]">
                  6. Test Evidence
                </div>
                <ul className="space-y-1.5 text-xs text-[#172B45]">
                  {activeReq.test_evidence.map((te) => (
                    <li key={te}>• {te}</li>
                  ))}
                </ul>
              </div>
            </div>

            {/* 8 & 9: Known Limitations & Missing Functionality */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <div className="rounded border border-amber-200 bg-amber-50/50 p-3.5">
                <div className="mb-1.5 text-[11px] font-bold uppercase text-[#B45309]">
                  8. Known Limitations
                </div>
                {activeReq.known_limitations.length === 0 ? (
                  <p className="text-xs text-[#64748B]">None recorded.</p>
                ) : (
                  <ul className="space-y-1 text-xs text-[#172B45]">
                    {activeReq.known_limitations.map((lim) => (
                      <li key={lim}>• {lim}</li>
                    ))}
                  </ul>
                )}
              </div>
              <div className="rounded border border-rose-200 bg-rose-50/50 p-3.5">
                <div className="mb-1.5 text-[11px] font-bold uppercase text-[#B91C1C]">
                  9. Missing Functionality
                </div>
                {activeReq.missing_functionality.length === 0 ? (
                  <p className="text-xs text-[#16835D] font-medium">
                    No missing functionality for this requirement.
                  </p>
                ) : (
                  <ul className="space-y-1 text-xs text-[#172B45]">
                    {activeReq.missing_functionality.map((mf) => (
                      <li key={mf}>• {mf}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </div>
        )}
      </section>

      {/* Four Mandatory Solution Characteristics */}
      <section className="dpr-surface p-5">
        <h3 className="text-sm font-bold text-[#142D4F]">
          Four Mandatory NHAI Solution Characteristics
        </h3>
        <p className="mb-3 text-xs text-[#64748B]">
          Click a characteristic to inspect source-code verification, limitations, and missing controls.
        </p>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {audit.characteristics.map((ch: NhaiComplianceCharacteristic) => {
            const expanded = selectedCharId === ch.id;
            return (
              <div
                key={ch.id}
                onClick={() => setSelectedCharId(expanded ? null : ch.id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    setSelectedCharId(expanded ? null : ch.id);
                  }
                }}
                className={`cursor-pointer rounded-lg border p-4 text-left transition ${
                  expanded ? "border-[#2864A6] bg-[#F4F7FB]" : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-bold text-[#142D4F]">{ch.title}</span>
                  <StatusPill status={ch.display_status} primary={ch.primary_status} />
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[#172B45]">{ch.summary}</p>
                {expanded && (
                  <div className="mt-3 space-y-2 border-t border-slate-200 pt-2.5 text-[11px]">
                    <div>
                      <span className="font-bold text-[#64748B]">Sources: </span>
                      <span className="font-mono text-[#172B45]">{ch.source_references.join(" · ")}</span>
                    </div>
                    <div>
                      <span className="font-bold text-[#64748B]">Tests: </span>
                      <span className="text-[#172B45]">{ch.test_evidence.join(" · ")}</span>
                    </div>
                    {ch.known_limitations.length > 0 && (
                      <div className="text-[#B45309]">
                        <span className="font-bold">Limitations: </span>
                        {ch.known_limitations.join(" ")}
                      </div>
                    )}
                    {ch.missing_functionality.length > 0 && (
                      <div className="text-[#B91C1C]">
                        <span className="font-bold">Missing: </span>
                        {ch.missing_functionality.join(" ")}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* Mandatory Hackathon Prototype Demonstration Requirements */}
      <section className="dpr-surface p-5">
        <h3 className="text-sm font-bold text-[#142D4F]">
          Mandatory Hackathon Prototype Demonstration Requirements
        </h3>
        <p className="mb-3 text-xs text-[#64748B]">
          Assessment of live upload, extraction, cross-document comparison, and evidence-backed demonstration reliability.
        </p>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {audit.demo_requirements.map((dm: NhaiComplianceDemoRequirement) => {
            const expanded = selectedDemoId === dm.id;
            return (
              <div
                key={dm.id}
                onClick={() => setSelectedDemoId(expanded ? null : dm.id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    setSelectedDemoId(expanded ? null : dm.id);
                  }
                }}
                className={`cursor-pointer rounded-lg border p-4 transition ${
                  expanded ? "border-[#2864A6] bg-[#F4F7FB]" : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-bold text-[#142D4F]">{dm.title}</span>
                  <StatusPill status={dm.display_status} primary={dm.primary_status} />
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[#172B45]">{dm.summary}</p>
                <ul className="mt-2.5 space-y-1 text-xs text-[#172B45]">
                  {dm.verified_capabilities.map((cap) => (
                    <li key={cap}>✓ {cap}</li>
                  ))}
                </ul>
                {dm.limitations.length > 0 && (
                  <div className="mt-2.5 rounded border border-amber-200 bg-amber-50 p-2.5 text-[11px] text-[#B45309]">
                    <span className="font-bold">Caveat / Gap: </span>
                    {dm.limitations.join(" ")}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* Prioritised Remediation Roadmap */}
      <section className="dpr-surface p-5">
        <h3 className="mb-3 text-sm font-bold text-[#142D4F]">
          Prioritised Gaps &amp; Recommended Fixes
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 uppercase text-[#64748B]">
                <th className="py-2 pr-3">Priority</th>
                <th className="py-2 pr-3">Recommended Fix</th>
                <th className="py-2">Technical Action</th>
              </tr>
            </thead>
            <tbody>
              {audit.recommended_fixes.map((fx) => (
                <tr key={fx.item} className="border-b border-slate-100">
                  <td className="py-2.5 pr-3 align-top">
                    <span
                      className={`inline-block rounded px-2 py-0.5 text-[10px] font-bold ${
                        fx.priority.startsWith("Critical")
                          ? "bg-rose-100 text-[#B91C1C]"
                          : fx.priority.startsWith("High")
                            ? "bg-amber-100 text-[#B45309]"
                            : "bg-slate-100 text-[#142D4F]"
                      }`}
                    >
                      {fx.priority}
                    </span>
                  </td>
                  <td className="py-2.5 pr-3 align-top font-semibold text-[#142D4F]">{fx.item}</td>
                  <td className="py-2.5 align-top text-[#172B45]">{fx.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
