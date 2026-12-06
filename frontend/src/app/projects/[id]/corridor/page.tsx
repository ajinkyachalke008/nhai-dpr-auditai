"use client";

import { use, useEffect, useState } from "react";
import { AppNav } from "@/components/AppNav";
import { CorridorStripViewer } from "@/components/CorridorStripViewer";
import { getCorridor } from "@/lib/api-client";
import type { CorridorData } from "@/lib/types";

export default function CorridorPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [corridor, setCorridor] = useState<CorridorData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void getCorridor(id)
      .then(setCorridor)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "Failed to load corridor"));
  }, [id]);

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={id} projectCode={corridor?.project_code} />
      <main className="mx-auto max-w-7xl space-y-6 p-6">
        {error && (
          <div className="rounded border border-red-200 bg-red-50 p-4 text-xs text-red-700">{error}</div>
        )}
        {!error && !corridor && (
          <div className="rounded border border-slate-200 bg-white p-6 text-xs text-slate-500">
            Loading corridor telemetry...
          </div>
        )}
        {corridor && <CorridorStripViewer projectId={id} corridor={corridor} />}
      </main>
    </div>
  );
}
