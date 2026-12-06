# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 160 files · ~58,852 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1081 nodes · 3275 edges · 64 communities (40 shown, 24 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 326 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- backend/dpr_auditai (db/models.py)
- backend/dpr_auditai (document_registry.py)
- backend/dpr_auditai (router.py)
- frontend/package.json (package.json)
- nirikshak/nirikshak (engine.py)
- backend/dpr_auditai (uuid)
- nirikshak/nirikshak (app.py)
- nirikshak/nirikshak (DocumentSet)
- nirikshak/nirikshak (bundle.py)
- backend/dpr_auditai (security/__init__.py)
- frontend/src (types.ts)
- backend/dpr_auditai (deps.py)
- backend/dpr_auditai (Project)
- backend/alembic (config.py)
- nirikshak/nirikshak (BundleFacts)
- frontend/src (review/page.tsx)
- ground_truth/runner.py (runner.py)
- backend/dpr_auditai (Settings)
- backend/dpr_auditai (worker.py)
- nirikshak/nirikshak (loader.py)
- nirikshak/nirikshak (re)
- backend/dpr_auditai (findings.py)
- backend/dpr_auditai (spatial.py)
- frontend/src (completeness/page.tsx)
- frontend/src (api-client.ts)
- frontend/tsconfig.json (compilerOptions)
- backend/dpr_auditai (nirikshak_bridge.py)
- frontend/src (disambiguation/page.tsx)
- backend/docker-compose.yml (postgres)
- nirikshak/nirikshak (chainage.py)
- backend/dpr_auditai (boq.py)
- frontend/src (react)
- frontend/src (AppNav())
- backend/dpr_auditai (schemas.py)
- backend/tests (run_engine_c())
- backend/dpr_auditai (record_audit_event())
- backend/dpr_auditai (engine_a.py)
- backend/dpr_auditai (structure_linker.py)
- nirikshak/nirikshak (extract_alignment_curves())
- backend/dpr_auditai (sqlalchemy)
- nirikshak/nirikshak (nirikshak/models.py)
- backend/dpr_auditai (EvidenceVerifier)
- frontend/src (exports/page.tsx)
- nirikshak/nirikshak (HarnessReport)
- backend/tests (test_postgres_live_rls.py)
- nirikshak/nirikshak (_section_above())
- nirikshak/nirikshak (_road_kind())
- nirikshak/nirikshak (RoadTable)
- frontend/postcss.config.mjs (postcss.config.mjs)
- backend/pyproject.toml (dpr-auditai-backend)

## God Nodes (most connected - your core abstractions)
1. `BundleFacts` - 65 edges
2. `Project` - 62 edges
3. `Settings` - 44 edges
4. `UserContext` - 40 edges
5. `execute_audit_pipeline()` - 38 edges
6. `VaultService` - 34 edges
7. `DocumentSet` - 33 edges
8. `_eval_case()` - 31 edges
9. `Document` - 28 edges
10. `Finding` - 27 edges

## Surprising Connections (you probably didn't know these)
- `test_chainage_decimal_suffix_and_bounds()` --calls--> `parse_chainage()`  [INFERRED]
  backend/tests/test_spatial_chainage.py → nirikshak/nirikshak/ingest/chainage.py
- `_eval_case()` --uses--> `Settings`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/config.py
- `_eval_case()` --uses--> `Project`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/db/models.py
- `run_engine_a()` --uses--> `BundleFacts`  [INFERRED]
  backend/dpr_auditai/engines/engine_a.py → nirikshak/nirikshak/extract/bundle.py
- `run_engine_a()` --calls--> `fmt()`  [INFERRED]
  backend/dpr_auditai/engines/engine_a.py → nirikshak/nirikshak/ingest/chainage.py
- `run_engine_b()` --uses--> `BundleFacts`  [INFERRED]
  backend/dpr_auditai/engines/engine_b.py → nirikshak/nirikshak/extract/bundle.py

## Import Cycles
- None detected.

## Communities (64 total, 24 thin omitted)

### Community 0 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.06
Nodes (31): downgrade(), upgrade(), download_export(), get_export_seal(), _load_export_context(), AuditLog, AuditRun, Base (+23 more)

### Community 1 - "backend/dpr_auditai (document_registry.py)"
Cohesion: 0.06
Nodes (23): list_documents(), patch_document_authority(), stream_document_file(), upload_documents(), render_evidence(), Document, DocumentRevision, CompletenessTemplateItem (+15 more)

### Community 2 - "backend/dpr_auditai (router.py)"
Cohesion: 0.07
Nodes (24): extract_dxf_conditional(), extract_pdf_document(), IntelRouter, _paddle_ocr_fallback(), _page_raster_stats(), PdfExtractionMeta, _pdfplumber_tables(), read_xlsx_bounded() (+16 more)

### Community 3 - "frontend/package.json (package.json)"
Cohesion: 0.05
Nodes (45): compat, __dirname, eslintConfig, __filename, dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0 (+37 more)

