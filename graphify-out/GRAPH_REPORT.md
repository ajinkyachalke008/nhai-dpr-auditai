# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 166 files · ~65,900 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1133 nodes · 3556 edges · 72 communities (48 shown, 24 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 334 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- backend/dpr_auditai (Settings)
- backend/dpr_auditai (Project)
- backend/tests (uuid)
- nirikshak/nirikshak (engine.py)
- backend/dpr_auditai (security/__init__.py)
- frontend/src (NewDprWizard.tsx)
- frontend/src (api-client.ts)
- backend/dpr_auditai (db/models.py)
- backend/dpr_auditai (schemas.py)
- backend/dpr_auditai (io)
- frontend/src (review/page.tsx)
- frontend/src (AppShell())
- nirikshak/nirikshak (run.py)
- backend/dpr_auditai (worker.py)
- nirikshak/nirikshak (re)
- nirikshak/nirikshak (DocumentSet)
- nirikshak/nirikshak (bundle.py)
- nirikshak/nirikshak (BundleFacts)
- nirikshak/nirikshak (loader.py)
- ground_truth/runner.py (runner.py)
- backend/dpr_auditai (VaultService)
- backend/dpr_auditai (typing)
- nirikshak/samples (exporter.py)
- backend/dpr_auditai (documents.py)
- frontend/src (completeness/page.tsx)
- frontend/src (UnifiedAuditConsole.tsx)
- frontend/tsconfig.json (compilerOptions)
- nirikshak/nirikshak (chainage.py)
- backend/docker-compose.yml (postgres)
- backend/dpr_auditai (exports.py)
- backend/dpr_auditai (SevenPointEvidence)
- frontend/src (apiFetch())
- backend/dpr_auditai (engine_b.py)
- nirikshak/app.py (app.py)
- backend/tests (test_corridor_and_export_seal.py)
- frontend/src (react)
- backend/dpr_auditai (nirikshak_bridge.py)
- nirikshak/nirikshak (Document)
- nirikshak/nirikshak (extract_alignment_curves())
- backend/dpr_auditai (auxiliary.py)
- backend/dpr_auditai (document_registry.py)
- frontend/package.json (devDependencies)
- backend/tests (run_engine_c())
- frontend/package.json (package.json)
- nirikshak/nirikshak (nirikshak/models.py)
- backend/dpr_auditai (completeness.py)
- backend/dpr_auditai (verifier/render.py)
- frontend/eslint.config.mjs (eslint.config.mjs)
- nirikshak/nirikshak (Table)
- nirikshak/nirikshak (HarnessReport)
- frontend/package.json (dependencies)
- backend/dpr_auditai (GUID)
- frontend/package.json (scripts)
- frontend/package.json (vitest.config.ts)
- frontend/src (layout.tsx)
- frontend/package.json (@testing-library/jest-dom)
- frontend/package.json (@types/react@^19.1.0)
- frontend/postcss.config.mjs (postcss.config.mjs)
- backend/pyproject.toml (dpr-auditai-backend)

## God Nodes (most connected - your core abstractions)
1. `BundleFacts` - 65 edges
2. `Project` - 62 edges
3. `Settings` - 44 edges
4. `UnifiedAuditConsole()` - 41 edges
5. `UserContext` - 40 edges
6. `execute_audit_pipeline()` - 38 edges
7. `AppShell()` - 36 edges
8. `VaultService` - 34 edges
9. `DocumentSet` - 33 edges
10. `_eval_case()` - 31 edges

## Surprising Connections (you probably didn't know these)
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
- `run_engine_c()` --uses--> `BundleFacts`  [INFERRED]
  backend/dpr_auditai/engines/engine_c.py → nirikshak/nirikshak/extract/bundle.py

## Import Cycles
- None detected.

## Communities (72 total, 24 thin omitted)

### Community 0 - "backend/dpr_auditai (Settings)"
Cohesion: 0.06
Nodes (23): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), create_app(), login(), refresh_token(), get_settings() (+15 more)

### Community 1 - "backend/dpr_auditai (Project)"
Cohesion: 0.09
Nodes (22): get_app_settings(), get_current_user(), get_db(), get_project_scope(), get_session_maker(), get_audit_status(), trigger_audit(), create_project() (+14 more)

