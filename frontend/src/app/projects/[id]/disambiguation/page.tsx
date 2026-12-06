"use client";

import { use, useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { DisambiguationQueue } from "@/components/DisambiguationQueue";
import { getProjectSummary, listDisambiguation, resolveDisambiguation } from "@/lib/api-client";
import type { ProjectSummary, UncertainMatchItem } from "@/lib/types";

export default function DisambiguationPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [summary, setSummary] = useState<ProjectSummary | null>(null);
  const [items, setItems] = useState<UncertainMatchItem[]>([]);

  const loadAll = useCallback(async () => {
    const [s, d] = await Promise.all([getProjectSummary(id), listDisambiguation(id)]);
    setSummary(s);
    setItems(d);
  }, [id]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleResolve(
    matchId: string,
    resolution: "linked" | "split" | "ignored",
    structureId: string | null,
    note: string
  ) {
    await resolveDisambiguation(id, matchId, {
      resolution,
      resolved_structure_id: structureId,
      officer_note: note,
    });
    await loadAll();
  }

  return (
    <AppShell
      projectId={id}
      projectCode={summary?.project.code}
      heading="Canonical Structure Disambiguation Queue"
      subtitle="Review uncertain cross-document chainage matches and confirm canonical structure bindings."
    >
      <DisambiguationQueue
        items={items}
        userRole={summary?.effective_role ?? "auditor"}
        onResolve={handleResolve}
      />
    </AppShell>
  );
}
