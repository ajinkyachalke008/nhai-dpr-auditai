"use client";

import { use, useCallback, useEffect, useState } from "react";
import { AppNav } from "@/components/AppNav";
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
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={id} projectCode={summary?.project.code} />
      <main className="mx-auto max-w-7xl space-y-4 p-6">
        <h1 className="text-lg font-bold text-[#1F3864]">Canonical Structure Disambiguation Queue</h1>
        <DisambiguationQueue
          items={items}
          userRole={summary?.effective_role ?? "auditor"}
          onResolve={handleResolve}
        />
      </main>
    </div>
  );
}