### Community 4 - "nirikshak/nirikshak (engine.py)"
Cohesion: 0.13
Nodes (28): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), _criterion(), Structure, fmt(), CheckResult, SourceRef, _obs(), r001_appendix_a4() (+20 more)

### Community 5 - "backend/dpr_auditai (uuid)"
Cohesion: 0.13
Nodes (13): lifespan(), _ensure_default_users(), User, create_engine_and_sessionmaker(), get_scoped_db(), init_schema(), seed_rule_definitions(), hash_password() (+5 more)

### Community 6 - "nirikshak/nirikshak (app.py)"
Cohesion: 0.13
Nodes (22): evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main(), page_accuracy(), page_coverage() (+14 more)

### Community 7 - "nirikshak/nirikshak (DocumentSet)"
Cohesion: 0.13
Nodes (10): _make_verifier(), Document, DocumentSet, _bbox_for(), crop_with_context(), _page_image(), page_with_highlight(), png_bytes() (+2 more)

### Community 8 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.16
Nodes (22): _bridge_kind(), build_facts(), check_appendix_a4(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec() (+14 more)

### Community 9 - "backend/dpr_auditai (security/__init__.py)"
Cohesion: 0.16
Nodes (9): get_current_user(), get_me(), login(), refresh_token(), create_access_token(), create_refresh_token(), decode_token(), verify_password() (+1 more)

### Community 10 - "frontend/src (types.ts)"
Cohesion: 0.12
Nodes (22): CorridorPage(), CorridorStripViewer(), CorridorStripViewerProps, formatChainage(), SelectedItem, SEV_COLOR, sampleCorridor, getCorridor() (+14 more)

### Community 11 - "backend/dpr_auditai (deps.py)"
Cohesion: 0.14
Nodes (7): get_app_settings(), get_db(), get_project_scope(), get_session_maker(), get_vault(), get_audit_status(), trigger_audit()

### Community 12 - "backend/dpr_auditai (Project)"
Cohesion: 0.22
Nodes (13): create_project(), delete_project(), get_completeness(), get_project_audit_logs(), get_project_corridor(), get_project_dashboard(), get_project_summary(), list_projects() (+5 more)

### Community 13 - "backend/alembic (config.py)"
Cohesion: 0.11
Nodes (7): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), get_settings(), PostgreSQL 16 SET LOCAL RLS & AES-256-GCM Vault, FastAPI Backend & PostgreSQL 16 RLS Architecture (backend/README.md)

### Community 14 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.15
Nodes (14): BundleFacts, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts(), _duplicate(), _first_curve(), Injection (+6 more)

### Community 15 - "frontend/src (review/page.tsx)"
Cohesion: 0.16
Nodes (17): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), ReviewPage(), handleTransition(), EvidenceInspectorPdfJs(), renderWithPdfJs(), EvidenceInspectorPdfJsProps, BOQ_BADGE, FindingStatusPanel() (+9 more)

### Community 16 - "ground_truth/runner.py (runner.py)"
Cohesion: 0.17
Nodes (9): test_ground_truth_isolated_from_harness_and_passes(), Isolated Ground Truth Evaluation Docs (ground_truth/README.md), main(), _make_pdf(), _matches_pred(), MatchStats, run_all(), _score_predictions() (+1 more)

### Community 17 - "backend/dpr_auditai (Settings)"
Cohesion: 0.15
Nodes (8): create_app(), Settings, narrate_finding_local(), validate_narration_numbers(), assert_no_external_ai_egress(), ExternalAIEgressError, test_api_end_to_end_workflow(), test_egress_guard_blocks_external_ai()

### Community 18 - "backend/dpr_auditai (worker.py)"
Cohesion: 0.12
Nodes (4): _build_corridor_telemetry(), execute_audit_pipeline(), _set_stage(), reconcile_reaudit_findings()

### Community 19 - "nirikshak/nirikshak (loader.py)"
Cohesion: 0.15
Nodes (8): _cache_path(), default_bundle_dir(), _doc_id(), _kind_for(), load_bundle(), _safe_join(), stage_uploaded_files(), UploadStagingTests

### Community 20 - "nirikshak/nirikshak (re)"
Cohesion: 0.14
Nodes (12): _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text(), is_int(), numeric() (+4 more)

### Community 21 - "backend/dpr_auditai (findings.py)"
Cohesion: 0.16
Nodes (6): get_evaluation_metrics(), list_findings(), patch_finding_status(), transition_finding(), require_role(), test_rbac_role_boundaries()

### Community 22 - "backend/dpr_auditai (spatial.py)"
Cohesion: 0.18
Nodes (8): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_chainage_decimal_suffix_and_bounds(), test_side_direction_and_basis_isolated_key(), Canonical Project Model & Chainage Normalization

### Community 23 - "frontend/src (completeness/page.tsx)"
Cohesion: 0.18
Nodes (16): @testing-library/react@^16.3.0, vitest@^3.0.5, CompletenessPage(), handleOverride(), CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, sampleChecks (+8 more)

