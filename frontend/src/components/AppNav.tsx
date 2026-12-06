"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearAuthSession, getStoredUser } from "@/lib/api-client";
import { IconLogOut, IconShieldCheck } from "./ui/Icons";
import { BrandMark } from "./ui/BrandMark";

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
        { href: `/projects/${projectId}`, label: "Overview" },
        { href: `/projects/${projectId}/completeness`, label: "Completeness" },
        { href: `/projects/${projectId}/disambiguation`, label: "Disambiguation" },
        { href: `/projects/${projectId}/corridor`, label: "Corridor Map" },
        { href: `/projects/${projectId}/review`, label: "Evidence Inspector" },
        { href: `/projects/${projectId}/exports`, label: "Exports & Audit" },
      ]
    : [];

  return (
    <header className="border-b border-slate-200 bg-[#0B1B32] text-white">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <div className="flex items-center gap-5">
          <Link href="/projects" className="flex items-center">
            <BrandMark variant="primary" size={30} subtitle="NHAI Verification Workbench" />
          </Link>
          {projectCode && (
            <span className="rounded bg-[#2864A6]/30 px-2.5 py-0.5 font-mono text-xs font-bold text-[#E6A23C]">
              {projectCode}
            </span>
          )}
          <nav className="hidden items-center gap-4 md:flex">
            <Link
              href="/projects"
              className={`text-xs ${pathname === "/projects" ? "font-bold text-[#E6A23C]" : "text-slate-300 hover:text-white"}`}
            >
              Projects
            </Link>
            {navLinks.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className={`text-xs ${pathname === item.href ? "font-bold text-[#E6A23C]" : "text-slate-300 hover:text-white"}`}
              >
                {item.label}
              </Link>
            ))}
            <Link
              href="/admin/evaluation"
              className={`text-xs ${pathname === "/admin/evaluation" ? "font-bold text-[#E6A23C]" : "text-slate-300 hover:text-white"}`}
            >
              Evaluation
            </Link>
          </nav>
        </div>

        <div className="flex items-center gap-3">
          <span className="hidden items-center gap-1 text-[11px] text-emerald-400 lg:inline-flex">
            <IconShieldCheck className="h-3.5 w-3.5" /> Local-First
          </span>
          {user && (
            <span className="text-xs text-slate-300">
              {user.full_name} (<span className="font-semibold text-white">{user.global_role}</span>)
            </span>
          )}
          <button
            type="button"
            onClick={() => {
              clearAuthSession();
              router.push("/login");
            }}
            className="inline-flex items-center gap-1 rounded border border-white/20 px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-white/10"
          >
            <IconLogOut className="h-3.5 w-3.5" /> Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
