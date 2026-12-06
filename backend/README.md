# DPR-AuditAI Backend (`dpr_auditai`)

FastAPI + SQLAlchemy 2.0 Async + PostgreSQL 16 RLS backend powering deterministic DPR document ingestion, extraction, canonical linking, validation, 7-point evidence verification, and multi-format report generation.

> See the root overview at [`../README.md`](../README.md).

---

## Package Architecture

```mermaid
flowchart LR
    API["api/routes/*"] --> SEC["security/<br/>Argon2id · JWT · RBAC · AES-256-GCM"]
    API --> WORK["api/worker.py<br/>execute_audit_pipeline()"]
    WORK --> INTEL["intel/router.py<br/>PyMuPDF · pdfplumber · openpyxl<br/>PaddleOCR · Docling · ezdxf"]
    WORK --> REG["registry/<br/>Completeness · Revision Precedence"]
    WORK --> EXT["extractors/<br/>Schedules · BOQ · Alignment · Auxiliary"]
    EXT --> LINK["linker/<br/>Canonical Structure Linker"]
    LINK --> ENG["engines/<br/>Engine A · Engine B · Engine C"]
    ENG --> VER["verifier/seven_point.py<br/>7-Point Evidence Gate"]
    VER --> LIFE["lifecycle/<br/>State Machine · Re-Audit · Narrator"]
    LIFE --> DB["db/session.py<br/>PostgreSQL 16 RLS (dpr_app_user)"]
    API --> EXP["export/exporter.py<br/>DOCX · XLSX · PDF · JSON · MD"]
```

| Module | Responsibility |
| :--- | :--- |
| [`dpr_auditai/api/`](dpr_auditai/api/main.py) | FastAPI app factory, startup migrations/user seeding, REST routes, background audit worker |
| [`dpr_auditai/core/`](dpr_auditai/core/spatial.py) | Chainage parser/normalizer (`116+670`, `118/745`, `Km 172.900`), Pydantic schemas, `nirikshak` bridge |
| [`dpr_auditai/db/`](dpr_auditai/db/models.py) | 13 SQLAlchemy ORM models, dialect-safe `GUID`, `SET LOCAL ROLE dpr_app_user` RLS helper |
| [`dpr_auditai/intel/`](dpr_auditai/intel/router.py) | Raster/word-density OCR router, bounded `openpyxl` scanning, conditional `.dxf` (`ezdxf`) extraction |
| [`dpr_auditai/extractors/`](dpr_auditai/extractors/schedules.py) | Deterministic extractors for technical schedules, BOQ sheets, alignment curves, KMZ, and PPTX |
| [`dpr_auditai/registry/`](dpr_auditai/registry/precedence.py) | Document identity, zip-slip protection, revision/approval precedence, project-type completeness matrix |
| [`dpr_auditai/linker/`](dpr_auditai/linker/structure_linker.py) | Cross-document canonical structure matching and Uncertain Match disambiguation candidate builder |
| [`dpr_auditai/engines/`](dpr_auditai/engines/rule_catalog.py) | Engine A (Consistency), Engine B (BOQ/Cost/Taxes), Engine C (`IRC:SP:84-2019` geometry), 19-rule catalog |
| [`dpr_auditai/verifier/`](dpr_auditai/verifier/seven_point.py) | 7-point evidence verifier (`Exact`, `Numeric`, `Text`, `OCR >= 0.80`) & shared PyMuPDF crop renderer (`verifier/render.py`) |
| [`dpr_auditai/lifecycle/`](dpr_auditai/lifecycle/state_machine.py) | Strict finding state transitions, rationale checks, re-audit fingerprint preservation, constrained narrator |
| [`dpr_auditai/security/`](dpr_auditai/security/vault.py) | `NO_EXTERNAL_AI` egress guard, Argon2id + JWT auth, 4-role RBAC, per-project AES-256-GCM vault + HTTP 206 decryption |
| [`dpr_auditai/export/`](dpr_auditai/export/exporter.py) | Multi-format exports (`docx`, `xlsx`, `pdf`, `json`, `md`) with embedded proof crops and SHA-256 officer sign-off seal |

---

## REST API v1 Endpoints

All endpoints below are mounted under `/api/v1` (plus root `/health`).

