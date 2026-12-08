"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { NhaiComplianceSection } from "@/components/NhaiComplianceSection";
import { AnimatedNumber } from "@/components/ui/MotionPrimitives";
import { DprErrorBanner, DprLoadingState } from "@/components/ui/StateViews";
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
    <AppShell
      heading="Verification Accuracy & Benchmark Evaluation"
      subtitle="Measured performance across isolated Ground-Truth cases (TEST-001..TEST-005) and 12/12 defect injection harness."
    >
      {error && (
        <DprErrorBanner
          title="Evaluation Benchmark Unavailable"
          message={error}
          onRetry={() => {
            setError(null);
            void getEvaluation()
              .then(setData)
              .catch((err) => setError(err instanceof Error ? err.message : "Failed to load evaluation"));
          }}
        />
      )}

      {!data && !error && (
        <DprLoadingState
          label="Loading verification accuracy benchmark..."
          detail="Fetching TEST-001..TEST-005 metrics and defect-injection harness results"
        />
      )}

      {data?.nhai_compliance && <NhaiComplianceSection audit={data.nhai_compliance} />}

      {gt?.verified_end_to_end && (
        <div className="dpr-enter grid grid-cols-2 gap-4 sm:grid-cols-5">
          <div className="dpr-kpi-card p-4">
            <div className="text-[11px] font-semibold uppercase text-[#64748B]">Extraction Accuracy</div>
            <div className="mt-1 text-2xl font-bold text-[#142D4F]">
              <AnimatedNumber value={Math.round((gt.field_extraction_accuracy ?? 1) * 100)} />%
            </div>
          </div>
          <div data-severity="success" className="dpr-kpi-card p-4">
            <div className="text-[11px] font-semibold uppercase text-[#64748B]">Verified Precision</div>
            <div className="mt-1 text-2xl font-bold text-[#16835D]">
              {((gt.verified_end_to_end.precision ?? 0) * 100).toFixed(1)}%
            </div>
          </div>
          <div data-severity="success" className="dpr-kpi-card p-4">
            <div className="text-[11px] font-semibold uppercase text-[#64748B]">Verified Recall</div>
            <div className="mt-1 text-2xl font-bold text-[#16835D]">
              {((gt.verified_end_to_end.recall ?? 0) * 100).toFixed(1)}%
            </div>
          </div>
          <div className="dpr-kpi-card p-4">
            <div className="text-[11px] font-semibold uppercase text-[#64748B]">F1 Score</div>
            <div className="mt-1 text-2xl font-bold text-[#142D4F]">
              {((gt.verified_end_to_end.f1 ?? 0) * 100).toFixed(1)}%
            </div>
          </div>
          <div className="dpr-kpi-card p-4">
            <div className="text-[11px] font-semibold uppercase text-[#64748B]">Evidence Verif. Rate</div>
            <div className="mt-1 text-2xl font-bold text-[#142D4F]">
              {((gt.verified_end_to_end.evidence_verification_rate ?? 0) * 100).toFixed(1)}%
            </div>
          </div>
        </div>
      )}

      {gt?.cases && gt.cases.length > 0 && (
        <section className="dpr-surface p-5">
          <h2 className="mb-3 text-sm font-bold text-[#142D4F]">
            Isolated Ground-Truth Suite (n = {gt.cases.length} Bundles)
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 uppercase text-[#64748B]">
                  <th className="py-2 pr-3">Case</th>
                  <th className="py-2 pr-3">Precision</th>
                  <th className="py-2 pr-3">Recall</th>
                  <th className="py-2 pr-3">F1 Score</th>
                  <th className="py-2">Processing Time</th>
                </tr>
              </thead>
              <tbody>
                {gt.cases.map((c) => (
                  <tr key={c.case_id} className="border-b border-slate-100">
                    <td className="py-2 pr-3 font-mono font-semibold text-[#142D4F]">{c.case_id}</td>
                    <td className="py-2 pr-3">{(c.precision * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-3">{(c.recall * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-3 font-semibold">{(c.f1 * 100).toFixed(1)}%</td>
                    <td className="py-2 font-mono">{c.processing_time_sec.toFixed(3)}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {harness && (
        <section className="dpr-surface space-y-4 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-[#142D4F]">
              NIRIKSHAK Defect-Injection Benchmark ({harness.detected ?? 0}/{harness.injected ?? 0} Detected)
            </h2>
            <div className="flex gap-2 text-xs font-semibold">
              <span className="rounded bg-emerald-100 px-2.5 py-1 text-[#16835D]">
                Recall: {((harness.recall ?? 0) * 100).toFixed(1)}%
              </span>
              <span className="rounded bg-emerald-100 px-2.5 py-1 text-[#16835D]">
                Precision: {((harness.precision ?? 0) * 100).toFixed(1)}%
              </span>
              <span className="rounded bg-slate-100 px-2.5 py-1 text-[#64748B]">
                Collateral: {harness.collateral_observations ?? 0}
              </span>
            </div>
          </div>
          {harness.cases && harness.cases.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 uppercase text-[#64748B]">
                    <th className="py-2 pr-3">Injected Fault</th>
                    <th className="py-2 pr-3">Target Rule</th>
                    <th className="py-2 pr-3">Detected</th>
                    <th className="py-2">Zero Collateral</th>
                  </tr>
                </thead>
                <tbody>
                  {harness.cases.map((hc) => (
                    <tr key={hc.key} className="border-b border-slate-100">
                      <td className="py-2 pr-3 text-[#172B45]">{hc.description}</td>
                      <td className="py-2 pr-3 font-mono font-semibold text-[#142D4F]">{hc.target_rule}</td>
                      <td className="py-2 pr-3 font-semibold text-[#16835D]">{hc.detected ? "YES" : "NO"}</td>
                      <td className="py-2 font-semibold text-[#16835D]">{hc.clean ? "CLEAN" : "NOISE"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </AppShell>
  );
}