### Community 2 - "backend/tests (uuid)"
Cohesion: 0.12
Nodes (17): lifespan(), _ensure_default_users(), AuditLog, User, create_engine_and_sessionmaker(), get_scoped_db(), init_schema(), hash_password() (+9 more)

### Community 3 - "nirikshak/nirikshak (engine.py)"
Cohesion: 0.13
Nodes (28): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), _criterion(), Structure, fmt(), CheckResult, SourceRef, _obs(), r001_appendix_a4() (+20 more)

### Community 4 - "backend/dpr_auditai (security/__init__.py)"
Cohesion: 0.10
Nodes (9): list_disambiguation(), resolve_disambiguation(), get_evaluation_metrics(), DisambiguationResolveRequest, FindingTransition, transition_finding(), record_audit_event(), require_role() (+1 more)

### Community 5 - "frontend/src (NewDprWizard.tsx)"
Cohesion: 0.12
Nodes (25): nextConfig, ProjectDashboardPage(), ProjectsPage(), handleRefreshSample(), AppShellProps, ACCEPTED_EXTS, categorizeFileName(), DocCategory (+17 more)

### Community 6 - "frontend/src (api-client.ts)"
Cohesion: 0.11
Nodes (27): CorridorPage(), CorridorStripViewer(), CorridorStripViewerProps, formatChainage(), SelectedItem, SEV_COLOR, sampleCorridor, API_BASE (+19 more)

### Community 7 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.12
Nodes (11): downgrade(), upgrade(), Base, RuleDefinition, Structure, UncertainMatch, _utcnow(), seed_rule_definitions() (+3 more)

### Community 8 - "backend/dpr_auditai (schemas.py)"
Cohesion: 0.12
Nodes (14): get_me(), list_findings(), patch_finding_status(), render_evidence(), AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DocumentRead (+6 more)

### Community 9 - "backend/dpr_auditai (io)"
Cohesion: 0.13
Nodes (13): extract_dxf_conditional(), extract_pdf_document(), IntelRouter, _paddle_ocr_fallback(), _page_raster_stats(), PdfExtractionMeta, _pdfplumber_tables(), read_xlsx_bounded() (+5 more)

### Community 10 - "frontend/src (review/page.tsx)"
Cohesion: 0.12
Nodes (21): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), ReviewPage(), handleTransition(), EvidenceInspectorPdfJs(), renderWithPdfJs(), EvidenceInspectorPdfJsProps, BOQ_BADGE, FindingStatusPanel() (+13 more)

### Community 11 - "frontend/src (AppShell())"
Cohesion: 0.24
Nodes (24): AppNav(), AppNavProps, AppShell(), BaseIcon(), IconAlertTriangle(), IconChevronLeft(), IconChevronRight(), IconClock() (+16 more)

### Community 12 - "nirikshak/nirikshak (run.py)"
Cohesion: 0.15
Nodes (12): test_nirikshak_docx_uses_actual_rule_count(), main(), run_harness(), attach_spreadsheets(), _project_line(), to_docx(), to_json(), to_markdown() (+4 more)

### Community 13 - "backend/dpr_auditai (worker.py)"
Cohesion: 0.12
Nodes (7): _build_corridor_telemetry(), execute_audit_pipeline(), _set_stage(), CandidateFinding, _convert_nirikshak_evidence(), run_engine_a(), reconcile_reaudit_findings()

### Community 14 - "nirikshak/nirikshak (re)"
Cohesion: 0.11
Nodes (14): check_appendix_a4(), _road_kind(), _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text() (+6 more)

### Community 15 - "nirikshak/nirikshak (DocumentSet)"
Cohesion: 0.14
Nodes (8): DocumentSet, _bbox_for(), crop_with_context(), _page_image(), page_with_highlight(), png_bytes(), _quote_bbox(), resolve_doc()

