# DPR-AuditAI & NIRIKSHAK — NHAI Automated DPR Verification Platform

![NHAI Innovation Hackathon 8.0](https://img.shields.io/badge/NHAI_Hackathon_8.0-DPR_AuditAI-0F4C81?style=for-the-badge)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Next.js 15](https://img.shields.io/badge/Next.js-15.5-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)
![PostgreSQL 16 RLS](https://img.shields.io/badge/PostgreSQL_16-SET_LOCAL_RLS-336791?style=for-the-badge&logo=postgresql&logoColor=white)
![Zero External AI](https://img.shields.io/badge/External_AI_Egress-BLOCKED-B91C1C?style=for-the-badge)
![Ground Truth F1](https://img.shields.io/badge/Ground_Truth_F1-1.00-15803D?style=for-the-badge)

**Evidence-Linked, Deterministic Engineering Verification for National Highway Detailed Project Reports (DPRs).**

DPR-AuditAI treats National Highway DPR auditing as a **deterministic engineering verification problem**, not an unconstrained LLM chat interface. Every discrepancy, completeness gap, arithmetic check, and IRC/MoRTH code rule produces a traceable audit record validated through a 7-point evidence gate and rendered side-by-side against the source PDF.

---

## Key Differentiators

| Pillar | What It Guarantees | Primary Implementation |
| :--- | :--- | :--- |
| **Canonical Project Model** | Connects schedules, drawings, BOQs, and reports via normalized metres + structure attributes (`project_id + structure_id + basis + side`) | [`backend/dpr_auditai/core/spatial.py`](backend/dpr_auditai/core/spatial.py), [`backend/dpr_auditai/linker/structure_linker.py`](backend/dpr_auditai/linker/structure_linker.py) |
| **Document Identity & Precedence** | Resolves revisions (`R0`, `R1`, `R2`), issue dates, approval statuses, and manual officer overrides to suppress stale-revision false positives | [`backend/dpr_auditai/registry/document_registry.py`](backend/dpr_auditai/registry/document_registry.py), [`backend/dpr_auditai/registry/precedence.py`](backend/dpr_auditai/registry/precedence.py) |
| **3 Deterministic Audit Engines** | Separates cross-document consistency (**Engine A**), BOQ & tax arithmetic (**Engine B**), and verified IRC/MoRTH engineering checks (**Engine C**) | [`backend/dpr_auditai/engines/`](backend/dpr_auditai/engines/rule_catalog.py) |
| **7-Point Evidence Verifier** | Verifies source document, page, OCR confidence, exact cell/table value, units, pair matching, and numeric tolerance before marking `Evidence verified` | [`backend/dpr_auditai/verifier/seven_point.py`](backend/dpr_auditai/verifier/seven_point.py) |
| **Human-in-the-Loop Governance** | Officers retain final acceptance/rejection authority via an RBAC state machine (`Accepted` / `Rejected` rationale enforcement) and Disambiguation Queue | [`backend/dpr_auditai/lifecycle/state_machine.py`](backend/dpr_auditai/lifecycle/state_machine.py) |
| **Local-First Security & Vault** | Zero external AI egress (`NO_EXTERNAL_AI=true`), Argon2id auth, AES-256-GCM wrapped per-project vault keys, PostgreSQL 16 `SET LOCAL` RLS, and append-only `audit_logs` | [`backend/dpr_auditai/security/`](backend/dpr_auditai/security/vault.py), [`backend/dpr_auditai/db/session.py`](backend/dpr_auditai/db/session.py) |

---

## System Architecture

```mermaid
flowchart TB
    subgraph UI["Frontend Clients (Localhost)"]
        FE["Next.js 15 Officer Console (:3000)<br/>PDF.js Split-View · Completeness · Disambiguation · Exports"]
        ST["NIRIKSHAK Streamlit Console (:8501)<br/>Standalone Single-Bundle Audit Workbench"]
    end

    subgraph API["FastAPI Backend (:8000 /api/v1)"]
        AUTH["Auth & 4-Role RBAC<br/>Argon2id + JWT Access + HTTP-only Refresh"]
        REG["Document Registry & Precedence<br/>Completeness Matrix · Zip-Slip Guard"]
        INTEL["Deterministic Extraction Router<br/>PyMuPDF · pdfplumber · openpyxl · PaddleOCR · Docling · ezdxf"]
        LINK["Canonical Linker & Spatial Normalizer<br/>m / basis / side + Disambiguation Queue"]
        ENG["Deterministic Validation Engines<br/>Engine A (Consistency) · Engine B (BOQ/Cost) · Engine C (IRC:SP:84-2019)"]
        VER["7-Point Evidence Verifier Gate<br/>4 Modes: Exact / Numeric / Text / OCR"]
        LIFE["Finding Lifecycle & Audit Logger<br/>Strict State Machine + Constrained Narrator"]
        EXP["5-Format Exporter<br/>DOCX · XLSX · PDF · JSON · Markdown"]
    end

    subgraph DATA["Local Encrypted Persistence"]
        PG[("PostgreSQL 16<br/>FORCE RLS via SET LOCAL ROLE dpr_app_user<br/>Immutable audit_logs trigger")]
        VAULT[("AES-256-GCM Artifact Vault<br/>Per-project wrapped DEKs + HTTP 206 Range Streaming")]
    end

    FE -->|"REST + Bearer JWT + Range: bytes=..."| AUTH
    FE --> REG
    FE --> LIFE
    FE --> EXP
    AUTH --> PG
    REG --> VAULT
    REG --> INTEL
    INTEL --> LINK
    LINK --> ENG
    ENG --> VER
    VER --> LIFE
    LIFE --> PG
    EXP --> PG
    ST -->|"Shared Core"| LINK
```

---

## End-to-End Audit & Verification Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor Officer as NHAI Reviewing Officer
    participant UI as Next.js 15 PDF.js Console
    participant API as FastAPI Backend (/api/v1)
    participant Vault as AES-256-GCM Vault
    participant Engines as Linker + Engines A/B/C
    participant Verifier as 7-Point Evidence Verifier
    participant DB as PostgreSQL 16 (RLS)

    Officer->>UI: Upload DPR bundle (PDF, XLSX, KMZ, PPTX, ZIP)
    UI->>API: POST /projects/{pid}/documents/upload
    API->>Vault: Encrypt stream with project DEK & compute SHA-256
    API->>DB: Register Document + DocumentRevision + CompletenessCheck
    Officer->>UI: Click "Run Audit"
    UI->>API: POST /projects/{pid}/audits/run (202 Accepted)
    API->>Engines: Extract tables, chainages, curves, BOQ & build BundleFacts
    API->>DB: Save canonical Structures & UncertainMatches (ambiguous pairs)
    Engines->>Verifier: Emit candidate findings + SevenPointEvidence
    Verifier->>Verifier: Validate doc, page, OCR >= 0.80, value, unit, pair, tolerance
    Verifier->>DB: Persist status ("Evidence verified" / "Needs manual verification" / "Not verifiable")
    Officer->>UI: Open Review Split-View & inspect highlighted PDF cell (HTTP 206)
    Officer->>API: PATCH /findings/{fid}/status (Accepted / Rejected + rationale)
    API->>DB: Record FindingTransition + append-only AuditLog
```

---

## Finding Lifecycle & Officer Authority

Every machine-detected observation is strictly separated from officer approval via [`ALLOWED_TRANSITIONS`](backend/dpr_auditai/lifecycle/state_machine.py#L14-L25):

```mermaid
stateDiagram-v2
    [*] --> PotentialDiscrepancy: Engine emission
    PotentialDiscrepancy: Potential discrepancy

    PotentialDiscrepancy --> EvidenceVerified: 7-point gate passes
    PotentialDiscrepancy --> NeedsManualVerification: OCR < 0.80 / ambiguous match
    PotentialDiscrepancy --> NotVerifiable: Missing or unreadable input

    EvidenceVerified: Evidence verified
    NeedsManualVerification: Needs manual verification
    NotVerifiable: Not verifiable

    EvidenceVerified --> Accepted: Officer / Admin accepts
    EvidenceVerified --> Rejected: Officer / Admin rejects (rationale >= 10 chars)
    EvidenceVerified --> NeedsManualVerification: Flagged for review

    NeedsManualVerification --> EvidenceVerified: Manual check confirmed
    NeedsManualVerification --> Accepted: Officer / Admin (rationale >= 10 chars)
    NeedsManualVerification --> Rejected: Officer / Admin (rationale >= 10 chars)
    NeedsManualVerification --> NotVerifiable: Marked unresolvable

    NotVerifiable --> NeedsManualVerification: Re-opened for check
    NotVerifiable --> Accepted: Officer / Admin (rationale >= 10 chars)
    NotVerifiable --> Rejected: Officer / Admin (rationale >= 10 chars)

    Accepted --> NeedsManualVerification: Re-opened
    Accepted --> Rejected: Officer / Admin (rationale >= 10 chars)
    Rejected --> NeedsManualVerification: Re-opened
    Rejected --> Accepted: Officer / Admin accepts
```

- **Officer-only targets**: Only `reviewing_officer` or `admin` may transition a finding to `Accepted` or `Rejected`. Reviewers (`reviewer`) may move findings between machine/triage states (`Evidence verified`, `Needs manual verification`, `Not verifiable`), while `auditor` accounts are read-only.
- **Re-audit stability**: Re-running an audit computes stable fingerprints to preserve prior officer resolutions on matching findings instead of wiping triage history ([`backend/dpr_auditai/lifecycle/reaudit.py`](backend/dpr_auditai/lifecycle/reaudit.py)).

---

## Monorepo Architecture

```text
.
├── backend/                  # FastAPI API, PostgreSQL 16 RLS, AES-256-GCM vault, Engines A/B/C, Verifier
│   ├── alembic/              # Database schema migrations & PostgreSQL triggers/policies
│   ├── dpr_auditai/          # Core Python package (typed, mypy-checked, ruff-clean)
│   └── tests/                # 26 integration, live Postgres RLS, security, verifier & 4-case rule tests
├── frontend/                 # Next.js 15 App Router UI + PDF.js canvas evidence highlighter
│   └── src/                  # App pages, modular UI components & Vitest component tests
├── nirikshak/                # Standalone deterministic CLI + Streamlit console (19 checks R001-R019)
├── ground_truth/             # Isolated evaluation benchmark cases (TEST-001..TEST-005) & runner
├── docs/                     # Cleaned submission concept note (docs/CONCEPT_NOTE_V2_CLEAN.md)
└── graphify-out/             # Interactive codebase knowledge graph (graph.html, graph.json, GRAPH_REPORT.md)
```

| Subpackage | Purpose | Documentation |
| :--- | :--- | :--- |
| `backend` | Production API server, encrypted vault, Postgres 16 RLS, 7-point verifier, corridor API, DOCX/PDF crop + SHA-256 seal exports | [`backend/README.md`](backend/README.md) |
| `frontend` | Next.js 15 Review Split-View, Chainage SLD + Offline KMZ Map, Completeness Matrix, Disambiguation Queue, Exports | [`frontend/README.md`](frontend/README.md) |
| `nirikshak` | Core deterministic extractor, 19-rule evaluator, DOCX/MD reporter & Streamlit prototype | [`nirikshak/README.md`](nirikshak/README.md) |
| `ground_truth` | Leakage-isolated ground-truth DPR evaluation suite (`TEST-001`..`TEST-005`) | [`ground_truth/README.md`](ground_truth/README.md) |
| `docs` | Submission technical specification & NH-753B dataset inventory | [`docs/CONCEPT_NOTE_V2_CLEAN.md`](docs/CONCEPT_NOTE_V2_CLEAN.md) |

---

## Deterministic Rule Catalogue (19 Verified Checks)

Defined in [`backend/dpr_auditai/engines/rule_catalog.py`](backend/dpr_auditai/engines/rule_catalog.py) and synchronized with PostgreSQL `rule_definitions` on application startup:

| Rule ID | Legacy ID | Engine | Check Summary | Standard / Clause | Severity |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ENG-A-COMP-001` | `R001` | A | Chainage correspondence appendix is empty | MCA `Schedule-A Annex-III / Appendix A-IV` | Major |
| `ENG-A-COMP-002` | `R002` | A | Required schedule set is incomplete | MCA `Schedule-A..D` | Major |
| `ENG-A-COMP-003` | `R016` | A | Clearance requirement omits a built structure class | `Schedule-B §2.6.2` | Major |
| `ENG-A-SCHED-001` | `R006` | A | Structure inventory does not match stated count | `Schedule-A / Schedule-B` Structure Count | Major |
| `ENG-A-SCHED-002` | `R007` | A | Structure lies outside project extent | `Schedule-A / Schedule-B §1.1 Project Extent` | Major |
| `ENG-A-SCHED-003` | `R008` | A | Duplicate structure chainage within a schedule | `Schedule-A / Schedule-B` Structure Inventory | Major |
| `ENG-A-SCHED-004` | `R009` | A | Underpass clearance or span below stated requirement | `Schedule-B §2.6.2` | Major |
| `ENG-A-SCHED-005` | `R010` | A | Span arrangement does not equal stated total length | `Schedule-B §2.6.6` Flyovers | Critical |
| `ENG-A-CONS-001` | `R012` | A | Two-laning manual cited for a four-laning project | `IRC:SP:84-2019` vs `IRC:SP:73-2018` (`Schedule-D Clause 2(a)`) | Major |
| `ENG-A-CONS-002` | `R013` | A | Design and existing lengths are not reconciled | `Schedule-A / Schedule-B Annex-I §1` | Advisory |
| `ENG-A-CONS-003` | `R014` | A | Same structure class has unexplained width variation | `Schedule-B §2.6.5` Underpass Widths | Minor |
| `ENG-A-CONS-004` | `R018` | A | TCS schedule does not cover the full project extent | `Schedule-B / TCS Schedule §1.1` | Major |
| `ENG-B-ARITH-001` | `R003` | B | Cost sub-estimates do not sum to stated civil cost | MoRTH Standard Cost Estimate Recapitulation | Critical |
| `ENG-B-ARITH-002` | `R004` | B | Labour cess is not `1.00%` of civil cost | Building & Other Construction Workers Cess `@ 1%` | Major |
| `ENG-B-ARITH-003` | `R005` | B | GST is not `18.00%` of cess-inclusive & utility base | CGST/SGST Highway Works Rate `@ 18%` | Major |
| `ENG-B-ARITH-004` | `R017` | B | Road length table does not sum to stated total | `Schedule-B §2.7` Service / Slip / Separator | Critical |
| `IRC-SP84-HC-001` | `R011` | C | Horizontal curve radius below IRC minimum | `IRC:SP:84-2019 §2.9.2 / Table 2.2` | Critical |
| `IRC-SP84-VC-001` | `R015` | C | Vertical curve K-value below IRC minimum | `IRC:SP:84-2019 §2.9.5` | Major |
| `IRC-SP84-SC-001` | `R019` | C | Sharp curve not demonstrably improved to `>= 80 km/h` | `IRC:SP:84-2019 §2.9 / Schedule-B §2.3` | Advisory |

Additionally, **Engine B** (`engine_b.py`) classifies BOQ anomalies into three non-conflated states (`confirmed_arithmetic_error`, `potential_duplicate`, `unit_or_quantity_mismatch`) and accounts for HAM vs EPC vs Item-Rate tax/utility-shifting bases (`rel_tol = 0.001`), while **Engine A** checks cross-document main-report civil cost drift and multi-package project contamination.

---

## Security & Local-First Controls

- **Zero External AI Egress**: [`assert_no_external_ai_egress`](backend/dpr_auditai/security/egress_guard.py) blocks runtime startup if external AI flags are disabled (`NO_EXTERNAL_AI` is enforced `true` by default; `Qdrant`, `Celery/RQ`, and `MCP` remain deferred).
- **Per-Project Encrypted Vault**: [`VaultService`](backend/dpr_auditai/security/vault.py) generates a per-project `AES-256-GCM` Data Encryption Key (DEK) wrapped by the local Key Encryption Key (KEK), supports bounded **HTTP 206 byte-range decryption** for streaming multi-hundred-MB PDFs directly into PDF.js, and supports **crypto-shredding** on soft delete.
- **PostgreSQL 16 Row-Level Security (RLS)**: [`get_scoped_db`](backend/dpr_auditai/db/session.py#L106-L127) executes `set_config('app.current_project_id', ..., true)` and `SET LOCAL ROLE dpr_app_user` (`NOSUPERUSER NOBYPASSRLS`) on every PostgreSQL transaction across 7 project-scoped tables (`project_memberships`, `documents`, `completeness_checks`, `structures`, `uncertain_matches`, `audit_runs`, `findings`).
- **Append-Only Audit Trail**: A PostgreSQL `BEFORE UPDATE OR DELETE` trigger (`audit_logs_immutable`) prevents log tampering, while `PROJECT_DELETED_TOMBSTONE` events preserve forensic traceability even after project deletion.
- **Upload Hardening**: Zip-slip traversal checks (`..`, absolute paths, symlinks), SHA-256 deduplication, magic-byte validation, and OCR routing only on genuinely raster-heavy pages (avoiding slow OCR passes over large vector CAD drawings).

---

## Measured Verification & Benchmark Results

All metrics below were directly executed and observed in this workspace:

| Verification Suite | Command | Observed Result |
| :--- | :--- | :--- |
| **Isolated Ground Truth (`TEST-001`..`TEST-005`)** | `backend\.venv\Scripts\python.exe -m ground_truth.runner` | Precision `1.0` · Recall `1.0` · F1 `1.0` · Evidence verification rate `1.0` |
| **Backend Pytest (w/ Live Postgres 16)** | `backend\.venv\Scripts\python.exe -m pytest tests -v` | `29 passed` (includes live Postgres 16 RLS, 4-case IRC rules, corridor API, DOCX/PDF proof crops + SHA-256 seal, optional `ezdxf`/`docling`/`paddleocr`) |
| **Backend Type Check & Lint** | `mypy dpr_auditai` & `ruff check dpr_auditai` | `0` issues in `55` source files · `All checks passed!` |
| **Frontend Checks** | `tsc --noEmit`, `eslint src`, `vitest run` | `0` TypeScript/ESLint errors · `4 passed (4)` Vitest suites + `next build` clean |
| **NIRIKSHAK Unit Suite** | `nirikshak\.venv\Scripts\python.exe -m unittest discover -s tests -v` | `5 tests OK` (covers zip-slip rejection, null safety, NH-753B bundle harness) |

---

## Quickstart (Local Development)

### 1. Start PostgreSQL 16 (Docker Compose)

```bash
cd backend
docker compose up -d postgres
```

> Port mapping in [`backend/docker-compose.yml`](backend/docker-compose.yml) binds PostgreSQL 16 to `127.0.0.1:5433`.

### 2. Configure & Start the FastAPI Backend (`:8000`)

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev,ocr,docling,dxf]"

# Optional: configure backend/.env to use PostgreSQL 16 instead of local SQLite fallback
# DPR_AUDITAI_DATABASE_URL=postgresql+asyncpg://dpr_auditai:change_me_local_only@127.0.0.1:5433/dpr_auditai
alembic upgrade head
uvicorn dpr_auditai.api.main:app --host 127.0.0.1 --port 8000
```

### 3. Start the Next.js 15 Frontend (`:3000`)

```bash
cd frontend
npm install
npm run build
npm run start -- -p 3000 -H 127.0.0.1
```

Open [`http://127.0.0.1:3000/login`](http://127.0.0.1:3000/login). Default seeded development accounts created on backend startup:

| Role | Email | Default Dev Password | Permissions |
| :--- | :--- | :--- | :--- |
| `reviewing_officer` | `officer@nhai.gov.in` | `NhaiOfficer#2026` | Full audit triage, `Accepted`/`Rejected` sign-off, exports |
| `reviewer` | `reviewer@nhai.gov.in` | `NhaiReviewer#2026` | Upload, run audits, resolve disambiguation, manual verification triage |
| `admin` | `admin@nhai.gov.in` | `NhaiAdmin#2026` | Cross-project administration, evaluation metrics, audit governance |

### 4. Standalone NIRIKSHAK Console (`:8501`)

```bash
cd nirikshak
pip install -r requirements.txt
streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

---

## Codebase Knowledge Graph

The workspace graph built in [`graphify-out/GRAPH_REPORT.md`](graphify-out/GRAPH_REPORT.md) covers `151` source/document files (`996` nodes, `2,982` edges, `50` communities, zero import cycles). Open [`graphify-out/graph.html`](graphify-out/graph.html) in a browser to inspect cross-module coupling interactively.
