# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 151 files · ~48,272 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 996 nodes · 2982 edges · 50 communities (28 shown, 22 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 293 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- backend/dpr_auditai (Settings)
- nirikshak/nirikshak (BundleFacts)
- nirikshak/nirikshak (app.py)
- backend/dpr_auditai (runner.py)
- backend/dpr_auditai (db/models.py)
- backend/dpr_auditai (DocumentSet)
- frontend/package.json (package.json)
- frontend/src (types.ts)
- backend/dpr_auditai (security/__init__.py)
- nirikshak/nirikshak (bundle.py)
- backend/dpr_auditai (Project)
- frontend/src (api-client.ts)
- nirikshak/nirikshak (re)
- backend/dpr_auditai (VaultService)
- frontend/src (react)
- frontend/tsconfig.json (compilerOptions)
- backend/docker-compose.yml (postgres)
- backend/dpr_auditai (audits.py)
- backend/dpr_auditai (schemas.py)
- nirikshak/nirikshak (chainage.py)
- frontend/src (completeness/page.tsx)
- frontend/src (review/page.tsx)
- backend/dpr_auditai (documents.py)
- nirikshak/nirikshak (extract_alignment_curves())
- nirikshak/nirikshak (Document)
- backend/dpr_auditai (render_evidence())
- frontend/src (exports/page.tsx)
- nirikshak/nirikshak (Table)
- backend/dpr_auditai (resolve_disambiguation())
- backend/dpr_auditai (GUID)
- frontend/src (disambiguation/page.tsx)
- nirikshak/nirikshak (_road_kind())
- nirikshak/nirikshak (RoadTable)
- frontend/postcss.config.mjs (postcss.config.mjs)
- docs/CONCEPT_NOTE_V2_CLEAN.md (7-Point Evidence Verifier)
- backend/pyproject.toml (dpr-auditai-backend)