### Community 16 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.17
Nodes (18): _bridge_kind(), build_facts(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec(), extract_cost() (+10 more)

### Community 17 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.15
Nodes (14): BundleFacts, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts(), _duplicate(), _first_curve(), Injection (+6 more)

### Community 18 - "nirikshak/nirikshak (loader.py)"
Cohesion: 0.14
Nodes (9): _cache_path(), default_bundle_dir(), _doc_id(), _kind_for(), load_bundle(), Page, _safe_join(), stage_uploaded_files() (+1 more)

### Community 19 - "ground_truth/runner.py (runner.py)"
Cohesion: 0.17
Nodes (8): test_ground_truth_isolated_from_harness_and_passes(), Isolated Ground Truth Evaluation Docs (ground_truth/README.md), _make_pdf(), _matches_pred(), MatchStats, run_all(), _score_predictions(), _seed_ground_truth_cases()

### Community 20 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.20
Nodes (3): stream_document_file(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred()

### Community 21 - "backend/dpr_auditai (typing)"
Cohesion: 0.16
Nodes (7): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_side_direction_and_basis_isolated_key(), Canonical Project Model & Chainage Normalization

### Community 22 - "nirikshak/samples (exporter.py)"
Cohesion: 0.17
Nodes (10): _primary_evidence_caption(), _build_cost_and_tcs_xlsx(), _build_curves_xlsx(), _build_pdf(), main(), _schedule_a(), _schedule_b(), _schedule_c() (+2 more)

### Community 23 - "backend/dpr_auditai (documents.py)"
Cohesion: 0.21
Nodes (8): list_documents(), patch_document_authority(), upload_documents(), Document, DocumentRevision, _authority_sort_key(), override_document_authority(), resolve_authority_precedence()

### Community 24 - "frontend/src (completeness/page.tsx)"
Cohesion: 0.19
Nodes (15): CompletenessPage(), handleOverride(), CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, sampleChecks, sampleDocs, handleOverrideDoc() (+7 more)

### Community 25 - "frontend/src (UnifiedAuditConsole.tsx)"
Cohesion: 0.26
Nodes (16): ExportsPage(), handleDownload(), AuditTrailTable(), ConsoleTab, fmtInr(), fmtKm(), SEV_ORDER, UnifiedAuditConsole() (+8 more)

### Community 26 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 27 - "nirikshak/nirikshak (chainage.py)"
Cohesion: 0.13
Nodes (9): test_chainage_decimal_suffix_and_bounds(), extract_extent(), _decimal_km_to_m(), fmt_km(), nearest(), overlap(), parse_all(), parse_chainage() (+1 more)

### Community 28 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 29 - "backend/dpr_auditai (exports.py)"
Cohesion: 0.19
Nodes (7): get_vault(), download_export(), get_export_seal(), _load_export_context(), CompletenessCheck, Finding, test_exporter_all_five_formats()

### Community 30 - "backend/dpr_auditai (SevenPointEvidence)"
Cohesion: 0.21
Nodes (5): SevenPointEvidence, EvidenceVerifier, _make_verifier(), test_verifier_four_modes(), 7-Point Evidence Verifier

### Community 31 - "frontend/src (apiFetch())"
Cohesion: 0.22
Nodes (14): DisambiguationPage(), handleResolve(), DisambiguationQueue(), DisambiguationQueueProps, sampleMatches, handleResolveDisambig(), apiFetch(), getProjectDashboard() (+6 more)

### Community 32 - "backend/dpr_auditai (engine_b.py)"
Cohesion: 0.23
Nodes (7): run_engine_b(), BoqAuditPayload, extract_boq_payload(), _select_recap_sheet(), _to_float(), test_engine_b_ham_epc_utility_gst_and_three_way_classification(), test_boq_recap_wide_columns_and_duplicate_sheets()

### Community 33 - "nirikshak/app.py (app.py)"
Cohesion: 0.31
Nodes (12): evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main(), page_accuracy(), page_coverage() (+4 more)

### Community 34 - "backend/tests (test_corridor_and_export_seal.py)"
Cohesion: 0.25
Nodes (7): compute_signoff_seal(), export_bundle(), _build_test_kmz(), _make_sample_pdf_bytes(), test_corridor_endpoint_and_export_seal_api(), test_cropped_png_and_seal_state_flip(), test_kmz_haversine_tracks_and_markers()

### Community 35 - "frontend/src (react)"
Cohesion: 0.22
Nodes (12): EvaluationPage(), LoginPage(), handleSubmit(), IconCheckCircle(), AnimatedNumber(), SEV_CONFIG, STATUS_STYLE, StatusBadge() (+4 more)

### Community 36 - "backend/dpr_auditai (nirikshak_bridge.py)"
Cohesion: 0.21
Nodes (3): ensure_nirikshak_on_path(), extract_report_cost_and_contamination(), test_engine_a_xdoc_cost_drift_and_contamination()

### Community 37 - "nirikshak/nirikshak (Document)"
Cohesion: 0.18
Nodes (6): extract_road_tables(), RangeRow, RoadTable, _section_above(), _text_above(), Document

### Community 38 - "nirikshak/nirikshak (extract_alignment_curves())"
Cohesion: 0.21
Nodes (7): extract_alignment_curves(), _cell(), Curve, extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 39 - "backend/dpr_auditai (auxiliary.py)"
Cohesion: 0.24
Nodes (5): _downsample_points(), extract_kmz_coordinates(), extract_pptx_text(), _haversine_km(), _parse_coord_tokens()

### Community 40 - "backend/dpr_auditai (document_registry.py)"
Cohesion: 0.26
Nodes (5): _check_magic_and_pages(), classify_doc_type(), _expand_uploads(), parse_revision_and_date(), stage_and_register_upload()

### Community 41 - "frontend/package.json (devDependencies)"
Cohesion: 0.15
Nodes (13): devDependencies, jsdom@^26.0.0, tailwindcss@^4.0.0, @tailwindcss/postcss@^4.0.0, @testing-library/react@^16.3.0, @types/react-dom@^19.1.0, typescript@^5.7.2, vitest@^3.0.5 (+5 more)

### Community 42 - "backend/tests (run_engine_c())"
Cohesion: 0.31
Nodes (5): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases()

### Community 43 - "frontend/package.json (package.json)"
Cohesion: 0.20
Nodes (9): eslint@^9.18.0, eslint-config-next@15.5.0, @types/node@^22.10.0, name, private, version, eslint, eslint-config-next (+1 more)

### Community 45 - "backend/dpr_auditai (completeness.py)"
Cohesion: 0.31
Nodes (3): CompletenessTemplateItem, evaluate_completeness(), template_for_project()

### Community 47 - "frontend/eslint.config.mjs (eslint.config.mjs)"
Cohesion: 0.25
Nodes (6): compat, __dirname, eslintConfig, __filename, @eslint/eslintrc@^3.2.0, @eslint/eslintrc

### Community 50 - "frontend/package.json (dependencies)"
Cohesion: 0.29
Nodes (7): dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0, react-dom@19.1.0, pdfjs-dist, react-dom

### Community 52 - "frontend/package.json (scripts)"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, start, test

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 377 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/tests (uuid)`, `backend/tests (test_corridor_and_export_seal.py)`, `backend/dpr_auditai (security/__init__.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (schemas.py)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (completeness.py)`, `backend/dpr_auditai (VaultService)`, `nirikshak/samples (exporter.py)`, `backend/dpr_auditai (documents.py)`, `backend/dpr_auditai (exports.py)`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `BundleFacts` (e.g. with `run_engine_a()` and `run_engine_b()`) actually correct?**
  _`BundleFacts` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `backend/dpr_auditai (Settings)` be split into smaller, more focused modules?**
  _Cohesion score 0.0625 - nodes in this community are weakly interconnected._
- **Why does `execute_audit_pipeline()` connect `backend/dpr_auditai (worker.py)` to `backend/dpr_auditai (Settings)`, `backend/dpr_auditai (Project)`, `backend/tests (uuid)`, `backend/dpr_auditai (engine_b.py)`, `backend/dpr_auditai (nirikshak_bridge.py)`, `backend/dpr_auditai (security/__init__.py)`, `nirikshak/nirikshak (extract_alignment_curves())`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (auxiliary.py)`, `backend/dpr_auditai (io)`, `backend/tests (run_engine_c())`, `backend/dpr_auditai (completeness.py)`, `nirikshak/nirikshak (DocumentSet)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (typing)`, `backend/dpr_auditai (documents.py)`, `backend/dpr_auditai (SevenPointEvidence)`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Are the 37 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 37 INFERRED edges - model-reasoned connections that need verification._
- **Should `backend/dpr_auditai (Project)` be split into smaller, more focused modules?**
  _Cohesion score 0.09433962264150944 - nodes in this community are weakly interconnected._