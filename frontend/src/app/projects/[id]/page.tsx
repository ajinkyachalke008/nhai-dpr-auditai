"use client";

import Link from "next/link";
import { use, useEffect, useState } from "react";
import { AppNav } from "@/components/AppNav";
import { getProjectDashboard, listFindings } from "@/lib/api-client";
import type { FindingItem, ProjectDashboard } from "@/lib/types";

function fmtKm(metres: number | null | undefined): string {
  if (metres === null || metres === undefined) return "N/A";
  const m = Math.round(metres);
  return `${Math.floor(m / 1000)}+${String(m % 1000).padStart(3, "0")}`;
}

function fmtInr(val: number | null | undefined): string {
  if (val === null || val === undefined) return "N/A";
  return `Rs ${val.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

export default function ProjectDashboardPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [dash, setDash] = useState<ProjectDashboard | null>(null);
  const [findings, setFindings] = useState<FindingItem[]>([]);
  const [tab, setTab] = useState<"observations" | "coverage" | "compared">("observations");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void Promise.all([getProjectDashboard(id), listFindings(id)])
      .then(([d, f]) => {
        setDash(d);
        setFindings(f);
      })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "Failed to load dashboard"));
  }, [id]);

  const cmp = dash?.compared_summary ?? {};
  const sevs = dash?.severity_counts ?? {};

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={id} projectCode={dash?.project.code} />
      <main className="mx-auto max-w-7xl space-y-6 p-6">
        {error && (
          <div className="rounded border border-red-200 bg-red-50 p-4 text-xs text-red-700">{error}</div>
        )}
        {!error && !dash && (
          <div className="rounded border border-slate-200 bg-white p-6 text-xs text-slate-500">
            Loading project overview dashboard...
          </div>
        )}

        {dash && (
          <>
            <section className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-lg font-extrabold text-[#1F3864]">
                    {dash.project.code} — {dash.project.name}
                  </h1>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                    {dash.project.project_type}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  Design Extent: <span className="font-mono font-semibold">{fmtKm(dash.project.design_start_m)}</span> to{" "}
                  <span className="font-mono font-semibold">{fmtKm(dash.project.design_end_m)}</span> ·{" "}
                  Documents: <span className="font-semibold">{dash.documents_count}</span> · Pages Indexed:{" "}
                  <span className="font-semibold">{dash.pages_indexed}</span>
                </p>
              </div>
              <div className="flex flex-wrap gap-2 text-xs font-semibold">
                <Link
                  href={`/projects/${id}/review`}
                  className="rounded bg-[#1F3864] px-3 py-1.5 text-white hover:bg-[#162848]"
                >
                  Open PDF.js Inspector
                </Link>
                <Link
                  href={`/projects/${id}/corridor`}
                  className="rounded border border-[#1F3864] px-3 py-1.5 text-[#1F3864] hover:bg-blue-50"
                >
                  Corridor SLD & KMZ Map
                </Link>
                <Link
                  href={`/projects/${id}/exports`}
                  className="rounded border border-slate-300 px-3 py-1.5 text-slate-700 hover:bg-slate-50"
                >
                  Export Memo & Seal
                </Link>
              </div>
            </section>

            <section className="grid grid-cols-2 gap-4 sm:grid-cols-5">
              <div className="rounded-lg border border-slate-200 bg-white p-4">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Checks Run</div>
                <div className="mt-1 text-2xl font-bold text-[#1F3864]">{dash.checks_run}</div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-4">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Checks Passed</div>
                <div className="mt-1 text-2xl font-bold text-emerald-700">{dash.checks_passed}</div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-4">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Critical</div>
                <div className="mt-1 text-2xl font-bold text-red-700">{sevs.Critical ?? 0}</div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-4">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Major</div>
                <div className="mt-1 text-2xl font-bold text-orange-600">{sevs.Major ?? 0}</div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-4">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Minor / Advisory</div>
                <div className="mt-1 text-2xl font-bold text-amber-700">
                  {(sevs.Minor ?? 0)} / {(sevs.Advisory ?? 0)}
                </div>
              </div>
            </section>

            <div className="flex gap-2 border-b border-slate-200">
              {(
                [
                  { id: "observations", label: `Observations (${findings.length})` },
                  { id: "coverage", label: `Check Coverage (${dash.checks_run} Rules)` },
                  { id: "compared", label: "What Was Actually Compared" },
                ] as const
              ).map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  className={`border-b-2 px-4 py-2 text-xs font-semibold ${
                    tab === t.id
                      ? "border-[#1F3864] text-[#1F3864]"
                      : "border-transparent text-slate-600 hover:text-slate-900"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {tab === "observations" && (
              <section className="space-y-3">
                {findings.length === 0 ? (
                  <div className="rounded-lg border border-slate-200 bg-white p-5 text-xs text-slate-500">
                    No active observations recorded yet. Upload DPR files and trigger an audit run.
                  </div>
                ) : (
                  findings.map((f) => (
                    <div key={f.finding_id} className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2 text-xs">
                          <span className="rounded bg-slate-100 px-2 py-0.5 font-mono font-bold text-[#1F3864]">
                            {f.rule_id}
                          </span>
                          <span className="font-bold text-slate-900">[{f.severity}]</span>
                          <span className="rounded bg-blue-50 px-2 py-0.5 font-semibold text-[#1F3864]">
                            {f.status}
                          </span>
                        </div>
                        <Link
                          href={`/projects/${id}/review?findingId=${f.finding_id}`}
                          className="text-xs font-semibold text-[#1F3864] hover:underline"
                        >
                          Inspect Evidence -&gt;
                        </Link>
                      </div>
                      <p className="mt-1.5 text-sm font-semibold text-slate-900">{f.title}</p>
                      <p className="mt-1 text-xs text-slate-600">{f.finding_text}</p>
                    </div>
                  ))
                )}
              </section>
            )}

            {tab === "coverage" && (
              <section className="overflow-x-auto rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 uppercase text-slate-500">
                      <th className="py-2 pr-3">Rule ID</th>
                      <th className="py-2 pr-3">Legacy</th>
                      <th className="py-2 pr-3">Engine</th>
                      <th className="py-2 pr-3">Check</th>
                      <th className="py-2 pr-3">Clause</th>
                      <th className="py-2">Outcome</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dash.rule_outcomes.map((r) => (
                      <tr key={r.rule_id} className="border-b border-slate-100">
                        <td className="py-2 pr-3 font-mono font-semibold text-[#1F3864]">{r.rule_id}</td>
                        <td className="py-2 pr-3 font-mono text-slate-500">{r.legacy_rule_id ?? "-"}</td>
                        <td className="py-2 pr-3 font-semibold">{r.engine}</td>
                        <td className="py-2 pr-3 text-slate-900">{r.title}</td>
                        <td className="py-2 pr-3 text-slate-600">
                          {r.standard} ({r.clause})
                        </td>
                        <td className="py-2">
                          {r.passed ? (
                            <span className="rounded bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-800">
                              PASS
                            </span>
                          ) : (
                            <span className="rounded bg-orange-100 px-2 py-0.5 font-semibold text-orange-800">
                              {r.observations_count} Observation(s)
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>
            )}

            {tab === "compared" && (
              <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
                <div className="rounded-lg border border-slate-200 bg-white p-4 text-xs">
                  <div className="font-bold text-[#1F3864]">Cost & Tax Reconciliation</div>
                  <div className="mt-2 space-y-1 text-slate-700">
                    <div>Civil Cost: <span className="font-semibold">{fmtInr(cmp.civil_cost_inr)}</span></div>
                    <div>Labour Cess: <span className="font-semibold">{fmtInr(cmp.labour_cess_inr)}</span></div>
                    <div>GST: <span className="font-semibold">{fmtInr(cmp.gst_inr)}</span></div>
                    <div>Recap Total (A): <span className="font-semibold">{fmtInr(cmp.total_a_inr)}</span></div>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-white p-4 text-xs">
                  <div className="font-bold text-[#1F3864]">Geometric Curves & Cross Sections</div>
                  <div className="mt-2 space-y-1 text-slate-700">
                    <div>Horizontal Curves Checked: <span className="font-semibold">{cmp.hcurves_count ?? 0}</span></div>
                    <div>Vertical Curves Checked: <span className="font-semibold">{cmp.vcurves_count ?? 0}</span></div>
                    <div>TCS Segments Indexed: <span className="font-semibold">{cmp.tcs_segments_count ?? 0}</span></div>
                    <div>Design / Stated Length: <span className="font-semibold">{cmp.design_length_km ?? "N/A"} / {cmp.stated_length_km ?? "N/A"} km</span></div>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-white p-4 text-xs">
                  <div className="font-bold text-[#1F3864]">Structures & Auxiliary Roads</div>
                  <div className="mt-2 space-y-1 text-slate-700">
                    <div>Design Structures: <span className="font-semibold">{cmp.structures_design_count ?? 0}</span></div>
                    <div>Existing Structures: <span className="font-semibold">{cmp.structures_existing_count ?? 0}</span></div>
                    {Object.entries(cmp.road_tables ?? {}).map(([k, v]) => (
                      <div key={k}>
                        {k}: <span className="font-semibold">{v} m</span>
                      </div>
                    ))}
                  </div>
                </div>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  );
}
