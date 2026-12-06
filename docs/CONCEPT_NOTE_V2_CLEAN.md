# DPR-AuditAI — Concept Note (Cleaned Submission Draft)

**Product Positioning:** *DPR-AuditAI — An Evidence-Linked, Rule-Based Validation Assistant for NHAI DPR Review*
**Team:** Team NextGenX (Ajinkya)
**Target Submission:** NHAI Innovation Hackathon 8.0 · 7 December 2026

## 1. Architecture Overview (Qdrant, Celery/RQ & MCP Deferred)

- **Frontend:** Next.js 15 (App Router, TypeScript strict) + Tailwind CSS + PDF.js (`HTTP 206` byte-range streaming + bounding-box canvas overlay)
- **Backend:** Python 3.12 + FastAPI + Uvicorn, PyMuPDF + `pdfplumber` + bounded `openpyxl` + PaddleOCR (raster/density triggered) + conditional `ezdxf` (loaded only if `.dxf` supplied)
- **Database & Vault:** PostgreSQL 16 with `SET LOCAL` Row-Level Security + per-project AES-256-GCM encrypted Artifact Vault + immutable `audit_logs`

## 2. Verified NH-753B Google Drive Dataset Inventory

- **5 ZIP Archives / 15 Real Files (~693 MB compressed):**
  - 8 native PDFs (`Schedule A–D`, `TCS Schedule PDF`, `Main Report-R1`, `Traffic Survey Report`, `Pavement Design Report`)
  - 1 native vector CAD PDF (`NH 753B TCS -02-09-2026.pdf`)
  - 2 large hybrid orthoimagery PDFs (`Plan & Profile` 373 MB, `Netrang Road Furniture` 294 MB)
  - 2 complex Excel workbooks (`Cost Estimate (R4)` 74 sheets, `Curve Reports NH-753B.xlsx` 10 sheets)
  - 1 `.pptx` deck (`PATSC PPT R02`) and 1 `.kmz` file (`NH-753B Alignment R11.kmz`)
  - **0 `.dxf` / `.dwg` files**

## 3. Local-First Security Architecture

- Argon2id password hashing, JWT access + HTTP-only refresh tokens, 4-role RBAC (`admin`, `reviewing_officer`, `reviewer`, `auditor`)
- Per-project AES-256-GCM DEK wrapped by local KEK; `SET LOCAL` PostgreSQL RLS isolation
- Append-only `audit_logs` protected by `BEFORE UPDATE OR DELETE` trigger and decoupled from project deletion via `PROJECT_DELETED_TOMBSTONE`
- `NO_EXTERNAL_AI=true` runtime guard: zero external LLM APIs, zero training on NHAI documents

## 4. Implementation Status

- **Implemented & Verified (`nirikshak/` + `backend/` + `frontend/` + `ground_truth/`):**
  - `nirikshak/` deterministic extraction & 19-rule engine (`R001`–`R019`) + synthetic NH-753B fixture + 12/12 synthetic injection harness
  - `backend/` PostgreSQL/SQLite schema, RLS/RBAC/AES-256-GCM Vault, Document Registry & Authority Precedence, Completeness Matrix, Canonical Linker + Disambiguation Queue, 7-Point Evidence Verifier, Engines A/B/C, Finding Lifecycle State Machine, HTTP 206 streaming, DOCX/XLSX/PDF/JSON/MD exporters
  - `frontend/` Next.js 15 + Tailwind CSS + PDF.js Split-View Evidence Inspector, Completeness Matrix, Disambiguation Queue, Exports/Audit Trail, Evaluation view
  - Isolated ground-truth evaluation suite (`TEST-001`..`TEST-005`)
- **Deferred (Post-Hackathon Roadmap):** Qdrant vector DB, Celery/RQ distributed queues, MCP servers, external cloud LLMs
