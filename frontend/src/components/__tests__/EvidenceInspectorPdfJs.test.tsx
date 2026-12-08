import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { EvidenceInspectorPdfJs } from "../EvidenceInspectorPdfJs";
import type { FindingItem } from "@/lib/types";
import * as apiClient from "@/lib/api-client";

const xlsxFinding: FindingItem = {
  finding_id: "f-xlsx",
  project_id: "p1",
  audit_run_id: "r1",
  rule_id: "ENG-B-ARITH-001",
  engine: "B",
  severity: "Critical",
  title: "BOQ Total mismatch",
  finding_text: "Recap total disagrees with sub-estimates.",
  boq_classification: "Confirmed arithmetic error",
  status: "Evidence verified",
  fingerprint: "fp1",
  chainage_m: null,
  doc_type: "boq",
  evidence_json: [
    {
      document_id: "doc-xlsx",
      document_name: "Cost_Estimate.xlsx",
      page: null,
      sheet_name: "RECAP",
      row: 12,
      value: 1500,
      table_or_element_ref: "RECAP row 12",
      unit: "INR",
      comparison_pair: { observed: 1500, expected_or_counterpart: 1000 },
      tolerance: { rule_operator: "==" },
      verification_mode: "numeric_match",
      bbox: null,
      quote: "Stated Total Civil = 1500",
      verified: true,
      verification_failure_reason: null,
    },
  ],
  code_ref: "MoRTH Recap",
  suggested_action: "Correct Recap total.",
  machine_generated: true,
  prior_finding_id: null,
  created_at: "2026-12-08T00:00:00Z",
};

describe("EvidenceInspectorPdfJs XLSX & DXF inspection", () => {
  it("renders XLSX spreadsheet evidence slice and highlights target row", async () => {
    const spy = vi.spyOn(apiClient, "inspectEvidence").mockResolvedValue({
      kind: "xlsx",
      document_id: "doc-xlsx",
      document_name: "Cost_Estimate.xlsx",
      sheet_name: "RECAP",
      available_sheets: ["RECAP"],
      target_row: 12,
      rows: [
        { row_num: 1, cells: ["Sr", "Particulars", "Amount"], is_header: true },
        { row_num: 12, cells: ["2", "Stated Total Civil", "1500"], is_header: false },
      ],
    });

    render(<EvidenceInspectorPdfJs projectId="p1" finding={xlsxFinding} documents={[]} />);
    await waitFor(() => expect(screen.getByText(/Highlighted Row #12/i)).toBeInTheDocument());
    expect(screen.getByText("Stated Total Civil")).toBeInTheDocument();
    spy.mockRestore();
  });

  it("renders DXF CAD vector SVG when evidence references a .dxf drawing", async () => {
    const dxfFinding: FindingItem = {
      ...xlsxFinding,
      finding_id: "f-dxf",
      rule_id: "ENG-A-CAD-001",
      engine: "A",
      evidence_json: [
        {
          ...xlsxFinding.evidence_json[0],
          document_name: "GAD_Bridge.dxf",
          sheet_name: null,
          row: null,
          table_or_element_ref: "DXF Layer CAD_STRUCT",
        },
      ],
    };

    const spy = vi.spyOn(apiClient, "inspectEvidence").mockResolvedValue({
      kind: "dxf",
      document_id: "doc-dxf",
      document_name: "GAD_Bridge.dxf",
      target_chainage_m: 121300,
      drawing: {
        filename: "GAD_Bridge.dxf",
        entity_count: 5,
        layers: [{ name: "CAD_STRUCT", entity_count: 5, color: 3 }],
        bounds: { min_x: 0, min_y: 0, max_x: 500, max_y: 200 },
        vector_paths: [{ layer: "CAD_STRUCT", closed: false, points: [[0, 0], [500, 100]] }],
        cad_annotations: [],
        detected_chainages_m: [121300],
        detected_structure_pins: [
          { text: "VUP @ 121+300", layer: "CAD_STRUCT", x: 250, y: 80, chainage_m: 121300, structure_hint: "VUP" },
        ],
      },
    });

    render(<EvidenceInspectorPdfJs projectId="p1" finding={dxfFinding} documents={[]} />);
    await waitFor(() => expect(screen.getByRole("img", { name: /DXF CAD evidence vector canvas/i })).toBeInTheDocument());
    expect(screen.getByText("VUP @ 121+300")).toBeInTheDocument();
    spy.mockRestore();
  });
});