| Group | Method & Path | Purpose |
| :--- | :--- | :--- |
| **Auth** | `POST /api/v1/auth/login` | Issue JWT access token + HTTP-only `dpr_refresh` cookie |
| **Auth** | `POST /api/v1/auth/refresh` | Refresh access token from cookie |
| **Auth** | `GET /api/v1/auth/me` | Return authenticated `UserContext` |
| **Projects** | `GET /api/v1/projects`, `POST /api/v1/projects` | List member projects / create isolated project with wrapped vault DEK |
| **Projects** | `GET /api/v1/projects/{pid}`, `DELETE /api/v1/projects/{pid}` | Project KPI summary / soft delete + crypto-shredding + `PROJECT_DELETED_TOMBSTONE` |
| **Projects** | `GET /api/v1/projects/{pid}/completeness` | Fetch completeness matrix (`Found`, `Present (Not Verified)`, `Unreadable`, `Missing`, `Not Applicable`) |
| **Projects** | `GET /api/v1/projects/{pid}/audit-logs` | Fetch append-only audit trail |
| **Projects** | `GET /api/v1/projects/{pid}/corridor` | Chainage SLD structures, finding pins, TCS gaps, sharp curves & KMZ Haversine tracks |
| **Documents** | `GET /api/v1/projects/{pid}/documents`, `POST /api/v1/projects/{pid}/documents/upload` | List revisions / encrypted upload (`PDF`, `XLSX`, `PPTX`, `KMZ`, `DXF`, `ZIP`) |
| **Documents** | `GET /api/v1/projects/{pid}/documents/{did}/file` | HTTP `206 Partial Content` decrypted byte-range stream for PDF.js |
| **Documents** | `PATCH /api/v1/projects/{pid}/documents/{did}/authority` | Manual authority precedence override |
| **Audits** | `POST /api/v1/projects/{pid}/audits/run`, `GET /api/v1/projects/{pid}/audits/{run_id}` | Trigger async pipeline (`202 Accepted`) and poll progress |
| **Disambiguation** | `GET /api/v1/projects/{pid}/disambiguation`, `POST /api/v1/projects/{pid}/disambiguation/{mid}/resolve` | Review & merge/split ambiguous cross-document structure pairs |
| **Findings** | `GET /api/v1/projects/{pid}/findings`, `PATCH /api/v1/projects/{pid}/findings/{fid}/status` | Inspect verified findings and transition officer review state |
| **Findings** | `GET /api/v1/projects/{pid}/evidence/{eid}/render` | Render cropped PNG evidence image with highlighted PDF bounding box |
| **Exports** | `GET /api/v1/projects/{pid}/exports/seal`, `GET /api/v1/projects/{pid}/exports/{fmt}` | Preview SHA-256 sign-off seal / export deliverables with embedded proof crops (`X-DPR-AuditAI-Seal` header) |
| **Evaluation** | `GET /api/v1/evaluation` | Serve isolated ground-truth accuracy metrics |

---

## Database & PostgreSQL 16 Isolation Model

- **Schema migrations**: Managed via [`alembic/versions/0001_initial_schema.py`](alembic/versions/0001_initial_schema.py).
- **Row-Level Security (`FORCE ROW LEVEL SECURITY`)**: Enforced across `project_memberships`, `documents`, `completeness_checks`, `structures`, `uncertain_matches`, `audit_runs`, and `findings` by switching transactions into non-superuser role `dpr_app_user` (`NOSUPERUSER NOBYPASSRLS`) and binding `app.current_project_id` via `set_config(..., true)`.
- **Append-only `audit_logs`**: Protected by PostgreSQL trigger `audit_logs_immutable` (`BEFORE UPDATE OR DELETE`).

---

## Environment Configuration (`backend/.env`)

Settings in [`dpr_auditai/config.py`](dpr_auditai/config.py) load `DPR_AUDITAI_*` variables:

| Variable | Default / Example | Purpose |
| :--- | :--- | :--- |
| `DPR_AUDITAI_DATABASE_URL` | `postgresql+asyncpg://dpr_auditai:change_me_local_only@127.0.0.1:5433/dpr_auditai` | Async PostgreSQL 16 (or local `sqlite+aiosqlite` fallback) |
| `DPR_AUDITAI_VAULT_ROOT` | `./vault_data` | Local encrypted blob storage root |
| `DPR_AUDITAI_JWT_SECRET` | Local secret override | HMAC signing key for access & refresh tokens |
| `DPR_AUDITAI_NO_EXTERNAL_AI` | `true` | Runtime egress guard (startup aborts if `false`) |

---

## Development & Verification

```bash
cd backend
docker compose up -d postgres
.\.venv\Scripts\alembic.exe upgrade head

# Full test suite (includes live PostgreSQL 16 RLS + trigger test)
.\.venv\Scripts\python.exe -m pytest tests -v

# Type check & linter
.\.venv\Scripts\mypy.exe dpr_auditai
.\.venv\Scripts\ruff.exe check dpr_auditai
```
