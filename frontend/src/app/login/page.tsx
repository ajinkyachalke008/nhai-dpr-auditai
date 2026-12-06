"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { IconCheckCircle, IconRoute, IconShieldCheck } from "@/components/ui/Icons";
import { login } from "@/lib/api-client";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("officer@nhai.gov.in");
  const [password, setPassword] = useState("NhaiOfficer#2026");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(email, password);
      router.push("/projects");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#F4F7FB] p-4">
      <div className="dpr-enter grid w-full max-w-4xl overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm md:grid-cols-12">
        {/* Left NHAI Engineering Context Panel */}
        <div className="flex flex-col justify-between bg-[#0B1B32] p-7 text-white md:col-span-5">
          <div>
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#2864A6]">
                <IconRoute className="h-5 w-5 text-[#E6A23C]" />
              </span>
              <div>
                <div className="text-base font-extrabold tracking-tight">DPR-AuditAI</div>
                <div className="text-[11px] text-slate-400">NHAI Verification Workbench</div>
              </div>
            </div>

            <h1 className="mt-8 text-xl font-bold leading-snug text-white">
              Evidence-Linked Engineering Verification for Highway DPRs
            </h1>
            <p className="mt-2 text-xs leading-relaxed text-slate-300">
              Deterministic chainage normalization, cross-schedule audits, IRC:SP:84-2019 checks, and 7-point source proof inspection.
            </p>

            <ul className="mt-6 space-y-2.5 text-xs text-slate-200">
              <li className="flex items-center gap-2">
                <IconShieldCheck className="h-4 w-4 shrink-0 text-[#16835D]" />
                Zero external AI egress · AES-256-GCM Vault
              </li>
              <li className="flex items-center gap-2">
                <IconCheckCircle className="h-4 w-4 shrink-0 text-[#E6A23C]" />
                PostgreSQL 16 Row-Level Project Isolation
              </li>
              <li className="flex items-center gap-2">
                <IconCheckCircle className="h-4 w-4 shrink-0 text-[#E6A23C]" />
                Officer-in-the-loop sign-off with SHA-256 seal
              </li>
            </ul>
          </div>

          <p className="mt-8 text-[11px] text-slate-400">
            NHAI Innovation Hackathon 8.0 · Team NextGenX
          </p>
        </div>

        {/* Right Sign-In Form */}
        <div className="p-7 md:col-span-7 md:p-8">
          <h2 className="text-lg font-bold text-[#142D4F]">Officer Workbench Sign In</h2>
          <p className="mt-1 text-xs text-[#64748B]">
            Authenticate with your Argon2id-protected NHAI review credentials.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-xs font-semibold text-[#172B45]">
                Email Address
              </label>
              <input
                id="login-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-[#2864A6] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="login-password" className="block text-xs font-semibold text-[#172B45]">
                Password
              </label>
              <input
                id="login-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-[#2864A6] focus:outline-none"
              />
            </div>

            {error && (
              <p role="alert" className="rounded border border-[#DC3545]/30 bg-red-50 px-3 py-2 text-xs font-medium text-[#DC3545]">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-md bg-[#142D4F] px-4 py-2.5 text-sm font-bold text-white transition hover:bg-[#2864A6] disabled:opacity-50"
            >
              {busy ? "Verifying session..." : "Sign in to DPR-AuditAI"}
            </button>
          </form>

          <div className="mt-6 rounded-lg border border-slate-200 bg-[#F4F7FB] p-3 text-xs text-[#64748B]">
            <div className="font-bold text-[#142D4F]">Seeded Development Accounts</div>
            <ul className="mt-1.5 space-y-1 font-mono text-[11px]">
              <li>Officer: officer@nhai.gov.in / NhaiOfficer#2026</li>
              <li>Reviewer: reviewer@nhai.gov.in / NhaiReviewer#2026</li>
              <li>Admin: admin@nhai.gov.in / NhaiAdmin#2026</li>
            </ul>
          </div>
        </div>
      </div>
    </main>
  );
}
