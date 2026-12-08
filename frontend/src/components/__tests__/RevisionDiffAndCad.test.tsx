import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import * as apiClient from "@/lib/api-client";
import type { CorridorData } from "@/lib/types";
import { DxfCadPreview } from "../corridor/DxfCadPreview";
import { RevisionsDiffPanel } from "../RevisionsDiffPanel";

const sampleDxfCorridor: CorridorData = {
  project_id: "p-dxf",
  project_code: "NH-753B",
  extent: { start_m: 116670, end_m: 172900 },
  design_length_km: 56.23,
  stated_length_km: 56.355,
  kmz_length_km: 0,
  tcs_intervals: [],
  tcs_gaps: [],
  kmz_tracks: [],
  kmz_markers: [],
  dxf_drawings: [
    {
      filename: "GAD_Alignment_R1.dxf",
      entity_count: 3,
      layers: [
        { name: "CL_ALIGN", entity_count: 1, color: 5 },
        { name: "CAD_STRUCT", entity_count: 2, color: 3 },
      ],
      bounds: { min_x: 0, min_y: 0, max_x: 500, max_y: 120 },
      vector_paths: [
        { layer: "CL_ALIGN", closed: false, points: [[0, 0], [500, 120]] },
      ],
      cad_annotations: [
        { text: "VUP @ 121+300", layer: "CAD_STRUCT", x: 100, y: 20, chainage_m: 121300, structure_hint: "VUP" },
      ],
      detected_chainages_m: [121300],
      detected_structure_pins: [
        { text: "VUP @ 121+300", layer: "CAD_STRUCT", x: 100, y: 20, chainage_m: 121300, structure_hint: "VUP" },
      ],
    },
  ],
  curves_summary: { total_hcurves: 0, total_vcurves: 0, flagged_curves: [] },
  structures: [],
  findings: [],
};

describe("DXF CAD Preview & Revision Diff Workbench", () => {
  it("renders DXF CAD vector polylines, layer toggles, and syncs chainage on pin click", () => {
    const onSelect = vi.fn();
    render(<DxfCadPreview corridor={sampleDxfCorridor} onSelectChainage={onSelect} />);

    expect(screen.getByText(/GAD_Alignment_R1\.dxf · 3 entity\(s\) · 2 layer\(s\)/i)).toBeInTheDocument();
    expect(screen.getByLabelText("CAD vector geometry for GAD_Alignment_R1.dxf")).toBeInTheDocument();

    const pinLabel = screen.getByText("VUP @ 121+300");
    fireEvent.click(pinLabel);
    expect(onSelect).toHaveBeenCalledWith(121300);

    fireEvent.click(screen.getByRole("button", { name: /CL_ALIGN \(1\)/i }));
    expect(document.querySelectorAll("polyline").length).toBe(0);
  });

  it("renders Run-vs-Run diff summary, resolved/new/persistent findings, and document changes", async () => {
    vi.spyOn(apiClient, "listAuditRuns").mockResolvedValue([
      {
        run_id: "run-22222222",
        project_id: "p-1",
        status: "completed",
        progress_pct: 100,
        current_stage: "completed",
        error_detail: null,
        started_at: "2026-12-08T10:00:00Z",
        completed_at: "2026-12-08T10:00:10Z",
        findings_total: 6,
        structures_linked: 55,
        civil_cost_inr: 7900795909,
        total_a_inr: 7979803868,
        design_length_km: 56.23,
        tcs_segments_count: 10,
        dxf_entities_total: 3,
        authoritative_doc_count: 7,
      },
      {
        run_id: "run-11111111",
        project_id: "p-1",
        status: "completed",
        progress_pct: 100,
        current_stage: "completed",
        error_detail: null,
        started_at: "2026-12-07T10:00:00Z",
        completed_at: "2026-12-07T10:00:10Z",
        findings_total: 7,
        structures_linked: 55,
        civil_cost_inr: 7800795909,
        total_a_inr: 7879803868,
        design_length_km: 56.23,
        tcs_segments_count: 10,
        dxf_entities_total: 0,
        authoritative_doc_count: 6,
      },
    ]);

    vi.spyOn(apiClient, "getAuditDiff").mockResolvedValue({
      base_run: {
        run_id: "run-11111111",
        project_id: "p-1",
        status: "completed",
        progress_pct: 100,
        current_stage: "completed",
        error_detail: null,
        started_at: "2026-12-07T10:00:00Z",
        completed_at: "2026-12-07T10:00:10Z",
        findings_total: 7,
        structures_linked: 55,
        civil_cost_inr: 7800795909,
        total_a_inr: 7879803868,
        design_length_km: 56.23,
        tcs_segments_count: 10,
        dxf_entities_total: 0,
        authoritative_doc_count: 6,
      },
      target_run: {
        run_id: "run-22222222",
        project_id: "p-1",
        status: "completed",
        progress_pct: 100,
        current_stage: "completed",
        error_detail: null,
        started_at: "2026-12-08T10:00:00Z",
        completed_at: "2026-12-08T10:00:10Z",
        findings_total: 6,
        structures_linked: 55,
        civil_cost_inr: 7900795909,
        total_a_inr: 7979803868,
        design_length_km: 56.23,
        tcs_segments_count: 10,
        dxf_entities_total: 3,
        authoritative_doc_count: 7,
      },
      resolved_findings: [
        {
          finding_id: "f-res",
          rule_id: "ENG-A-CONS-004",
          engine: "A",
          severity: "Major",
          title: "TCS schedule gap fixed in R5",
          live_status: "resolved_by_revision",
          fingerprint: "res-1",
          chainage_m: 116670,
        },
      ],
      new_findings: [
        {
          finding_id: "f-new",
          rule_id: "ENG-A-CAD-001",
          engine: "A",
          severity: "Major",
          title: "DXF CAD structure callout absent from Schedule-A/B inventories",
          status: "Evidence verified",
          fingerprint: "new-1",
          chainage_m: 199900,
        },
      ],
      persistent_findings: [
        {
          finding_id: "f-per",
          rule_id: "ENG-A-COMP-001",
          engine: "A",
          severity: "Major",
          title: "Appendix A-IV empty",
          base_status: "Accepted",
          target_status: "Accepted",
          verdict_preserved: true,
          fingerprint: "per-1",
          chainage_m: null,
        },
      ],
      document_changes: [
        {
          doc_type: "dxf",
          change_type: "added",
          base_doc_name: null,
          base_revision: null,
          target_doc_name: "GAD_Alignment_R1.dxf",
          target_revision: "R1",
        },
      ],
      metric_deltas: {
        resolved_count: 1,
        new_count: 1,
        persistent_count: 1,
        findings_delta: 0,
        civil_cost_delta_inr: 100000000,
      },
    });

    render(
      <RevisionsDiffPanel
        projectId="p-1"
        userRole="reviewing_officer"
        onReauditComplete={vi.fn()}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/Resolved Findings \(1\)/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/TCS schedule gap fixed in R5/i)).toBeInTheDocument();
    expect(screen.getByText(/DXF CAD structure callout absent/i)).toBeInTheDocument();
    expect(screen.getByText(/Verdict Preserved \(Accepted\)/i)).toBeInTheDocument();
    expect(screen.getByText(/GAD_Alignment_R1\.dxf \(R1\)/i)).toBeInTheDocument();

    vi.restoreAllMocks();
  });
});
