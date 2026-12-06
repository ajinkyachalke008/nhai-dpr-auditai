"use client";

import { useEffect, useState } from "react";
import { AppNav } from "@/components/AppNav";
import { getEvaluation } from "@/lib/api-client";
import type { EvaluationResponse } from "@/lib/types";

export default function EvaluationPage() {
  const [data, setData] = useState<EvaluationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void getEvaluation()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load evaluation"));
  }, []);

  const gt = data?.ground_truth as
    | {
        verified_end_to_end?: Record<string, number>;
        raw_engine_diagnostic?: Record<string, number>;
        field_extraction_accuracy?: number;
        cases?: Array<{ case_id: string; precision: number; recall: number; f1: number; processing_time_sec: number }>;
      }
    | undefined;

  const harness = data?.synthetic_harness_isolated as
    | {
        baseline?: { observations: number; rules: string[] };
        injected?: number;
        detected?: number;
        recall?: number;
        precision?: number;
        collateral_observations?: number;
        cases?: Array<{
          key: string;
          description: string;
          target_rule: string;
          detected: boolean;
          new_observations: number;
          clean: boolean;
        }>;
      }
    | null
    | undefined;

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav />
      <main className="mx-auto max-w-7xl space-y-6 p-6">
        <h1 className="text-lg font-bold text-[#1F3864]">Isolated Ground-Truth Evaluation (TEST-001..TEST-005)</h1>
        {error && <p className="text-sm text-red-700">{error}</p>}

        {gt?.verified_end_to_end && (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="text-xs uppercase text-slate-500">Verified Precision</div>
              <div className="text-2xl font-bold text-emerald-700">
                {((gt.verified_end_to_end.precision ?? 0) * 100).toFixed(1)}%
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="text-xs uppercase text-slate-500">Verified Recall</div>
              <div className="text-2xl font-bold text-emerald-700">
                {((gt.verified_end_to_end.recall ?? 0) * 100).toFixed(1)}%
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="text-xs uppercase text-slate-500">F1 Score</div>
              <div className="text-2xl font-bold text-[#1F3864]">
                {((gt.verified_end_to_end.f1 ?? 0) * 100).toFixed(1)}%
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="text-xs uppercase text-slate-500">Evidence Verif. Rate</div>
              <div className="text-2xl font-bold text-[#1F3864]">
                {((gt.verified_end_to_end.evidence_verification_rate ?? 0) * 100).toFixed(1)}%
              </div>
            </div>
          </div>
        )}

        {gt?.cases && gt.cases.length > 0 && (
          <section className="rounded-lg border border-slate-200 bg-white p-4">
            <h2 className="mb-3 text-sm font-bold text-[#1F3864]">Per-Case Ground-Truth Breakdown</h2>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 uppercase text-slate-500">
                  <th className="py-2">Case</th>
                  <th className="py-2">Precision</th>
                  <th className="py-2">Recall</th>
                  <th className="py-2">F1</th>
                  <th className="py-2">Time (s)</th>
                </tr>
              </thead>
              <tbody>
                {gt.cases.map((c) => (
                  <tr key={c.case_id} className="border-b border-slate-100">
                    <td className="py-2 font-mono font-semibold">{c.case_id}</td>
                    <td className="py-2">{(c.precision * 100).toFixed(1)}%</td>
                    <td className="py-2">{(c.recall * 100).toFixed(1)}%</td>
                    <td className="py-2">{(c.f1 * 100).toFixed(1)}%</td>
                    <td className="py-2">{c.processing_time_sec.toFixed(3)}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {harness && (
          <section className="space-y-4 rounded-lg border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-bold text-[#1F3864]">
                NIRIKSHAK Synthetic Defect-Injection Benchmark ({harness.detected ?? 0}/{harness.injected ?? 0} Detected)
              </h2>
              <div className="flex gap-3 text-xs font-semibold">
                <span className="rounded bg-emerald-100 px-2.5 py-1 text-emerald-800">
                  Recall: {((harness.recall ?? 0) * 100).toFixed(1)}%
                </span>
                <span className="rounded bg-emerald-100 px-2.5 py-1 text-emerald-800">
                  Precision: {((harness.precision ?? 0) * 100).toFixed(1)}%
                </span>
                <span className="rounded bg-slate-100 px-2.5 py-1 text-slate-700">
                  Collateral: {harness.collateral_observations ?? 0}
                </span>
              </div>
            </div>
            {harness.cases && harness.cases.length > 0 && (
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 uppercase text-slate-500">
                    <th className="py-2">Injected Fault</th>
                    <th className="py-2">Target Rule</th>
                    <th className="py-2">Detected</th>
                    <th className="py-2">Zero Collateral</th>
                  </tr>
                </thead>
                <tbody>
                  {harness.cases.map((hc) => (
                    <tr key={hc.key} className="border-b border-slate-100">
                      <td className="py-2 text-slate-900">{hc.description}</td>
                      <td className="py-2 font-mono font-semibold text-[#1F3864]">{hc.target_rule}</td>
                      <td className="py-2 font-semibold text-emerald-700">{hc.detected ? "YES" : "NO"}</td>
                      <td className="py-2 font-semibold text-emerald-700">{hc.clean ? "CLEAN" : "NOISE"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
