import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { CorridorData } from "@/lib/types";
import { AlignmentProfileChart } from "../corridor/AlignmentProfileChart";
import { OverviewCorridorRibbon } from "../corridor/OverviewCorridorRibbon";
import { StructureClearanceDiagram } from "../corridor/StructureClearanceDiagram";
import { TcsCrossSectionBlueprint } from "../corridor/TcsCrossSectionBlueprint";

const richCorridor: CorridorData = {
  project_id: "p-1",
  project_code: "NH-753B",
  extent: { start_m: 116670, end_m: 172900 },
  existing_extent: { start_m: 116670, end_m: 173025 },
  design_length_km: 56.23,
  stated_length_km: 56.355,
  kmz_length_km: 0,
  tcs_intervals: [
    {
      start_m: 136100,
      end_m: 143000,
      label: "TCS-2",
      length_m: 6900,
      lane_config: "4-Lane",
      terrain: "Plain",
      tcs_type: "4-Lane Divided",
    },
  ],
  tcs_gaps: [{ start_m: 116670, end_m: 136100, length_m: 19430 }],
  road_tables: [
    {
      kind: "SERVICE_ROAD",
      start_m: 140000,
      end_m: 143165,
      length_m: 3165,
      width_m: 7.5,
      side: "RHS",
      remark: "RHS",
    },
    {
      kind: "SEPARATOR",
      start_m: 140000,
      end_m: 143405,
      length_m: 3405,
      width_m: 1.5,
      side: "RHS",
      remark: "RHS",
    },
  ],
  clearance_spec: [
    { structure_type: "VUP", min_vertical_m: 5.5, min_horizontal_m: 20 },
    { structure_type: "LVUP", min_vertical_m: 4.0, min_horizontal_m: 12 },
  ],
  kmz_tracks: [],
  kmz_markers: [],
  curves_summary: {
    total_hcurves: 2,
    total_vcurves: 2,
    flagged_curves: [
      { curve_no: "SC-1", start_m: 131200, end_m: 131600, radius_m: null, min_radius_m: null, speed_kmh: null },
    ],
    hcurves: [
      { curve_no: "HC-1", ctype: "Curve", start_m: null, end_m: null, radius_m: 475, min_radius_m: 400, length_m: 230, speed_kmh: 100, code_table: "IRC:SP:84-2019", compliant: true },
      { curve_no: "HC-2", ctype: "Curve", start_m: 131200, end_m: 131600, radius_m: 210, min_radius_m: 400, length_m: 180, speed_kmh: 70, code_table: "IRC:SP:84-2019", compliant: false },
    ],
    vcurves: [
      { station: "123+500", chainage_m: 123500, ctype: "crest", k_value: 55, required_k: 45, speed_kmh: 100, sight: "SSD", length_m: 160, compliant: true },
      { station: "145+000", chainage_m: 145000, ctype: "sag", k_value: 42, required_k: 35, speed_kmh: 100, sight: "SSD", length_m: 160, compliant: true },
    ],
  },
  structures: [
    {
      structure_id: "vup-1",
      canonical_key: "NH-753B:DESIGN:VUP:142800:UNKNOWN",
      structure_type: "VUP",
      chainage_m: 142800,
      start_chainage_m: null,
      end_chainage_m: null,
      chainage_basis: "design",
      side: "UNKNOWN",
      direction: "UNKNOWN",
      engineering_details: { clearance_m: 5.5 },
    },
    {
      structure_id: "pup-1",
      canonical_key: "NH-753B:DESIGN:PUP:123250:UNKNOWN",
      structure_type: "PUP",
      chainage_m: 123250,
      start_chainage_m: null,
      end_chainage_m: null,
      chainage_basis: "design",
      side: "UNKNOWN",
      direction: "UNKNOWN",
      engineering_details: { clearance_m: 3.0, width_m: 11.0 },
    },
    {
      structure_id: "pup-2",
      canonical_key: "NH-753B:DESIGN:PUP:155250:UNKNOWN",
      structure_type: "PUP",
      chainage_m: 155250,
      start_chainage_m: null,
      end_chainage_m: null,
      chainage_basis: "design",
      side: "UNKNOWN",
      direction: "UNKNOWN",
      engineering_details: { clearance_m: 3.0, width_m: 30.0 },
    },
  ],
  findings: [],
};

describe("Geometry & Chainage Visual Components", () => {
  it("renders real TCS cross-section blueprint inside covered span and deficit warning inside gap", () => {
    const { rerender } = render(
      <TcsCrossSectionBlueprint corridor={richCorridor} selectedChainageM={141000} />
    );
    expect(screen.getByText(/TCS-2 · 4-Lane · Plain/i)).toBeInTheDocument();
    expect(screen.getByText(/RHS Service 7\.50m/i)).toBeInTheDocument();
    expect(screen.getByText(/1\.50m/i)).toBeInTheDocument();

    rerender(<TcsCrossSectionBlueprint corridor={richCorridor} selectedChainageM={125000} />);
    expect(screen.getByText(/NO ASSIGNED TCS — DEFICIT ZONE/i)).toBeInTheDocument();
  });

  it("renders HCR/VCR alignment curves and synchronizes chainage selection", () => {
    const onSelect = vi.fn();
    render(
      <AlignmentProfileChart
        corridor={richCorridor}
        selectedChainageM={123500}
        onSelectChainage={onSelect}
      />
    );
    expect(screen.getByText(/2 Horizontal Curve\(s\) & 2 Vertical Crest\/Sag Curve\(s\)/i)).toBeInTheDocument();
    const pviEl = document.querySelector('svg[aria-label="Vertical curve Crest and Sag profile along chainage"] g');
    expect(pviEl).not.toBeNull();
    if (pviEl) fireEvent.click(pviEl);
    expect(onSelect).toHaveBeenCalledWith(123500);
  });

  it("renders underpass clearances, unscheduled PUP flag, PUP widths, and overview ribbon", () => {
    const onSelect = vi.fn();
    const onOpen = vi.fn();
    render(
      <>
        <StructureClearanceDiagram corridor={richCorridor} onSelectChainage={onSelect} />
        <OverviewCorridorRibbon corridor={richCorridor} onOpenCorridor={onOpen} />
      </>
    );
    expect(screen.getByText(/Unscheduled in §2\.6\.2/i)).toBeInTheDocument();
    expect(screen.getByText(/11m – 30m/i)).toBeInTheDocument();
    expect(screen.getByText(/12% TCS Covered/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Open Corridor SLD/i }));
    expect(onOpen).toHaveBeenCalledTimes(1);
  });
});
