"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { clearAuthSession, getStoredToken, getStoredUser, listProjects } from "@/lib/api-client";
import type { ProjectItem } from "@/lib/types";
import {
  IconChevronLeft,
  IconChevronRight,
  IconDashboard,
  IconDownload,
  IconFileCheck,
  IconFolder,
  IconGitMerge,
  IconLogOut,
  IconMenu,
  IconRoute,
  IconSearchDoc,
  IconShieldCheck,
  IconTarget,
  IconX,
} from "./ui/Icons";

interface AppShellProps {
  projectId?: string;
  projectCode?: string;
  projects?: ProjectItem[];
  onSelectProject?: (pid: string) => void;
  heading?: string;
  subtitle?: string;
  children?: React.ReactNode;
}

export function AppShell({
  projectId,
  projectCode,
  projects: externalProjects,
  onSelectProject,
  heading,
  subtitle,
  children,
}: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [internalProjects, setInternalProjects] = useState<ProjectItem[]>([]);

  const user = typeof window !== "undefined" ? getStoredUser() : null;
  const projects = externalProjects && externalProjects.length > 0 ? externalProjects : internalProjects;
  const activePid = projectId ?? projects[0]?.project_id;
  const activeCode = projectCode ?? projects.find((p) => p.project_id === activePid)?.code;

  useEffect(() => {
    if (externalProjects && externalProjects.length > 0) return;
    if (!getStoredToken()) return;
    void listProjects().then(setInternalProjects).catch(() => null);
  }, [externalProjects]);

  const navGroups = [
    {
      label: "WORKSPACE",
      items: [
        {
          href: activePid ? `/projects/${activePid}` : "/projects",
          label: "Overview Dashboard",
          icon: IconDashboard,
          active: activePid ? pathname === `/projects/${activePid}` : pathname === "/projects",
        },
        {
          href: "/projects",
          label: "Projects",
          icon: IconFolder,
          active: pathname === "/projects",
        },
      ],
    },
    ...(activePid
      ? [
          {
            label: "DPR REVIEW",
            items: [
              {
                href: `/projects/${activePid}/completeness`,
                label: "Completeness & Registry",
                icon: IconFileCheck,
                active: pathname === `/projects/${activePid}/completeness`,
              },
              {
                href: `/projects/${activePid}/disambiguation`,
                label: "Disambiguation Queue",
                icon: IconGitMerge,
                active: pathname === `/projects/${activePid}/disambiguation`,
              },
              {
                href: `/projects/${activePid}/corridor`,
                label: "Corridor Map",
                icon: IconRoute,
                active: pathname === `/projects/${activePid}/corridor`,
              },
            ],
          },
          {
            label: "EVIDENCE & GOVERNANCE",
            items: [
              {
                href: `/projects/${activePid}/review`,
                label: "Evidence Inspector",
                icon: IconSearchDoc,
                active: pathname === `/projects/${activePid}/review`,
              },
              {
                href: `/projects/${activePid}/exports`,
                label: "Exports & Audit Trail",
                icon: IconDownload,
                active: pathname === `/projects/${activePid}/exports`,
              },
              {
                href: "/admin/evaluation",
                label: "Evaluation",
                icon: IconTarget,
                active: pathname === "/admin/evaluation",
              },
            ],
          },
        ]
      : [
          {
            label: "EVIDENCE & GOVERNANCE",
            items: [
              {
                href: "/admin/evaluation",
                label: "Evaluation",
                icon: IconTarget,
                active: pathname === "/admin/evaluation",
              },
            ],
          },
        ]),
  ];

  const handleProjectSwitch = (newPid: string) => {
    if (onSelectProject) {
      onSelectProject(newPid);
      return;
    }
    if (pathname.includes("/completeness")) router.push(`/projects/${newPid}/completeness`);
    else if (pathname.includes("/disambiguation")) router.push(`/projects/${newPid}/disambiguation`);
    else if (pathname.includes("/corridor")) router.push(`/projects/${newPid}/corridor`);
    else if (pathname.includes("/review")) router.push(`/projects/${newPid}/review`);
    else if (pathname.includes("/exports")) router.push(`/projects/${newPid}/exports`);
    else router.push(`/projects/${newPid}`);
  };

  const SidebarContent = (
    <div className="flex h-full flex-col bg-[#0B1B32] text-slate-200">
      {/* Brand section */}
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-4">
        <Link href="/projects" className="flex items-center gap-2.5 overflow-hidden">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-[#2864A6] text-white shadow-xs">
            <IconRoute className="h-4 w-4 text-[#E6A23C]" />
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <div className="truncate text-sm font-extrabold tracking-tight text-white">DPR-AuditAI</div>
              <div className="truncate text-[10px] font-medium tracking-wide text-slate-400">
                NHAI Verification Workbench
              </div>
            </div>
          )}
        </Link>
        <button
          type="button"
          onClick={() => setCollapsed((c) => !c)}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="hidden rounded p-1 text-slate-400 transition hover:bg-white/10 hover:text-white lg:inline-flex"
        >
          {collapsed ? <IconChevronRight className="h-4 w-4" /> : <IconChevronLeft className="h-4 w-4" />}
        </button>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation menu"
          className="rounded p-1 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
        >
          <IconX className="h-4 w-4" />
        </button>
      </div>

      {/* Navigation groups */}
      <nav aria-label="Primary Sidebar" className="flex-1 space-y-5 overflow-y-auto px-2.5 py-4">
        {navGroups.map((grp) => (
          <div key={grp.label}>
            {!collapsed && (
              <div className="mb-1.5 px-2.5 text-[10px] font-bold tracking-wider text-slate-400/90">
                {grp.label}
              </div>
            )}
            <div className="space-y-0.5">
              {grp.items.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href + item.label}
                    href={item.href}
                    title={collapsed ? item.label : undefined}
                    onClick={() => setMobileOpen(false)}
                    className={`group flex items-center gap-2.5 rounded-md px-2.5 py-2 text-xs font-medium transition duration-150 ${
                      item.active
                        ? "border-l-2 border-[#E6A23C] bg-[#2864A6]/25 font-semibold text-white"
                        : "border-l-2 border-transparent text-slate-300 hover:bg-white/5 hover:text-white"
                    } ${collapsed ? "justify-center px-0" : ""}`}
                  >
                    <Icon
                      className={`h-4 w-4 shrink-0 ${
                        item.active ? "text-[#E6A23C]" : "text-slate-400 group-hover:text-slate-200"
                      }`}
                    />
                    {!collapsed && <span className="truncate">{item.label}</span>}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Bottom local security indicator */}
      <div className="border-t border-white/10 p-3">
        <div
          title="Zero External AI Egress Enforced"
          className={`flex items-center gap-2 rounded-md bg-white/5 px-2.5 py-2 text-[11px] text-slate-300 ${
            collapsed ? "justify-center px-1" : ""
          }`}
        >
          <IconShieldCheck className="h-4 w-4 shrink-0 text-[#16835D]" />
          {!collapsed && (
            <div className="min-w-0">
              <div className="truncate font-semibold text-slate-200">Local-First Mode</div>
              <div className="truncate text-[10px] text-slate-400">NO_EXTERNAL_AI Enforced</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F4F7FB] text-[#172B45]">
      {/* Desktop collapsible rail */}
      <aside
        className={`hidden shrink-0 transition-[width] duration-200 ease-out lg:block ${
          collapsed ? "w-[72px]" : "w-64"
        }`}
      >
        <div className="sticky top-0 h-screen">{SidebarContent}</div>
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#0B1B32]/60 backdrop-blur-[1px]"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative z-10 h-full w-64 shadow-xl">{SidebarContent}</div>
        </div>
      )}

      {/* Main Content Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Compact Contextual Top Bar */}
        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
          <div className="flex h-14 items-center justify-between gap-3 px-4 lg:px-6">
            <div className="flex min-w-0 items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                aria-label="Open navigation menu"
                className="rounded-md border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50 lg:hidden"
              >
                <IconMenu className="h-4 w-4" />
              </button>

              {activeCode && (
                <span className="inline-flex items-center gap-1.5 rounded border border-[#142D4F]/20 bg-[#142D4F]/5 px-2.5 py-1 font-mono text-xs font-bold text-[#142D4F]">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#16835D]" />
                  {activeCode}
                </span>
              )}

              {projects.length > 0 && (
                <select
                  aria-label="Select DPR Project"
                  value={activePid ?? ""}
                  onChange={(e) => handleProjectSwitch(e.target.value)}
                  className="max-w-[230px] truncate rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs font-semibold text-[#172B45] focus:border-[#2864A6] focus:outline-none"
                >
                  {projects.map((p) => (
                    <option key={p.project_id} value={p.project_id}>
                      {p.code} — {p.name}
                    </option>
                  ))}
                </select>
              )}
            </div>

            <div className="flex items-center gap-3">
              {user && (
                <div className="hidden items-center gap-2 text-xs sm:flex">
                  <span className="font-medium text-[#172B45]">{user.full_name}</span>
                  <span className="rounded bg-[#142D4F]/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#142D4F]">
                    {user.global_role.replace("_", " ")}
                  </span>
                </div>
              )}
              <button
                type="button"
                onClick={() => {
                  clearAuthSession();
                  router.push("/login");
                }}
                className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-[#64748B] transition hover:border-slate-300 hover:bg-slate-50 hover:text-[#172B45]"
              >
                <IconLogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Sign out</span>
              </button>
            </div>
          </div>
        </header>

        {/* Page Header + Body */}
        <main className="mx-auto w-full max-w-[1440px] flex-1 space-y-6 p-4 lg:p-6">
          {(heading || subtitle) && (
            <div className="dpr-enter flex flex-wrap items-end justify-between gap-2 border-b border-slate-200/80 pb-4">
              <div>
                {heading && (
                  <h1 className="text-xl font-bold tracking-tight text-[#142D4F]">{heading}</h1>
                )}
                {subtitle && <p className="mt-0.5 text-xs text-[#64748B]">{subtitle}</p>}
              </div>
            </div>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
