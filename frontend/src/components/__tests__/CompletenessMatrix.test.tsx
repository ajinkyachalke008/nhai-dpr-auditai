import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CompletenessMatrix } from "../CompletenessMatrix";
import type { CompletenessCheckItem, DocumentItem } from "@/lib/types";

const sampleChecks: CompletenessCheckItem[] = [
  {
    check_id: "c1",
    required_item_key: "schedule_a",
    display_name: "Schedule-A",
    is_conditional: false,
    state: "Found and successfully processed",
    matched_document_id: "d1",
    reason: "Authoritative R4 processed with 5 extracted fact(s)",
    checked_at: "2026-12-05T00:00:00Z",
  },
  {
    check_id: "c2",
    required_item_key: "soil_report",
    display_name: "Soil Investigation",
    is_conditional: true,
    state: "Missing",
    matched_document_id: null,
    reason: "No document uploaded",
    checked_at: "2026-12-05T00:00:00Z",
  },
  {
    check_id: "c3",
    required_item_key: "traffic_report",
    display_name: "Traffic Survey Report",
    is_conditional: true,
    state: "Present but not verified",
    matched_document_id: "d2",
    reason: "Document readable, but 0 verified domain facts were extracted",
    checked_at: "2026-12-05T00:00:00Z",
  },
  {
    check_id: "c4",
    required_item_key: "boq",
    display_name: "Cost Estimate / BOQ Workbook",
    is_conditional: false,
    state: "Processing failed",
    matched_document_id: "d3",
    reason: "Workbook processing failed",
    checked_at: "2026-12-05T00:00:00Z",
  },
];

const sampleDocs: DocumentItem[] = [
  {
    document_id: "d1",
    project_id: "p1",
    doc_name: "Schedule A R4.pdf",
    doc_type: "schedule_a",
    revision_number: "R4",
    revision_seq: 4,
    issue_date: null,
    status: "approved",
    road_section: null,
    package_name: null,
    sha256: "a".repeat(64),
    mime_type: "application/pdf",
    byte_size: 1024,
    page_count: 19,
    is_authoritative: true,
    supersedes_document_id: "d0",
    created_at: "2026-12-05T00:00:00Z",
  },
  {
    document_id: "d0",
    project_id: "p1",
    doc_name: "Schedule A R1.pdf",
    doc_type: "schedule_a",
    revision_number: "R1",
    revision_seq: 1,
    issue_date: null,
    status: "submitted",
    road_section: null,
    package_name: null,
    sha256: "b".repeat(64),
    mime_type: "application/pdf",
    byte_size: 1024,
    page_count: 19,
    is_authoritative: false,
    supersedes_document_id: null,
    created_at: "2026-12-05T00:00:00Z",
  },
];

describe("CompletenessMatrix", () => {
  it("renders states and exposes authority override only to reviewing_officer/admin", () => {
    const onOverride = vi.fn();
    const { rerender } = render(
      <CompletenessMatrix
        checks={sampleChecks}
        documents={sampleDocs}
        userRole="reviewer"
        onOverrideAuthority={onOverride}
      />
    );
    expect(screen.getByText("Found and successfully processed")).toBeInTheDocument();
    expect(screen.getByText("Present but not verified")).toBeInTheDocument();
    expect(screen.getByText("Processing failed")).toBeInTheDocument();
    expect(screen.getByText("Missing")).toBeInTheDocument();
    expect(screen.queryByText("Make Authoritative")).not.toBeInTheDocument();

    rerender(
      <CompletenessMatrix
        checks={sampleChecks}
        documents={sampleDocs}
        userRole="reviewing_officer"
        onOverrideAuthority={onOverride}
      />
    );
    const btn = screen.getByText("Make Authoritative");
    fireEvent.click(btn);
    expect(onOverride).toHaveBeenCalledWith("d0");
  });
});
