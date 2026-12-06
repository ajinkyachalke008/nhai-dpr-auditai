"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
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
    <main className="flex min-h-screen items-center justify-center bg-[#F7F9FC] p-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-extrabold text-[#1F3864]">DPR-AuditAI</h1>
        <p className="mt-1 text-xs text-slate-500">
          Local-First NHAI DPR Validation Workbench · Zero External AI Egress
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          {error && <p className="text-xs font-medium text-red-700">{error}</p>}

          <button
            type="submit"
            disabled={busy}
            className="w-full rounded bg-[#1F3864] py-2 text-sm font-semibold text-white hover:bg-[#162848] disabled:opacity-50"
          >
            {busy ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <div className="mt-4 flex gap-2 border-t border-slate-100 pt-3 text-xs">
          <button
            type="button"
            onClick={() => {
              setEmail("officer@nhai.gov.in");
              setPassword("NhaiOfficer#2026");
            }}
            className="rounded border border-slate-200 px-2 py-1 text-slate-600 hover:bg-slate-50"
          >
            Demo Officer
          </button>
          <button
            type="button"
            onClick={() => {
              setEmail("reviewer@nhai.gov.in");
              setPassword("NhaiReviewer#2026");
            }}
            className="rounded border border-slate-200 px-2 py-1 text-slate-600 hover:bg-slate-50"
          >
            Demo Reviewer
          </button>
        </div>
      </div>
    </main>
  );
}
