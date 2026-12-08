"use client";

import { useState } from "react";
import type { BoqClassification, FindingItem, UserRole } from "@/lib/types";
import { canFinalizeFinding, canUploadOrAudit } from "@/lib/rbac";

interface FindingStatusPanelProps {
  finding: FindingItem;
  userRole: UserRole;
  onTransition: (findingId: string, toStatus: string, rationale: string) => Promise<void>;
  onEditObservation?: (
    findingId: string,
    payload: {
      title?: string;
      finding_text?: string;
      severity?: string;
      suggested_action?: string;
      rationale: string;
    }
  ) => Promise<void>;
}

const BOQ_BADGE: Record<BoqClassification, string> = {
  "Confirmed arithmetic error": "bg-red-100 text-red-900 border-red-300",
  "Potential duplicate": "bg-amber-100 text-amber-900 border-amber-300",
  "Unit/quantity mismatch": "bg-indigo-100 text-indigo-900 border-indigo-300",
};

export function FindingStatusPanel({
  finding,
  userRole,
  onTransition,
  onEditObservation,
}: FindingStatusPanelProps) {
  const [rationale, setRationale] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draftTitle, setDraftTitle] = useState(finding.title);
  const [draftText, setDraftText] = useState(finding.finding_text);
  const [draftSeverity, setDraftSeverity] = useState(finding.severity);
  const [draftAction, setDraftAction] = useState(finding.suggested_action ?? "");

  const canFinalize = canFinalizeFinding(userRole);
  const canFlagManual = canUploadOrAudit(userRole);

  function openEditForm() {
    setDraftTitle(finding.title);
    setDraftText(finding.finding_text);
    setDraftSeverity(finding.severity);
    setDraftAction(finding.suggested_action ?? "");
    setErrorMsg(null);
    setEditing((prev) => !prev);
  }

  async function handleAction(toStatus: string) {
    const trimmed = rationale.trim();
    const needsRationale =
      toStatus === "Rejected" ||
      toStatus === "Clarification requested" ||
      (finding.status === "Needs manual verification" && toStatus === "Accepted") ||
      finding.status === "Not verifiable";

    if (needsRationale && trimmed.length < 10) {
      setErrorMsg("Please enter a rationale of at least 10 characters.");
      return;
    }

    setErrorMsg(null);
    setBusy(true);
    try {
      await onTransition(finding.finding_id, toStatus, trimmed);
      setRationale("");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update status");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveEdit() {
    if (!onEditObservation) return;
    const trimmed = rationale.trim();
    if (trimmed.length < 10) {
      setErrorMsg("Please enter a rationale of at least 10 characters before editing wording.");
      return;
    }
    setErrorMsg(null);
    setBusy(true);
    try {
      await onEditObservation(finding.finding_id, {
        title: draftTitle.trim(),
        finding_text: draftText.trim(),
        severity: draftSeverity,
        suggested_action: draftAction.trim(),
        rationale: trimmed,
      });
      setEditing(false);
      setRationale("");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to save observation wording");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="dpr-surface space-y-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-700">
            {finding.rule_id}
          </span>
          <span className="rounded bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-900">
            Engine {finding.engine}
          </span>
          <span className="rounded border border-slate-300 px-2 py-0.5 text-xs font-semibold text-slate-800">
            {finding.status}
          </span>
          {finding.boq_classification && (
            <span className={`rounded border px-2 py-0.5 text-xs font-semibold ${BOQ_BADGE[finding.boq_classification]}`}>
              {finding.boq_classification}
            </span>
          )}
        </div>
        <span className="text-xs font-semibold uppercase text-slate-600">{finding.severity}</span>
      </div>

      <h3 className="text-base font-bold text-slate-900">{finding.title}</h3>
      <p className="text-sm text-slate-700">{finding.finding_text}</p>
      {finding.code_ref && (
        <p className="text-xs text-slate-600">
          <span className="font-semibold">Requirement:</span> {finding.code_ref}
        </p>
      )}
      {finding.suggested_action && (
        <p className="rounded bg-slate-50 p-2 text-xs text-slate-700">
          <span className="font-semibold">Suggested Action:</span> {finding.suggested_action}
        </p>
      )}

      {(canFinalize || canFlagManual) && (
        <div className="space-y-2 border-t border-slate-100 pt-3">
          {editing && canFinalize && (
            <div className="space-y-2 rounded border border-slate-200 bg-slate-50 p-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[#142D4F]">
                  Edit Official Observation Wording (source evidence preserved)
                </span>
                <select
                  aria-label="Observation Severity"
                  value={draftSeverity}
                  onChange={(e) => setDraftSeverity(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                >
                  <option value="Critical">Critical</option>
                  <option value="Major">Major</option>
                  <option value="Minor">Minor</option>
                  <option value="Advisory">Advisory</option>
                </select>
              </div>
              <input
                aria-label="Observation Title"
                value={draftTitle}
                onChange={(e) => setDraftTitle(e.target.value)}
                className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold"
              />
              <textarea
                aria-label="Observation Description"
                value={draftText}
                onChange={(e) => setDraftText(e.target.value)}
                rows={3}
                className="w-full rounded border border-slate-300 bg-white p-2 text-xs"
              />
              <input
                aria-label="Suggested Action"
                value={draftAction}
                onChange={(e) => setDraftAction(e.target.value)}
                placeholder="Suggested remedial action..."
                className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
              />
            </div>
          )}

          <label htmlFor="officer-rationale" className="block text-xs font-semibold text-slate-600">
            Officer Rationale (required &ge; 10 chars for Reject / Clarification / Wording Edit / Manual Accept)
          </label>
          <textarea
            id="officer-rationale"
            value={rationale}
            onChange={(e) => setRationale(e.target.value)}
            rows={2}
            placeholder="Enter engineering verification notes, consultant query, or wording edit rationale..."
            className="w-full rounded border border-slate-300 p-2 text-sm focus:border-[#1F3864] focus:outline-none"
          />
          {errorMsg && (
            <p role="alert" className="text-xs font-medium text-red-700">
              {errorMsg}
            </p>
          )}
          <div className="flex flex-wrap gap-2">
            {canFinalize && (
              <>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => handleAction("Accepted")}
                  className="rounded bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
                >
                  Accept Finding
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => handleAction("Rejected")}
                  className="rounded bg-rose-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-800 disabled:opacity-50"
                >
                  Reject Finding
                </button>
              </>
            )}
            {finding.status !== "Clarification requested" && (
              <button
                type="button"
                disabled={busy}
                onClick={() => handleAction("Clarification requested")}
                className="rounded border border-amber-400 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100 disabled:opacity-50"
              >
                Request Clarification
              </button>
            )}
            {canFlagManual && finding.status !== "Needs manual verification" && (
              <button
                type="button"
                disabled={busy}
                onClick={() => handleAction("Needs manual verification")}
                className="rounded border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                Flag Manual Verification
              </button>
            )}
            {canFinalize && onEditObservation && (
              <button
                type="button"
                disabled={busy}
                onClick={editing ? handleSaveEdit : openEditForm}
                className="rounded border border-[#1F3864] px-3 py-1.5 text-xs font-semibold text-[#1F3864] hover:bg-slate-50 disabled:opacity-50"
              >
                {editing ? "Save Observation Wording" : "Edit Observation"}
              </button>
            )}
            {editing && (
              <button
                type="button"
                disabled={busy}
                onClick={() => setEditing(false)}
                className="rounded border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
              >
                Cancel Edit
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
