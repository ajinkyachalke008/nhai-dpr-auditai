import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { NhaiComplianceSection } from "../NhaiComplianceSection";
import type { NhaiComplianceAudit } from "@/lib/types";

const sampleAudit: NhaiComplianceAudit = {
  audit_title: "DPR-AuditAI — NHAI Innovation Hackathon 8.0 Compliance Audit",
  team: "NextGenX",
  verification_date: "2026-12-08",
  disclaimer: "Independent technical verification. Not an official NHAI certification.",
  summary: {
    total_requirements: 5,
    yes_count: 1,
    no_count: 4,
    partially_implemented_count: 4,
    not_verified_count: 0,
    characteristics_yes_count: 1,
    characteristics_total: 4,
    demo_yes_count: 1,
    demo_total: 2,
  },
  requirements: [
    {
      id: "REQ-1",
      title: "Automated Information Extraction",
      official_requirement: "Extract reports, schedules, drawings, GADs, BOQs, cost estimates.",
      primary_status: "NO",
      display_status: "NO — PARTIALLY IMPLEMENTED",
      implementation_description: "PyMuPDF + openpyxl + conditional ezdxf.",
      sub_requirements: [
        { name: "1. DPR report text extraction", status: "NO — PARTIALLY IMPLEMENTED", detail: "Text extracted." },
      ],
      supported_formats: [".pdf", ".xlsx"],
      unsupported_formats: [".dwg"],
      source_references: ["backend/dpr_auditai/intel/router.py"],
      test_evidence: ["backend/tests/test_intel_router_and_extractors.py"],
      last_verification_date: "2026-12-08",
      known_limitations: ["PDF drawings skip tables."],
      missing_functionality: ["PDF GAD extraction missing."],
    },
    {
      id: "REQ-5",
      title: "Automated Generation of Review Observations",
      official_requirement: "Generate structured observations with evidence.",
      primary_status: "YES",
      display_status: "YES — IMPLEMENTED AND VERIFIED",
      implementation_description: "7-point verifier + Finding persistence.",
      sub_requirements: [
        { name: "1. Unique ID & severity", status: "YES — IMPLEMENTED AND VERIFIED", detail: "Implemented." },
      ],
      source_references: ["backend/dpr_auditai/verifier/seven_point.py"],
      test_evidence: ["backend/tests/test_api_end_to_end.py"],
      last_verification_date: "2026-12-08",
      known_limitations: [],
      missing_functionality: [],
    },
  ],
  characteristics: [
    {
      id: "CHAR-A",
      title: "A. Evidence Traceability",
      primary_status: "NO",
      display_status: "NO — PARTIALLY IMPLEMENTED",
      summary: "PDF.js bbox viewer works; XLSX lacks interactive viewer.",
      source_references: ["frontend/src/components/EvidenceInspectorPdfJs.tsx"],
      test_evidence: ["backend/tests/test_corridor_and_export_seal.py"],
      known_limitations: ["No interactive XLSX cell highlight."],
      missing_functionality: ["XLSX/DXF visual inspector."],
    },
  ],
  demo_requirements: [
    {
      id: "DEMO-1",
      title: "Prototype Demonstration 1 — Technical Schedule Validation",
      primary_status: "YES",
      display_status: "YES — IMPLEMENTED AND VERIFIED",
      summary: "Demonstrates schedule validation on uploaded bundles.",
      verified_capabilities: ["Schedule A/B checks"],
      limitations: ["Synthetic sample seeder"],
    },
  ],
  recommended_fixes: [
    {
      priority: "Critical for hackathon submission",
      item: "Fix skipped-rule reporting",
      detail: "Distinguish skipped rules from passing rules.",
    },
  ],
  verified_test_runs: [
    { suite: "Backend pytest", command: "pytest", result: "28 passed, 1 skipped" },
  ],
};

describe("NhaiComplianceSection", () => {
  it("renders honest compliance summary, switches requirement verification view, and displays characteristics and demo sections", () => {
    render(<NhaiComplianceSection audit={sampleAudit} />);

    expect(screen.getByText("NHAI Problem Statement Compliance")).toBeInTheDocument();
    expect(screen.getByText("Export Audit Report (.md)")).toBeInTheDocument();
    expect(screen.getByText(/PDF GAD extraction missing\./)).toBeInTheDocument();
    expect(screen.getByText("A. Evidence Traceability")).toBeInTheDocument();
    expect(screen.getByText("Prototype Demonstration 1 — Technical Schedule Validation")).toBeInTheDocument();

    fireEvent.click(screen.getByText("Automated Generation of Review Observations"));
    expect(screen.getByText(/7-point verifier \+ Finding persistence\./)).toBeInTheDocument();
    expect(screen.getByText("No missing functionality for this requirement.")).toBeInTheDocument();
  });
});
