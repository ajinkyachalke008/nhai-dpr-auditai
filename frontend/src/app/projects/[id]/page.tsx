"use client";

import { use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppNav } from "@/components/AppNav";
import { UnifiedAuditConsole } from "@/components/UnifiedAuditConsole";
import { listProjects } from "@/lib/api-client";
import type { ProjectItem } from "@/lib/types";

export default function ProjectDashboardPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [projects, setProjects] = useState<ProjectItem[]>([]);

  useEffect(() => {
    void listProjects().then(setProjects).catch(() => null);
  }, []);

  const current = projects.find((p) => p.project_id === id);

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={id} projectCode={current?.code} />
      <main className="mx-auto max-w-7xl p-6">
        <UnifiedAuditConsole
          projects={projects}
          activeProjectId={id}
          onSelectProject={(pid) => router.push(`/projects/${pid}`)}
        />
      </main>
    </div>
  );
}
