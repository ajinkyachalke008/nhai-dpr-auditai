# DPR-AuditAI Frontend (Next.js 15 + PDF.js)

NHAI Reviewing Officer web workbench built with Next.js 15 App Router, React 19, TypeScript (strict), Tailwind CSS v4, and `pdfjs-dist` (`4.10.38`) with HTTP `206` byte-range streaming against the encrypted backend vault.

> See the root overview at [`../README.md`](../README.md).

---

## Routes & Officer Workflows

```mermaid
flowchart LR
    LOGIN["/login<br/>Argon2id + JWT Auth"] --> PROJ["/projects<br/>Project Creation & Encrypted Upload"]
    PROJ --> REV["/projects/[id]/review<br/>Split-View PDF.js Evidence Inspector"]
    PROJ --> COMP["/projects/[id]/completeness<br/>Completeness Matrix & Authority Overrides"]
    PROJ --> DIS["/projects/[id]/disambiguation<br/>Canonical Structure Candidate Merge/Split"]
    PROJ --> COR["/projects/[id]/corridor<br/>Chainage SLD + Offline KMZ Map"]
    PROJ --> EXP["/projects/[id]/exports<br/>DOCX / XLSX / PDF Crops + SHA-256 Seal"]
    PROJ --> EVAL["/admin/evaluation<br/>Isolated Ground Truth Accuracy Dashboard"]
```

| Route | View File | Key Capabilities |
| :--- | :--- | :--- |
| `/login` | [`src/app/login/page.tsx`](src/app/login/page.tsx) | Sign in with NHAI officer/reviewer/admin credentials |
| `/projects` | [`src/app/projects/page.tsx`](src/app/projects/page.tsx) | Create highway project (`HAM` / `EPC` / `Item Rate`), upload bundles, start audit & poll progress |
| `/projects/[id]/review` | [`src/app/projects/[id]/review/page.tsx`](src/app/projects/[id]/review/page.tsx) | Split-view PDF.js canvas + finding list + RBAC status transitions with mandatory rejection rationale |
| `/projects/[id]/completeness` | [`src/app/projects/[id]/completeness/page.tsx`](src/app/projects/[id]/completeness/page.tsx) | Package completeness table + manual document authority precedence overrides |
| `/projects/[id]/disambiguation` | [`src/app/projects/[id]/disambiguation/page.tsx`](src/app/projects/[id]/disambiguation/page.tsx) | Side-by-side resolution of ambiguous structure chainage matches |
| `/projects/[id]/corridor` | [`src/app/projects/[id]/corridor/page.tsx`](src/app/projects/[id]/corridor/page.tsx) | Interactive 1D Chainage SLD (TCS gaps, curves, structures, findings) & offline SVG KMZ map |
| `/projects/[id]/exports` | [`src/app/projects/[id]/exports/page.tsx`](src/app/projects/[id]/exports/page.tsx) | 5-format downloads with cropped proof thumbnails, live SHA-256 Sign-Off Seal preview & `AuditLog` table |
| `/admin/evaluation` | [`src/app/admin/evaluation/page.tsx`](src/app/admin/evaluation/page.tsx) | Ground-truth precision, recall, F1, and evidence verification scorecard |

---

## Core UI Components

- [`EvidenceInspectorPdfJs.tsx`](src/components/EvidenceInspectorPdfJs.tsx): Streams source PDFs via `HTTP 206` range requests (`disableAutoFetch: true`, `disableStream: false`) and draws normalized bounding-box overlays over cited cells/clauses alongside server-rendered evidence crops.
- [`FindingStatusPanel.tsx`](src/components/FindingStatusPanel.tsx): Enforces officer-only `Accepted` / `Rejected` controls and >=10-character rationale validation in the UI matching backend [`state_machine.py`](../backend/dpr_auditai/lifecycle/state_machine.py).
- [`CompletenessMatrix.tsx`](src/components/CompletenessMatrix.tsx): Visualizes required DPR documents (`Found`, `Present (Not Verified)`, `Unreadable`, `Missing`, `Not Applicable`).
- [`CorridorStripViewer.tsx`](src/components/CorridorStripViewer.tsx): SVG Straight-Line Diagram plotting chainages, TCS gaps, curves, structures, and deep-linked finding pins alongside an air-gapped KMZ polyline viewer.
- [`DisambiguationQueue.tsx`](src/components/DisambiguationQueue.tsx): Interactive confirmation/rejection queue for uncertain cross-document structure links.
- [`AuditTrailTable.tsx`](src/components/AuditTrailTable.tsx): Displays immutable project audit events.
- [`api-client.ts`](src/lib/api-client.ts): Typed REST client (default API base `http://127.0.0.1:8000/api/v1`, configurable via `NEXT_PUBLIC_API_BASE`).

---

## Commands & Verification

```bash
cd frontend
npm install

# Type-check, lint, and component unit tests (Vitest + Testing Library)
npx tsc --noEmit
npm run lint
npm run test

# Production build & server
npm run build
npm run start -- -p 3000 -H 127.0.0.1
```

Component tests live in [`src/components/__tests__/`](src/components/__tests__/FindingStatusPanel.test.tsx) (`CompletenessMatrix.test.tsx`, `CorridorStripViewer.test.tsx`, `DisambiguationQueue.test.tsx`, `FindingStatusPanel.test.tsx`).
