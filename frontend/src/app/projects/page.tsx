"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppNav } from "@/components/AppNav";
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
  const [code, setCode] = useState("NH-753B");
  const [name, setName] = useState("GJ/MH Border - Sagbara - Dediapada - Netrang");
  const [projectType, setProjectType] = useState<"HAM" | "EPC" | "BOT">("HAM");
  const [laneUpgrade, setLaneUpgrade] = useState<"2_TO_4_LANE" | "4_TO_6_LANE" | "GREENFIELD">("2_TO_4_LANE");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [selectedPid, setSelectedPid] = useState<string>("");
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
        router.push(`/projects/${selectedPid}/review`);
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
      router.push(`/projects/${seeded.project_id}`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to load NH-753B sample bundle");
    }
  }

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav />
      <main className="mx-auto max-w-7xl space-y-6 p-6">
        <section className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-blue-200 bg-white p-4 shadow-xs">
          <div>
            <h1 className="text-base font-bold text-[#1F3864]">NHAI DPR Audit Workspaces</h1>
            <p className="text-xs text-slate-600">
              Load the built-in NH-753B sample DPR bundle for immediate review, or upload a custom highway package below.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {user && canFinalizeFinding(user.global_role) && (
              <button
                type="button"
                onClick={() => void handleLoadSampleBundle()}
                className="rounded bg-[#1F3864] px-4 py-2 text-xs font-semibold text-white hover:bg-[#162848]"
              >
                Load NH-753B Sample Dashboard
              </button>
            )}
            <a
              href="http://127.0.0.1:8501"
              target="_blank"
              rel="noreferrer"
              className="rounded border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Standalone NIRIKSHAK Console (:8501)
            </a>
          </div>
        </section>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {user && canFinalizeFinding(user.global_role) && (
            <form onSubmit={handleCreate} className="space-y-3 rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-[#1F3864]">1. Create Encrypted Project Workspace</h2>
              <div className="grid grid-cols-2 gap-3">
                <input
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="NH-753B"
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
          )}

          <form onSubmit={handleUploadAndAudit} className="space-y-3 rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-bold text-[#1F3864]">2. Upload DPR Bundle (PDF / XLSX / ZIP) & Run Audit</h2>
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
            {statusMsg && <p className="text-xs font-medium text-slate-700">{statusMsg}</p>}
          </form>
        </div>

        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="mb-3 text-base font-bold text-[#1F3864]">Projects</h2>
          <div className="divide-y divide-slate-100">
            {projects.map((p) => (
              <div key={p.project_id} className="flex flex-wrap items-center justify-between py-3 text-sm">
                <div>
                  <span className="font-bold text-slate-900">{p.code}</span> · {p.name}{" "}
                  <span className="ml-2 rounded bg-slate-100 px-2 py-0.5 text-xs">{p.project_type}</span>
                </div>
                <div className="flex flex-wrap gap-3 text-xs font-semibold">
                  <Link href={`/projects/${p.project_id}`} className="text-[#1F3864] hover:underline">
                    Overview Dashboard
                  </Link>
                  <Link href={`/projects/${p.project_id}/completeness`} className="text-[#1F3864] hover:underline">
                    Completeness
                  </Link>
                  <Link href={`/projects/${p.project_id}/disambiguation`} className="text-[#1F3864] hover:underline">
                    Disambiguation
                  </Link>
                  <Link href={`/projects/${p.project_id}/corridor`} className="text-[#1F3864] hover:underline">
                    Corridor Map
                  </Link>
                  <Link href={`/projects/${p.project_id}/review`} className="text-emerald-700 hover:underline">
                    Review Inspector
                  </Link>
                  <Link href={`/projects/${p.project_id}/exports`} className="text-slate-600 hover:underline">
                    Exports
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
