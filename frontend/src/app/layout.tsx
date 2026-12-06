import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DPR-AuditAI — NHAI DPR Validation Workbench",
  description: "Evidence-Linked, Rule-Based Validation Assistant for NHAI DPR Review",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
