"use client";

import { use, useCallback, useEffect, useState } from "react";
import { AppNav } from "@/components/AppNav";
import { CompletenessMatrix } from "@/components/CompletenessMatrix";
import {
  getCompleteness,
  getProjectSummary,
  listDocuments,
  overrideAuthority,
} from "@/lib/api-client";
import type { CompletenessCheckItem, DocumentItem, ProjectSummary } from "@/lib/types";

export default function CompletenessPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [summary, setSummary] = useState<ProjectSummary | null>(null);
  const [checks, setChecks] = useState<CompletenessCheckItem[]>([]);
  const [docs, setDocs] = useState<DocumentItem[]>([]);

  const loadAll = useCallback(async () => {
    const [s, c, d] = await Promise.all([
      getProjectSummary(id),
      getCompleteness(id),
      listDocuments(id),
    ]);
    setSummary(s);
    setChecks(c);
    setDocs(d);
  }, [id]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleOverride(docId: string) {
    await overrideAuthority(id, docId, {
      status: "approved",
      is_authoritative: true,
      reason: "Officer confirmed authoritative revision",
    });
    await loadAll();
  }

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <AppNav projectId={id} projectCode={summary?.project.code} />
      <main className="mx-auto max-w-7xl p-6">
        <CompletenessMatrix
          checks={checks}
          documents={docs}
          userRole={summary?.effective_role ?? "auditor"}
          onOverrideAuthority={handleOverride}
        />
      </main>
    </div>
  );
}
