"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppNav } from "@/components/AppNav";
import { UnifiedAuditConsole } from "@/components/UnifiedAuditConsole";
import {
  createProject,
  getAuditStatus,
  getStoredToken,
  getStoredUser,
  listProjects,
  seedSampleProject,
  triggerAudit,
  uploadDocuments,
} from "@/lib/api-client";
import { canFinalizeFinding } from "@/lib/rbac";
import type { ProjectItem } from "@/lib/types";

export default function ProjectsPage() {
  const router = useRouter();
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [selectedPid, setSelectedPid] = useState<string>("");
  const [showManageDrawer, setShowManageDrawer] = useState<boolean>(false);
  const [code, setCode] = useState("NH-753B-CUSTOM");
  const [name, setName] = useState("GJ/MH Border - Sagbara - Dediapada - Netrang");
  const [projectType, setProjectType] = useState<"HAM" | "EPC" | "BOT">("HAM");
  const [laneUpgrade, setLaneUpgrade] = useState<"2_TO_4_LANE" | "4_TO_6_LANE" | "GREENFIELD">("2_TO_4_LANE");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [files, setFiles] = useState<File[]>([]);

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
        else setShowManageDrawer(true);
      })
      .catch(() => router.push("/login"));
  }, [router]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setStatusMsg("Creating encrypted project vault...");
    try {
      const p = await createProject({ code, name, project_type: projectType, lane_upgrade: laneUpgrade });
      setProjects((prev) => [p, ...prev]);
      setSelectedPid(p.project_id);
      setStatusMsg(`Created ${p.code}`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to create project");
    }
  }

  async function handleUploadAndAudit(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedPid || files.length === 0) return;
    setStatusMsg("Encrypting and uploading DPR files...");
    try {
      await uploadDocuments(selectedPid, files);
      setStatusMsg("Starting validation pipeline...");
      const run = await triggerAudit(selectedPid);
      let cur = run;
      for (let i = 0; i < 30; i += 1) {
        if (cur.status === "completed" || cur.status === "failed") break;
        await new Promise((r) => setTimeout(r, 700));
        cur = await getAuditStatus(selectedPid, run.run_id);
        setStatusMsg(`Stage: ${cur.current_stage} (${cur.progress_pct}%)`);
      }
      if (cur.status === "completed") {
        setShowManageDrawer(false);
        router.push(`/projects/${selectedPid}`);
      } else {
        setStatusMsg(cur.error_detail ?? `Audit finished with status: ${cur.status}`);
      }
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Upload/audit failed");
    }
  }

  async function handleLoadSampleBundle() {
    setStatusMsg("Loading NH-753B sample bundle into encrypted vault and running audit...");
    try {
      const seeded = await seedSampleProject();
      if (!seeded.already_seeded) {
        let curStatus = seeded.status;
        for (let i = 0; i < 30; i += 1) {
          if (curStatus === "completed" || curStatus === "failed") break;
          await new Promise((r) => setTimeout(r, 700));
          const st = await getAuditStatus(seeded.project_id, seeded.run_id);
          curStatus = st.status;
          setStatusMsg(`NH-753B Sample Stage: ${st.current_stage} (${st.progress_pct}%)`);
        }
      }
      const items = await listProjects();
      setProjects(items);
      setSelectedPid(seeded.project_id);
      setShowManageDrawer(false);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to load NH-753B sample bundle");
    }
  }

  const activeProject = projects.find((p) => p.project_id === selectedPid) ?? projects[0];

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={activeProject?.project_id} projectCode={activeProject?.code} />
      <main className="mx-auto max-w-7xl space-y-6 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          {statusMsg && <p className="text-xs font-medium text-[#1F3864]">{statusMsg}</p>}
          <div className="ml-auto flex flex-wrap gap-2">
            {user && canFinalizeFinding(user.global_role) && (
              <>
                <button
                  type="button"
                  onClick={() => void handleLoadSampleBundle()}
                  className="rounded border border-[#1F3864] bg-white px-3 py-1.5 text-xs font-semibold text-[#1F3864] hover:bg-blue-50"
                >
                  Refresh NH-753B Sample
                </button>
                <button
                  type="button"
                  onClick={() => setShowManageDrawer((v) => !v)}
                  className="rounded bg-[#1F3864] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#162848]"
                >
                  {showManageDrawer ? "Hide Upload / New Project" : "+ New Project / Upload DPR"}
                </button>
              </>
            )}
          </div>
        </div>

        {showManageDrawer && user && canFinalizeFinding(user.global_role) && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <form onSubmit={handleCreate} className="space-y-3 rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-[#1F3864]">1. Create Encrypted Project Workspace</h2>
              <div className="grid grid-cols-2 gap-3">
                <input
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="NH-753B-NEW"
                  className="rounded border border-slate-300 px-3 py-1.5 text-sm"
                  required
                />
                <select
                  value={projectType}
                  onChange={(e) => setProjectType(e.target.value as "HAM" | "EPC" | "BOT")}
                  className="rounded border border-slate-300 px-3 py-1.5 text-sm"
                >
                  <option value="HAM">HAM</option>
                  <option value="EPC">EPC</option>
                  <option value="BOT">BOT</option>
                </select>
              </div>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Project name"
                className="w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
                required
              />
              <select
                value={laneUpgrade}
                onChange={(e) => setLaneUpgrade(e.target.value as "2_TO_4_LANE" | "4_TO_6_LANE" | "GREENFIELD")}
                className="w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
              >
                <option value="2_TO_4_LANE">2-Lane to 4-Lane</option>
                <option value="4_TO_6_LANE">4-Lane to 6-Lane</option>
                <option value="GREENFIELD">Greenfield</option>
              </select>
              <button type="submit" className="rounded bg-[#1F3864] px-4 py-2 text-xs font-semibold text-white">
                Create Project
              </button>
            </form>

            <form onSubmit={handleUploadAndAudit} className="space-y-3 rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-[#1F3864]">2. Upload DPR Bundle (PDF / XLSX / KMZ / ZIP)</h2>
              <select
                value={selectedPid}
                onChange={(e) => setSelectedPid(e.target.value)}
                className="w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
              >
                <option value="">Select project...</option>
                {projects.map((p) => (
                  <option key={p.project_id} value={p.project_id}>
                    {p.code} — {p.name}
                  </option>
                ))}
              </select>
              <input
                type="file"
                multiple
                accept=".pdf,.xlsx,.xlsm,.zip,.pptx,.kmz,.dxf"
                onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
                className="w-full rounded border border-dashed border-slate-300 p-3 text-xs"
              />
              <button
                type="submit"
                disabled={!selectedPid || files.length === 0}
                className="rounded bg-emerald-700 px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
              >
                Upload & Run Validation
              </button>
            </form>
          </div>
        )}

        {activeProject && (
          <UnifiedAuditConsole
            projects={projects}
            activeProjectId={activeProject.project_id}
            onSelectProject={(pid) => setSelectedPid(pid)}
          />
        )}
      </main>
    </div>
  );
}
