import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { CorridorStripViewer } from "../CorridorStripViewer";
import type { CorridorData } from "@/lib/types";

const sampleCorridor: CorridorData = {
  project_id: "proj-1",
  project_code: "NH-753B",
  extent: { start_m: 116670, end_m: 172900 },
  design_length_km: 56.23,
  stated_length_km: 56.355,
  kmz_length_km: 56.18,
  tcs_intervals: [{ start_m: 136100, end_m: 170823, label: "TCS-I" }],
  tcs_gaps: [{ start_m: 116670, end_m: 136100, length_m: 19430 }],
  kmz_tracks: [
    {
      name: "NH-753B Main Track",
      length_km: 56.18,
      points: [
        [73.55, 21.52],
        [73.75, 21.65],
      ],
    },
  ],
  kmz_markers: [{ name: "Sagbara Start", lon: 73.55, lat: 21.52 }],
  curves_summary: {
    total_hcurves: 100,
    total_vcurves: 130,
    flagged_curves: [
      { curve_no: "HC-12", start_m: 141000, end_m: 141200, radius_m: 180, min_radius_m: 230, speed_kmh: 65 },
    ],
  },
  structures: [
    {
      structure_id: "s-1",
      canonical_key: "PUP@122+500:DESIGN:BOTH",
      structure_type: "PUP",
      chainage_m: 122500,
      start_chainage_m: null,
      end_chainage_m: null,
      chainage_basis: "DESIGN",
      side: "BOTH",
      direction: "UNKNOWN",
      engineering_details: {},
    },
  ],
  findings: [
    {
      finding_id: "f-101",
      rule_id: "ENG-A-COMP-003",
      engine: "A",
      severity: "Major",
      status: "Evidence verified",
      title: "PUP built with unscheduled clearance",
      chainage_m: 122500,
    },
  ],
};

describe("CorridorStripViewer", () => {
  it("renders chainage SLD, KMZ geo plot, and links selected finding to review page", () => {
    render(<CorridorStripViewer projectId="proj-1" corridor={sampleCorridor} />);
    expect(screen.getByText(/Chainage Straight-Line Diagram \(SLD\) — NH-753B/i)).toBeInTheDocument();
    expect(screen.getByText(/KMZ Haversine Length: 56\.180 km/i)).toBeInTheDocument();
    expect(screen.getByLabelText("Highway chainage straight-line diagram")).toBeInTheDocument();
    expect(screen.getByLabelText("Offline KMZ alignment geo plot")).toBeInTheDocument();

    const findingDiamond = document.querySelector("polygon");
    expect(findingDiamond).not.toBeNull();
    if (findingDiamond) fireEvent.click(findingDiamond);
    const reviewLink = screen.getByRole("link", { name: /Open Evidence Inspector/i });
    expect(reviewLink).toHaveAttribute("href", "/projects/proj-1/review?findingId=f-101");

    // Verify basis & severity filters and TCS gap click
    expect(screen.getAllByText("116+670").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText("172+900").length).toBeGreaterThanOrEqual(2);
    fireEvent.click(screen.getByRole("button", { name: "EXISTING Basis" }));
    expect(document.querySelectorAll("circle").length).toBe(1); // Only KMZ marker circle remains when Design structure filtered out
    fireEvent.change(screen.getByLabelText("Severity filter"), { target: { value: "Critical" } });
    expect(document.querySelectorAll("polygon").length).toBe(0);
    const tcsGapRect = document.querySelector('rect[fill="#EF4444"]');
    expect(tcsGapRect).not.toBeNull();
    if (tcsGapRect) fireEvent.click(tcsGapRect);
    expect(screen.getByText(/Uncovered TCS Gap:/i)).toBeInTheDocument();
  });
});
