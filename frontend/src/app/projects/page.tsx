"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { NewDprWizard } from "@/components/NewDprWizard";
import { UnifiedAuditConsole } from "@/components/UnifiedAuditConsole";
import { IconFolder, IconPlus, IconRoute } from "@/components/ui/Icons";
import {
  getAuditStatus,
  getStoredToken,
  getStoredUser,
  listProjects,
  seedSampleProject,
} from "@/lib/api-client";
import { canFinalizeFinding } from "@/lib/rbac";
import type { ProjectItem } from "@/lib/types";

export default function ProjectsPage() {
  const router = useRouter();
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [selectedPid, setSelectedPid] = useState<string>("");
  const [wizardOpen, setWizardOpen] = useState<boolean>(false);
  const [showPicker, setShowPicker] = useState<boolean>(false);
  const [sampleBusy, setSampleBusy] = useState<boolean>(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const user = typeof window !== "undefined" ? getStoredUser() : null;

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    void listProjects()
      .then((items) => {
        setProjects(items);
        if (items[0]) setSelectedPid(items[0].project_id);
        else setWizardOpen(true);
      })
      .catch(() => router.push("/login"));
  }, [router]);

  async function handleRefreshSample() {
    setSampleBusy(true);
    setStatusMsg("Checking built-in NH-753B sample workspace...");
    try {
      const seeded = await seedSampleProject();
      if (!seeded.already_seeded) {
        let curStatus = seeded.status;
        for (let i = 0; i < 40; i += 1) {
          if (curStatus === "completed" || curStatus === "failed") break;
          await new Promise((r) => setTimeout(r, 700));
          const st = await getAuditStatus(seeded.project_id, seeded.run_id);
          curStatus = st.status;
          setStatusMsg(`NH-753B Sample: ${st.current_stage} (${st.progress_pct}%)`);
        }
      }
      const items = await listProjects();
      setProjects(items);
      setSelectedPid(seeded.project_id);
      setWizardOpen(false);
      setStatusMsg(null);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to load NH-753B sample bundle");
    } finally {
      setSampleBusy(false);
    }
  }

  const activeProject = projects.find((p) => p.project_id === selectedPid) ?? projects[0];

  return (
    <AppShell
      projectId={activeProject?.project_id}
      projectCode={activeProject?.code}
      projects={projects}
      onSelectProject={(pid) => {
        setSelectedPid(pid);
        setShowPicker(false);
      }}
      heading="DPR Verification Overview"
      subtitle="Monitor project readiness, technical validation and evidence-backed observations."
    >
      {/* Dominant Primary CTA Section directly below heading */}
      <section className="dpr-enter rounded-xl border border-[#142D4F]/15 bg-gradient-to-r from-[#142D4F] via-[#1B3A63] to-[#2864A6] p-6 text-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="max-w-2xl space-y-1.5">
            <div className="inline-flex items-center gap-1.5 rounded bg-white/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#E6A23C]">
              <IconRoute className="h-3 w-3" />
              NHAI DPR Appraisal Workflow
            </div>
            <h2 className="text-lg font-extrabold tracking-tight">Start a New DPR Review</h2>
            <p className="text-xs text-slate-200">
              Create a highway project workspace and upload its DPR package for structured verification.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {user && canFinalizeFinding(user.global_role) && (
              <button
                type="button"
                onClick={() => setWizardOpen((v) => !v)}
                className="inline-flex items-center gap-2 rounded-lg bg-[#E6A23C] px-5 py-2.5 text-xs font-extrabold text-[#0B1B32] shadow-sm transition hover:bg-[#f0b454]"
              >
                <IconPlus className="h-4 w-4" />
                {wizardOpen ? "Close New Project Wizard" : "+ Create Project & Upload DPR"}
              </button>
            )}
            {projects.length > 0 && (
              <button
                type="button"
                onClick={() => setShowPicker((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/25 bg-white/10 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-white/20"
              >
                <IconFolder className="h-3.5 w-3.5" />
                Open Existing Project ({projects.length})
              </button>
            )}
            {user && canFinalizeFinding(user.global_role) && (
              <button
                type="button"
                disabled={sampleBusy}
                onClick={() => void handleRefreshSample()}
                className="text-xs font-medium text-slate-300 underline-offset-2 hover:text-white hover:underline disabled:opacity-50"
              >
                {sampleBusy ? "Syncing sample..." : "Sync NH-753B Sample"}
              </button>
            )}
          </div>
        </div>
        {statusMsg && <p className="mt-3 text-xs font-medium text-[#E6A23C]">{statusMsg}</p>}
      </section>

      {showPicker && projects.length > 0 && (
        <section className="dpr-enter rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
          <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-[#64748B]">
            Switch Project Workspace
          </h3>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => (
              <button
                key={p.project_id}
                type="button"
                onClick={() => {
                  setSelectedPid(p.project_id);
                  setShowPicker(false);
                }}
                className={`rounded-md border p-3 text-left text-xs transition ${
                  p.project_id === activeProject?.project_id
                    ? "border-[#2864A6] bg-blue-50/50"
                    : "border-slate-200 hover:border-slate-300"
                }`}
              >
                <div className="font-mono font-bold text-[#142D4F]">{p.code}</div>
                <div className="mt-0.5 truncate font-medium text-[#172B45]">{p.name}</div>
                <div className="mt-1 text-[11px] text-[#64748B]">{p.project_type}</div>
              </button>
            ))}
          </div>
        </section>
      )}

      {wizardOpen && (
        <NewDprWizard
          existingProjects={projects}
          onClose={projects.length > 0 ? () => setWizardOpen(false) : undefined}
          onComplete={(proj) => {
            setWizardOpen(false);
            setProjects((prev) => [proj, ...prev.filter((x) => x.project_id !== proj.project_id)]);
            setSelectedPid(proj.project_id);
            router.push(`/projects/${proj.project_id}`);
          }}
        />
      )}

      {activeProject && <UnifiedAuditConsole activeProjectId={activeProject.project_id} />}
    </AppShell>
  );
}