## God Nodes (most connected - your core abstractions)
1. `BundleFacts` - 65 edges
2. `Project` - 54 edges
3. `Settings` - 40 edges
4. `UserContext` - 35 edges
5. `execute_audit_pipeline()` - 34 edges
6. `DocumentSet` - 33 edges
7. `VaultService` - 31 edges
8. `_eval_case()` - 31 edges
9. `SourceRef` - 27 edges
10. `get_scoped_db()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `_eval_case()` --uses--> `Project`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/db/models.py
- `run_engine_a()` --uses--> `BundleFacts`  [INFERRED]
  backend/dpr_auditai/engines/engine_a.py → nirikshak/nirikshak/extract/bundle.py
- `run_engine_a()` --calls--> `fmt()`  [INFERRED]
  backend/dpr_auditai/engines/engine_a.py → nirikshak/nirikshak/ingest/chainage.py
- `run_engine_b()` --uses--> `BundleFacts`  [INFERRED]
  backend/dpr_auditai/engines/engine_b.py → nirikshak/nirikshak/extract/bundle.py
- `run_engine_c()` --uses--> `BundleFacts`  [INFERRED]
  backend/dpr_auditai/engines/engine_c.py → nirikshak/nirikshak/extract/bundle.py
- `export_bundle()` --calls--> `Table`  [INFERRED]
  backend/dpr_auditai/export/exporter.py → nirikshak/nirikshak/ingest/loader.py

## Import Cycles
- None detected.

## Communities (50 total, 22 thin omitted)

### Community 0 - "backend/dpr_auditai (Settings)"
Cohesion: 0.05
Nodes (34): create_app(), lifespan(), _ensure_default_users(), login(), refresh_token(), get_settings(), Settings, User (+26 more)

### Community 1 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.06
Nodes (49): NH-753B Gujarat DPR Bundle Inventory, NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), BundleFacts, _criterion(), Structure, _bump_road_total(), _bump_stated_len(), _bump_subestimate() (+41 more)

### Community 2 - "nirikshak/nirikshak (app.py)"
Cohesion: 0.05
Nodes (41): extract_kmz_coordinates(), extract_pptx_text(), _check_magic_and_pages(), classify_doc_type(), _expand_uploads(), parse_revision_and_date(), stage_and_register_upload(), evidence_block() (+33 more)

### Community 3 - "backend/dpr_auditai (runner.py)"
Cohesion: 0.05
Nodes (32): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), download_export(), CompletenessCheck, export_bundle(), extract_dxf_conditional() (+24 more)

### Community 4 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.05
Nodes (30): downgrade(), upgrade(), execute_audit_pipeline(), _set_stage(), make_canonical_key(), normalise_direction(), normalise_side(), AuditLog (+22 more)

### Community 5 - "backend/dpr_auditai (DocumentSet)"
Cohesion: 0.05
Nodes (25): ensure_nirikshak_on_path(), SevenPointEvidence, CandidateFinding, _convert_nirikshak_evidence(), run_engine_a(), run_engine_b(), run_engine_c(), BoqAuditPayload (+17 more)

### Community 6 - "frontend/package.json (package.json)"
Cohesion: 0.06
Nodes (40): compat, __dirname, eslintConfig, __filename, react-dom@19.1.0, devDependencies, eslint@^9.18.0, eslint-config-next@15.5.0 (+32 more)

### Community 7 - "frontend/src (types.ts)"
Cohesion: 0.11
Nodes (24): @testing-library/react@^16.3.0, vitest@^3.0.5, DisambiguationQueue(), DisambiguationQueueProps, BOQ_BADGE, FindingStatusPanel(), FindingStatusPanelProps, sampleMatches (+16 more)

### Community 8 - "backend/dpr_auditai (security/__init__.py)"
Cohesion: 0.14
Nodes (5): get_project_scope(), get_vault(), Finding, transition_finding(), record_audit_event()

### Community 9 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.17
Nodes (22): _bridge_kind(), build_facts(), check_appendix_a4(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec() (+14 more)

### Community 10 - "backend/dpr_auditai (Project)"
Cohesion: 0.18
Nodes (12): get_current_user(), get_me(), create_project(), delete_project(), get_completeness(), get_project_audit_logs(), get_project_summary(), list_projects() (+4 more)

### Community 11 - "frontend/src (api-client.ts)"
Cohesion: 0.26
Nodes (18): EvaluationPage(), ProjectsPage(), handleCreate(), handleUploadAndAudit(), AppNav(), AppNavProps, API_BASE, apiFetch() (+10 more)

### Community 12 - "nirikshak/nirikshak (re)"
Cohesion: 0.14
Nodes (12): _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text(), is_int(), numeric() (+4 more)

### Community 13 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.22
Nodes (3): stream_document_file(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred()

### Community 14 - "frontend/src (react)"
Cohesion: 0.12
Nodes (12): nextConfig, dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0, metadata, LoginPage(), handleSubmit() (+4 more)

### Community 15 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 16 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 17 - "backend/dpr_auditai (audits.py)"
Cohesion: 0.17
Nodes (6): get_app_settings(), get_db(), get_session_maker(), get_audit_status(), trigger_audit(), AuditRun

### Community 18 - "backend/dpr_auditai (schemas.py)"
Cohesion: 0.21
Nodes (12): AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest, DocumentRead, FindingRead, FindingTransitionRequest, LoginRequest (+4 more)

### Community 19 - "nirikshak/nirikshak (chainage.py)"
Cohesion: 0.16
Nodes (7): test_chainage_decimal_suffix_and_bounds(), _decimal_km_to_m(), fmt_km(), nearest(), parse_all(), parse_chainage(), parse_range()

### Community 20 - "frontend/src (completeness/page.tsx)"
Cohesion: 0.24
Nodes (12): CompletenessPage(), handleOverride(), CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, sampleChecks, sampleDocs, getCompleteness() (+4 more)

### Community 21 - "frontend/src (review/page.tsx)"
Cohesion: 0.23
Nodes (12): ReviewPage(), handleTransition(), EvidenceInspectorPdfJs(), renderWithPdfJs(), EvidenceInspectorPdfJsProps, documentFileUrl(), evidenceRenderUrl(), listFindings() (+4 more)

### Community 22 - "backend/dpr_auditai (documents.py)"
Cohesion: 0.20
Nodes (5): list_documents(), patch_document_authority(), upload_documents(), get_evaluation_metrics(), require_role()

### Community 23 - "nirikshak/nirikshak (extract_alignment_curves())"
Cohesion: 0.24
Nodes (6): extract_alignment_curves(), _cell(), extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 24 - "nirikshak/nirikshak (Document)"
Cohesion: 0.27
Nodes (3): _section_above(), _text_above(), Document

### Community 25 - "backend/dpr_auditai (render_evidence())"
Cohesion: 0.25
Nodes (3): list_findings(), patch_finding_status(), render_evidence()

### Community 26 - "frontend/src (exports/page.tsx)"
Cohesion: 0.39
Nodes (7): ExportsPage(), handleDownload(), AuditTrailTable(), exportUrl(), listAuditLogs(), AuditLogItem, ProjectSummary

### Community 30 - "frontend/src (disambiguation/page.tsx)"
Cohesion: 0.60
Nodes (5): DisambiguationPage(), handleResolve(), getProjectSummary(), listDisambiguation(), resolveDisambiguation()

## Knowledge Gaps
- **5 isolated node(s):** `dpr-auditai-backend`, `Canonical Project Model & Chainage Normalization`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`, `NH-753B Gujarat DPR Bundle Inventory`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 344 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (Settings)`, `nirikshak/nirikshak (app.py)`, `backend/dpr_auditai (runner.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (security/__init__.py)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (audits.py)`, `backend/dpr_auditai (documents.py)`, `backend/dpr_auditai (render_evidence())`, `backend/dpr_auditai (resolve_disambiguation())`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `BundleFacts` (e.g. with `run_engine_a()` and `run_engine_b()`) actually correct?**
  _`BundleFacts` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Canonical Project Model & Chainage Normalization`, `7-Point Evidence Verifier` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `backend/dpr_auditai (Settings)` be split into smaller, more focused modules?**
  _Cohesion score 0.052830188679245285 - nodes in this community are weakly interconnected._
- **Why does `BundleFacts` connect `nirikshak/nirikshak (BundleFacts)` to `backend/dpr_auditai (runner.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (DocumentSet)`, `nirikshak/nirikshak (bundle.py)`, `nirikshak/nirikshak (extract_alignment_curves())`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `nirikshak/nirikshak (BundleFacts)` be split into smaller, more focused modules?**
  _Cohesion score 0.05800671892497201 - nodes in this community are weakly interconnected._