### Community 24 - "frontend/src (api-client.ts)"
Cohesion: 0.28
Nodes (17): ProjectsPage(), handleCreate(), handleLoadSampleBundle(), handleUploadAndAudit(), API_BASE, apiFetch(), createProject(), getAuditStatus() (+9 more)

### Community 25 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 26 - "backend/dpr_auditai (nirikshak_bridge.py)"
Cohesion: 0.18
Nodes (4): ensure_nirikshak_on_path(), extract_report_cost_and_contamination(), test_engine_a_xdoc_cost_drift_and_contamination(), 7-Point Evidence Verifier

### Community 27 - "frontend/src (disambiguation/page.tsx)"
Cohesion: 0.20
Nodes (13): DisambiguationPage(), handleResolve(), DisambiguationQueue(), DisambiguationQueueProps, sampleMatches, getProjectSummary(), listDisambiguation(), resolveDisambiguation() (+5 more)

### Community 28 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 29 - "nirikshak/nirikshak (chainage.py)"
Cohesion: 0.14
Nodes (8): extract_extent(), _decimal_km_to_m(), fmt_km(), nearest(), overlap(), parse_all(), parse_chainage(), parse_range()

### Community 30 - "backend/dpr_auditai (boq.py)"
Cohesion: 0.22
Nodes (7): run_engine_b(), BoqAuditPayload, extract_boq_payload(), _select_recap_sheet(), _to_float(), test_engine_b_ham_epc_utility_gst_and_three_way_classification(), test_boq_recap_wide_columns_and_duplicate_sheets()

### Community 31 - "frontend/src (react)"
Cohesion: 0.15
Nodes (8): nextConfig, metadata, LoginPage(), handleSubmit(), login(), setAuthSession(), next, react

### Community 32 - "frontend/src (AppNav())"
Cohesion: 0.23
Nodes (12): EvaluationPage(), fmtInr(), fmtKm(), ProjectDashboardPage(), AppNav(), AppNavProps, clearAuthSession(), getEvaluation() (+4 more)

### Community 33 - "backend/dpr_auditai (schemas.py)"
Cohesion: 0.25
Nodes (11): AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest, DocumentRead, FindingRead, FindingTransitionRequest, LoginRequest (+3 more)

### Community 34 - "backend/tests (run_engine_c())"
Cohesion: 0.26
Nodes (6): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases(), Curve

### Community 35 - "backend/dpr_auditai (record_audit_event())"
Cohesion: 0.21
Nodes (3): list_disambiguation(), resolve_disambiguation(), record_audit_event()

### Community 36 - "backend/dpr_auditai (engine_a.py)"
Cohesion: 0.29
Nodes (5): SevenPointEvidence, CandidateFinding, _convert_nirikshak_evidence(), run_engine_a(), test_verifier_four_modes()

### Community 37 - "backend/dpr_auditai (structure_linker.py)"
Cohesion: 0.31
Nodes (5): Structure, UncertainMatch, link_structures(), LinkResult, run_prelink_r008()

### Community 38 - "nirikshak/nirikshak (extract_alignment_curves())"
Cohesion: 0.24
Nodes (6): extract_alignment_curves(), _cell(), extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 42 - "frontend/src (exports/page.tsx)"
Cohesion: 0.36
Nodes (7): ExportsPage(), handleDownload(), AuditTrailTable(), exportUrl(), AuditLogItem, ProjectSummary, SignoffSeal

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 367 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (record_audit_event())`, `backend/dpr_auditai (structure_linker.py)`, `backend/dpr_auditai (uuid)`, `backend/dpr_auditai (sqlalchemy)`, `backend/dpr_auditai (deps.py)`, `backend/tests (test_postgres_live_rls.py)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (findings.py)`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `BundleFacts` (e.g. with `run_engine_a()` and `run_engine_b()`) actually correct?**
  _`BundleFacts` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `backend/dpr_auditai (db/models.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.05622489959839357 - nodes in this community are weakly interconnected._
- **Why does `execute_audit_pipeline()` connect `backend/dpr_auditai (worker.py)` to `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (document_registry.py)`, `backend/tests (run_engine_c())`, `backend/dpr_auditai (router.py)`, `backend/dpr_auditai (engine_a.py)`, `backend/dpr_auditai (uuid)`, `nirikshak/nirikshak (extract_alignment_curves())`, `backend/dpr_auditai (structure_linker.py)`, `backend/dpr_auditai (record_audit_event())`, `backend/dpr_auditai (EvidenceVerifier)`, `backend/dpr_auditai (deps.py)`, `backend/dpr_auditai (Project)`, `backend/dpr_auditai (Settings)`, `backend/dpr_auditai (spatial.py)`, `backend/dpr_auditai (nirikshak_bridge.py)`, `backend/dpr_auditai (boq.py)`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 37 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 37 INFERRED edges - model-reasoned connections that need verification._
- **Should `backend/dpr_auditai (document_registry.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.058385093167701865 - nodes in this community are weakly interconnected._