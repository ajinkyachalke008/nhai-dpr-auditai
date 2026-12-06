import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DisambiguationQueue } from "../DisambiguationQueue";
import type { UncertainMatchItem } from "@/lib/types";

const sampleMatches: UncertainMatchItem[] = [
  {
    match_id: "m1",
    source_record: {
      structure_type: "VUP",
      chainage_m: 121360,
      chainage_label: "121+360",
      chainage_basis: "design",
      side: "RHS",
    },
    candidate_structures: [
      {
        structure_id: "s1",
        canonical_key: "NH-753B:EXISTING:VUP:121325:LHS",
        chainage_m: 121325,
        chainage_label: "121+325",
        chainage_basis: "existing",
        side: "LHS",
        delta_m: 35,
      },
    ],
    uncertainty_reason: "missing_appendix_a4_cross_basis",
    confidence: 0.825,
    status: "pending",
    resolved_structure_id: null,
    officer_note: null,
  },
];

describe("DisambiguationQueue", () => {
  it("renders basis/side badges and allows officer linking", () => {
    const onResolve = vi.fn().mockResolvedValue(undefined);
    render(<DisambiguationQueue items={sampleMatches} userRole="reviewing_officer" onResolve={onResolve} />);

    expect(screen.getByText("121+360")).toBeInTheDocument();
    expect(screen.getByText("RHS")).toBeInTheDocument();
    expect(screen.getByText("NH-753B:EXISTING:VUP:121325:LHS")).toBeInTheDocument();

    fireEvent.click(screen.getByText("Link to Candidate"));
    expect(onResolve).toHaveBeenCalledWith("m1", "linked", "s1", "");
  });
});
