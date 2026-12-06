"use client";

import { use, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { CorridorStripViewer } from "@/components/CorridorStripViewer";
import { DprErrorBanner, DprLoadingState } from "@/components/ui/StateViews";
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
        <DprErrorBanner
          title="Corridor Telemetry Unavailable"
          message={error}
          onRetry={() => {
            setError(null);
            void getCorridor(id)
              .then(setCorridor)
              .catch((err: unknown) => setError(err instanceof Error ? err.message : "Failed to load corridor"));
          }}
        />
      )}
      {!error && !corridor && (
        <DprLoadingState
          label="Loading highway corridor telemetry..."
          detail="Preparing chainage straight-line diagram and offline KMZ track geometry"
        />
      )}
      {corridor && <CorridorStripViewer projectId={id} corridor={corridor} />}
    </AppShell>
  );
}
