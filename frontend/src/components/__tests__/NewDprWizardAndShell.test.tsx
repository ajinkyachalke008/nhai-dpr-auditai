import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { NewDprWizard } from "../NewDprWizard";
import { AppShell } from "../AppShell";
import * as apiClient from "@/lib/api-client";

vi.mock("next/navigation", () => ({
  usePathname: () => "/projects",
  useRouter: () => ({ push: vi.fn() }),
}));

describe("NewDprWizard & AppShell", () => {
  it("guides through project info, categorized file upload validation, and review step", () => {
    render(
      <NewDprWizard
        existingProjects={[
          {
            project_id: "p0",
            code: "NH-753B",
            name: "Existing",
            project_type: "HAM",
            lane_upgrade: "2_TO_4_LANE",
            retention_days: 365,
            created_at: "2026-12-06T00:00:00Z",
          },
        ]}
        onComplete={vi.fn()}
      />
    );

    // Step 1 validation checks invalid retention & short code
    fireEvent.change(screen.getByLabelText(/Vault Retention \(Days\)/i), { target: { value: "10" } });
    expect(screen.getByText(/Retention must be 30–3650 days/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Continue to Upload DPR/i })).toBeDisabled();
    fireEvent.change(screen.getByLabelText(/Vault Retention \(Days\)/i), { target: { value: "365" } });

    expect(screen.getByText(/Start a New DPR Review/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Continue to Upload DPR/i }));

    // Upload valid Schedule PDF + unsupported .exe
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    expect(input).not.toBeNull();
    const pdf = new File(["%PDF-1.4"], "Schedule A.pdf", { type: "application/pdf" });
    const bad = new File(["bin"], "malware.exe", { type: "application/octet-stream" });
    fireEvent.change(input, { target: { files: [pdf, bad] } });

    expect(screen.getByText("Technical Schedules")).toBeInTheDocument();
    expect(screen.getByText("Schedule A.pdf")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/Unsupported file type skipped: malware\.exe/i);

    fireEvent.click(screen.getByRole("button", { name: /Review & Confirm/i }));
    expect(screen.getByText(/Create Vault, Encrypt & Run Verification/i)).toBeInTheDocument();
  });

  it("handles Step 4 failure without duplicate upload on retry and reaches Step 5 on completion", async () => {
    const createSpy = vi.spyOn(apiClient, "createProject").mockResolvedValue({
      project_id: "p-new",
      code: "NH-753B-PKG2",
      name: "Test Corridor",
      project_type: "HAM",
      lane_upgrade: "2_TO_4_LANE",
      retention_days: 365,
      created_at: "2026-12-06T00:00:00Z",
    });
    const uploadSpy = vi.spyOn(apiClient, "uploadDocumentsWithProgress").mockResolvedValue([]);
    const triggerSpy = vi
      .spyOn(apiClient, "triggerAudit")
      .mockRejectedValueOnce(new Error('{"detail":"Temporary queue timeout"}'))
      .mockResolvedValueOnce({
        run_id: "r-1",
        project_id: "p-new",
        status: "completed",
        progress_pct: 100,
        current_stage: "completed",
        error_detail: null,
        metrics_json: {},
        started_at: "2026-12-06T00:00:00Z",
        completed_at: "2026-12-06T00:00:01Z",
      });
    const summarySpy = vi.spyOn(apiClient, "getProjectSummary").mockResolvedValue({
      project: {
        project_id: "p-new",
        code: "NH-753B-PKG2",
        name: "Test Corridor",
        project_type: "HAM",
        lane_upgrade: "2_TO_4_LANE",
        retention_days: 365,
        created_at: "2026-12-06T00:00:00Z",
      },
      effective_role: "reviewing_officer",
      latest_run: null,
      severity_counts: {},
      total_active_findings: 7,
    });

    const onComplete = vi.fn();
    render(<NewDprWizard existingProjects={[]} onComplete={onComplete} />);
    fireEvent.click(screen.getByRole("button", { name: /Continue to Upload DPR/i }));

    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    fireEvent.change(input, {
      target: { files: [new File(["%PDF-1.4"], "Schedule A.pdf", { type: "application/pdf" })] },
    });
    fireEvent.click(screen.getByRole("button", { name: /Review & Confirm/i }));
    fireEvent.click(screen.getByRole("button", { name: /Create Vault, Encrypt & Run Verification/i }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Temporary queue timeout/i);
    });

    // Retry should NOT re-upload files or re-create project
    fireEvent.click(screen.getByRole("button", { name: /Retry/i }));
    await waitFor(() => {
      expect(screen.getByText(/Workspace Ready for Officer Review/i)).toBeInTheDocument();
    });
    expect(createSpy).toHaveBeenCalledTimes(1);
    expect(uploadSpy).toHaveBeenCalledTimes(1);
    expect(triggerSpy).toHaveBeenCalledTimes(2);
    expect(summarySpy).toHaveBeenCalledTimes(1);
    expect(screen.getByText(/Findings Detected: 7/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Open DPR Verification Overview/i }));
    expect(onComplete).toHaveBeenCalledWith(expect.objectContaining({ project_id: "p-new" }));

    vi.restoreAllMocks();
  });

  it("renders AppShell grouped navigation and toggles sidebar collapse", () => {
    render(
      <AppShell projectId="p0" projectCode="NH-753B" heading="DPR Verification Overview">
        <div>Body</div>
      </AppShell>
    );
    expect(screen.getByText("WORKSPACE")).toBeInTheDocument();
    expect(screen.getByText("DPR REVIEW")).toBeInTheDocument();
    expect(screen.getByText("EVIDENCE & GOVERNANCE")).toBeInTheDocument();
    expect(screen.getByText("Corridor Map")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Collapse sidebar" }));
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toBeInTheDocument();
  });
});
