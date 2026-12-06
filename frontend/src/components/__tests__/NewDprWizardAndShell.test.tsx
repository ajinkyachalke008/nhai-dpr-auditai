import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { NewDprWizard } from "../NewDprWizard";
import { AppShell } from "../AppShell";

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
