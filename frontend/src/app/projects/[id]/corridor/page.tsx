"use client";

import { use, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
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
    <AppShell
      projectId={id}
      projectCode={corridor?.project_code}
      heading="Highway Corridor SLD & Alignment Map"
      subtitle="Chainage Straight-Line Diagram plotting TCS gaps, structures, severity findings, and offline KMZ tracks."
    >
      {error && (
        <div role="alert" className="rounded-lg border border-[#DC3545]/30 bg-red-50 p-4 text-xs text-[#DC3545]">
          {error}
        </div>
      )}
      {!error && !corridor && (
        <div className="rounded-lg border border-slate-200 bg-white p-6 text-xs text-[#64748B]">
          Loading highway corridor telemetry...
        </div>
      )}
      {corridor && <CorridorStripViewer projectId={id} corridor={corridor} />}
    </AppShell>
  );
}
