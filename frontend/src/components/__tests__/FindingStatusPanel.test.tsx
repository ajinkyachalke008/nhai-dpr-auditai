import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { FindingStatusPanel } from "../FindingStatusPanel";
import type { FindingItem } from "@/lib/types";

const baseFinding: FindingItem = {
  finding_id: "f1",
  project_id: "p1",
  audit_run_id: "r1",
  rule_id: "ENG-B-ARITH-001",
  engine: "B",
  severity: "Critical",
  title: "BOQ Sub-estimate sum mismatch",
  finding_text: "Sub-estimates do not match civil total.",
  boq_classification: "Confirmed arithmetic error",
  status: "Evidence verified",
  fingerprint: "abc123",
  chainage_m: null,
  doc_type: "boq",
  evidence_json: [],
  code_ref: "MoRTH Recap",
  suggested_action: "Reconcile totals.",
  machine_generated: true,
  prior_finding_id: null,
  created_at: "2026-12-05T00:00:00Z",
};

describe("FindingStatusPanel", () => {
  it("blocks short rejection rationale and hides Accept/Reject for reviewer role", async () => {
    const onTransition = vi.fn().mockResolvedValue(undefined);
    const { rerender } = render(
      <FindingStatusPanel finding={baseFinding} userRole="reviewer" onTransition={onTransition} />
    );
    expect(screen.getByText("Confirmed arithmetic error")).toBeInTheDocument();
    expect(screen.queryByText("Accept Finding")).not.toBeInTheDocument();
    expect(screen.queryByText("Reject Finding")).not.toBeInTheDocument();

    rerender(
      <FindingStatusPanel finding={baseFinding} userRole="reviewing_officer" onTransition={onTransition} />
    );
    fireEvent.click(screen.getByText("Reject Finding"));
    expect(screen.getByRole("alert")).toHaveTextContent("at least 10 characters");
    expect(onTransition).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText(/Officer Rationale/i), {
      target: { value: "Verified duplicate line item does not affect total" },
    });
    fireEvent.click(screen.getByText("Reject Finding"));
    await waitFor(() =>
      expect(onTransition).toHaveBeenCalledWith(
        "f1",
        "Rejected",
        "Verified duplicate line item does not affect total"
      )
    );
  });

  it("supports Request Clarification and officer Edit Observation wording", async () => {
    const onTransition = vi.fn().mockResolvedValue(undefined);
    const onEditObservation = vi.fn().mockResolvedValue(undefined);

    render(
      <FindingStatusPanel
        finding={baseFinding}
        userRole="reviewing_officer"
        onTransition={onTransition}
        onEditObservation={onEditObservation}
      />
    );

    // Clarification requires >= 10 char rationale
    fireEvent.click(screen.getByText("Request Clarification"));
    expect(screen.getByRole("alert")).toHaveTextContent("at least 10 characters");

    fireEvent.change(screen.getByLabelText(/Officer Rationale/i), {
      target: { value: "Consultant to submit revised GST breakdown sheet" },
    });
    fireEvent.click(screen.getByText("Request Clarification"));
    await waitFor(() =>
      expect(onTransition).toHaveBeenCalledWith(
        "f1",
        "Clarification requested",
        "Consultant to submit revised GST breakdown sheet"
      )
    );

    // Edit observation wording
    fireEvent.click(screen.getByText("Edit Observation"));
    fireEvent.change(screen.getByLabelText("Observation Title"), {
      target: { value: "Updated Official NHAI Title" },
    });
    fireEvent.change(screen.getByLabelText(/Officer Rationale/i), {
      target: { value: "Standardized terminology for DPC minutes" },
    });
    fireEvent.click(screen.getByText("Save Observation Wording"));
    await waitFor(() =>
      expect(onEditObservation).toHaveBeenCalledWith(
        "f1",
        expect.objectContaining({
          title: "Updated Official NHAI Title",
          rationale: "Standardized terminology for DPC minutes",
        })
      )
    );
  });
});
