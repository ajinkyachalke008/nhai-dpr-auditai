"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearAuthSession, getStoredUser } from "@/lib/api-client";

interface AppNavProps {
  projectId?: string;
  projectCode?: string;
}

export function AppNav({ projectId, projectCode }: AppNavProps) {
  const pathname = usePathname();
  const router = useRouter();
  const user = typeof window !== "undefined" ? getStoredUser() : null;

  const navLinks = projectId
    ? [
        { href: `/projects/${projectId}`, label: "Overview Dashboard" },
        { href: `/projects/${projectId}/completeness`, label: "Completeness & Registry" },
        { href: `/projects/${projectId}/disambiguation`, label: "Disambiguation Queue" },
        { href: `/projects/${projectId}/corridor`, label: "Corridor Map" },
        { href: `/projects/${projectId}/review`, label: "Evidence Inspector" },
        { href: `/projects/${projectId}/exports`, label: "Exports & Audit Trail" },
      ]
    : [];

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <div className="flex items-center gap-6">
          <Link href="/projects" className="flex items-baseline gap-2">
            <span className="text-lg font-extrabold tracking-tight text-[#1F3864]">DPR-AuditAI</span>
            <span className="text-xs italic text-slate-500">NHAI Verification Workbench</span>
          </Link>
          {projectCode && (
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              {projectCode}
            </span>
          )}
          <nav className="hidden items-center gap-4 md:flex">
            <Link
              href="/projects"
              className={`text-sm ${pathname === "/projects" ? "font-semibold text-[#1F3864]" : "text-slate-600 hover:text-slate-900"}`}
            >
              Projects
            </Link>
            {navLinks.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className={`text-sm ${pathname === item.href ? "font-semibold text-[#1F3864]" : "text-slate-600 hover:text-slate-900"}`}
              >
                {item.label}
              </Link>
            ))}
            <Link
              href="/admin/evaluation"
              className={`text-sm ${pathname === "/admin/evaluation" ? "font-semibold text-[#1F3864]" : "text-slate-600 hover:text-slate-900"}`}
            >
              Evaluation
            </Link>
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {user && (
            <span className="text-xs text-slate-600">
              {user.full_name} (<span className="font-semibold">{user.global_role}</span>)
            </span>
          )}
          <button
            type="button"
            onClick={() => {
              clearAuthSession();
              router.push("/login");
            }}
            className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
