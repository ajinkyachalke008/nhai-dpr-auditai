"use client";

import { use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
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
    <AppShell
      projectId={id}
      projectCode={current?.code}
      projects={projects}
      onSelectProject={(pid) => router.push(`/projects/${pid}`)}
      heading="DPR Verification Overview"
      subtitle="Monitor project readiness, technical validation and evidence-backed observations."
    >
      <UnifiedAuditConsole activeProjectId={id} />
    </AppShell>
  );
}
