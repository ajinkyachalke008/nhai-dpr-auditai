# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 169 files · ~66,813 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1140 nodes · 3608 edges · 65 communities (41 shown, 24 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 334 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- nirikshak/nirikshak (app.py)
- backend/dpr_auditai (Settings)
- backend/dpr_auditai (Project)
- backend/dpr_auditai (uuid)
- frontend/src (types.ts)
- nirikshak/nirikshak (bundle.py)
- frontend/src (UnifiedAuditConsole.tsx)
- backend/dpr_auditai (db/models.py)
- nirikshak/nirikshak (engine.py)
- frontend/src (AppShell.tsx)
- nirikshak/nirikshak (tables.py)
- backend/dpr_auditai (router.py)
- backend/dpr_auditai (test_corridor_and_export_seal.py)
- backend/dpr_auditai (VaultService)
- nirikshak/nirikshak (BundleFacts)
- backend/dpr_auditai (typing)
- backend/dpr_auditai (document_registry.py)
- frontend/src (api-client.ts)
- backend/dpr_auditai (nirikshak_bridge.py)
- backend/dpr_auditai (exporter.py)
- nirikshak/samples (generate_sample_bundle.py)
- frontend/src (exports/page.tsx)
- backend/dpr_auditai (spatial.py)
- frontend/tsconfig.json (compilerOptions)
- backend/dpr_auditai (execute_audit_pipeline())
- ground_truth/runner.py (runner.py)
- backend/docker-compose.yml (postgres)
- frontend/src (completeness/page.tsx)
- backend/alembic (env.py)
- backend/dpr_auditai (engine_b.py)
- frontend/src (IconShieldCheck())
- backend/tests (run_engine_c())
- frontend/package.json (devDependencies)
- backend/dpr_auditai (disambiguation.py)
- nirikshak/nirikshak (DocumentSet)
- backend/dpr_auditai (engine_a.py)
- nirikshak/nirikshak (nirikshak/models.py)
- frontend/package.json (package.json)
- backend/dpr_auditai (completeness.py)
- nirikshak/nirikshak (extract_curves())
- frontend/eslint.config.mjs (eslint.config.mjs)
- nirikshak/nirikshak (HarnessReport)
- frontend/package.json (dependencies)
- backend/dpr_auditai (GUID)
- frontend/package.json (scripts)
- nirikshak/nirikshak (AuditResult)
- frontend/package.json (vitest.config.ts)
- frontend/src (layout.tsx)
- frontend/package.json (@testing-library/jest-dom)
- frontend/package.json (@types/react@^19.1.0)
- frontend/postcss.config.mjs (postcss.config.mjs)
- backend/pyproject.toml (dpr-auditai-backend)

## God Nodes (most connected - your core abstractions)
1. `BundleFacts` - 65 edges
2. `Project` - 62 edges
3. `UnifiedAuditConsole()` - 46 edges
4. `Settings` - 44 edges
5. `UserContext` - 40 edges
6. `execute_audit_pipeline()` - 38 edges
7. `AppShell()` - 37 edges
8. `VaultService` - 34 edges
9. `DocumentSet` - 33 edges
10. `_eval_case()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `test_chainage_decimal_suffix_and_bounds()` --calls--> `parse_chainage()`  [INFERRED]
  backend/tests/test_spatial_chainage.py → nirikshak/nirikshak/ingest/chainage.py
- `_eval_case()` --uses--> `Settings`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/config.py
- `_eval_case()` --uses--> `User`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/db/models.py
- `_eval_case()` --uses--> `Project`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/db/models.py
- `run_engine_a()` --uses--> `BundleFacts`  [INFERRED]
  backend/dpr_auditai/engines/engine_a.py → nirikshak/nirikshak/extract/bundle.py
- `run_engine_a()` --calls--> `fmt()`  [INFERRED]
  backend/dpr_auditai/engines/engine_a.py → nirikshak/nirikshak/ingest/chainage.py

## Import Cycles
- None detected.

## Communities (65 total, 24 thin omitted)

### Community 0 - "nirikshak/nirikshak (app.py)"
Cohesion: 0.06
Nodes (35): evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main(), page_accuracy(), page_coverage() (+27 more)

### Community 1 - "backend/dpr_auditai (Settings)"
Cohesion: 0.07
Nodes (20): get_app_settings(), get_current_user(), create_app(), login(), refresh_token(), get_settings(), Settings, TokenResponse (+12 more)

### Community 2 - "backend/dpr_auditai (Project)"
Cohesion: 0.08
Nodes (28): get_db(), get_project_scope(), get_session_maker(), get_audit_status(), trigger_audit(), get_me(), list_documents(), download_export() (+20 more)

### Community 3 - "backend/dpr_auditai (uuid)"
Cohesion: 0.10
Nodes (20): lifespan(), _ensure_default_users(), AuditLog, Structure, UncertainMatch, User, create_engine_and_sessionmaker(), get_scoped_db() (+12 more)

### Community 4 - "frontend/src (types.ts)"
Cohesion: 0.08
Nodes (34): CorridorStripViewerProps, formatChainage(), SelectedItem, SEV_COLOR, DisambiguationQueue(), DisambiguationQueueProps, BOQ_BADGE, FindingStatusPanelProps (+26 more)

### Community 5 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.11
Nodes (27): _bridge_kind(), build_facts(), check_appendix_a4(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec() (+19 more)

### Community 6 - "frontend/src (UnifiedAuditConsole.tsx)"
Cohesion: 0.15
Nodes (31): EvaluationPage(), CorridorPage(), ReviewPage(), handleTransition(), CorridorStripViewer(), FindingStatusPanel(), IconAlertTriangle(), AnimatedNumber() (+23 more)

### Community 7 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.11
Nodes (10): downgrade(), upgrade(), Base, Finding, FindingTransition, RuleDefinition, _utcnow(), seed_rule_definitions() (+2 more)

### Community 8 - "nirikshak/nirikshak (engine.py)"
Cohesion: 0.17
Nodes (26): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), _criterion(), fmt(), CheckResult, SourceRef, _obs(), r001_appendix_a4(), r002_required_docs() (+18 more)

### Community 9 - "frontend/src (AppShell.tsx)"
Cohesion: 0.16
Nodes (30): nextConfig, ProjectDashboardPage(), ProjectsPage(), AppShell(), AppShellProps, NewDprWizardProps, BaseIcon(), IconChevronLeft() (+22 more)

### Community 10 - "nirikshak/nirikshak (tables.py)"
Cohesion: 0.08
Nodes (18): _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text(), is_int(), numeric() (+10 more)

### Community 11 - "backend/dpr_auditai (router.py)"
Cohesion: 0.10
Nodes (15): extract_alignment_curves(), extract_dxf_conditional(), extract_pdf_document(), IntelRouter, _paddle_ocr_fallback(), _page_raster_stats(), PdfExtractionMeta, _pdfplumber_tables() (+7 more)

### Community 12 - "backend/dpr_auditai (test_corridor_and_export_seal.py)"
Cohesion: 0.13
Nodes (13): _downsample_points(), extract_kmz_coordinates(), extract_pptx_text(), _haversine_km(), _parse_coord_tokens(), _expand_uploads(), render_evidence_crop_for_finding(), render_pdf_evidence_png() (+5 more)

### Community 13 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.12
Nodes (6): stream_document_file(), render_evidence(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred(), PostgreSQL 16 SET LOCAL RLS & AES-256-GCM Vault, FastAPI Backend & PostgreSQL 16 RLS Architecture (backend/README.md)

### Community 14 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.12
Nodes (17): BundleFacts, Structure, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts(), _duplicate(), _first_curve() (+9 more)

### Community 15 - "backend/dpr_auditai (typing)"
Cohesion: 0.12
Nodes (13): get_vault(), patch_document_authority(), patch_finding_status(), AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest, DocumentRead (+5 more)

### Community 16 - "backend/dpr_auditai (document_registry.py)"
Cohesion: 0.12
Nodes (10): upload_documents(), DocumentRevision, _check_magic_and_pages(), classify_doc_type(), parse_revision_and_date(), stage_and_register_upload(), _authority_sort_key(), override_document_authority() (+2 more)

### Community 17 - "frontend/src (api-client.ts)"
Cohesion: 0.17
Nodes (23): DisambiguationPage(), handleResolve(), handleRefreshSample(), ACCEPTED_EXTS, categorizeFileName(), DocCategory, fmtBytes(), NewDprWizard() (+15 more)

### Community 18 - "backend/dpr_auditai (nirikshak_bridge.py)"
Cohesion: 0.16
Nodes (6): ensure_nirikshak_on_path(), extract_report_cost_and_contamination(), test_engine_a_xdoc_cost_drift_and_contamination(), _make_verifier(), test_verifier_four_modes(), 7-Point Evidence Verifier

### Community 19 - "backend/dpr_auditai (exporter.py)"
Cohesion: 0.17
Nodes (5): compute_signoff_seal(), export_bundle(), _primary_evidence_caption(), test_exporter_all_five_formats(), test_nirikshak_docx_uses_actual_rule_count()

### Community 20 - "nirikshak/samples (generate_sample_bundle.py)"
Cohesion: 0.16
Nodes (11): _minimal_xlsx_bytes(), Table, _build_cost_and_tcs_xlsx(), _build_curves_xlsx(), _build_pdf(), main(), _schedule_a(), _schedule_b() (+3 more)

### Community 21 - "frontend/src (exports/page.tsx)"
Cohesion: 0.18
Nodes (16): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), ExportsPage(), handleDownload(), AuditTrailTable(), EvidenceInspectorPdfJs(), renderWithPdfJs(), IconClock(), handleDownload() (+8 more)

### Community 22 - "backend/dpr_auditai (spatial.py)"
Cohesion: 0.18
Nodes (8): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_chainage_decimal_suffix_and_bounds(), test_side_direction_and_basis_isolated_key(), Canonical Project Model & Chainage Normalization

### Community 23 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 24 - "backend/dpr_auditai (execute_audit_pipeline())"
Cohesion: 0.14
Nodes (4): _build_corridor_telemetry(), execute_audit_pipeline(), _set_stage(), EvidenceVerifier

### Community 25 - "ground_truth/runner.py (runner.py)"
Cohesion: 0.24
Nodes (9): Isolated Ground Truth Evaluation Docs (ground_truth/README.md), _eval_case(), main(), _make_pdf(), _matches_pred(), MatchStats, run_all(), _score_predictions() (+1 more)

### Community 26 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 27 - "frontend/src (completeness/page.tsx)"
Cohesion: 0.21
Nodes (14): CompletenessPage(), handleOverride(), CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, EvidenceInspectorPdfJsProps, sampleChecks, sampleDocs (+6 more)

### Community 28 - "backend/alembic (env.py)"
Cohesion: 0.17
Nodes (5): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), test_ground_truth_isolated_from_harness_and_passes()

### Community 29 - "backend/dpr_auditai (engine_b.py)"
Cohesion: 0.23
Nodes (7): run_engine_b(), BoqAuditPayload, extract_boq_payload(), _select_recap_sheet(), _to_float(), test_engine_b_ham_epc_utility_gst_and_three_way_classification(), test_boq_recap_wide_columns_and_duplicate_sheets()

### Community 30 - "frontend/src (IconShieldCheck())"
Cohesion: 0.26
Nodes (11): LoginPage(), handleSubmit(), AppNav(), AppNavProps, BrandMark(), BrandMarkProps, IconCheckCircle(), IconShieldCheck() (+3 more)

### Community 31 - "backend/tests (run_engine_c())"
Cohesion: 0.24
Nodes (7): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases(), Curve, overlap()

### Community 32 - "frontend/package.json (devDependencies)"
Cohesion: 0.15
Nodes (13): devDependencies, jsdom@^26.0.0, tailwindcss@^4.0.0, @tailwindcss/postcss@^4.0.0, @testing-library/react@^16.3.0, @types/react-dom@^19.1.0, typescript@^5.7.2, vitest@^3.0.5 (+5 more)

### Community 33 - "backend/dpr_auditai (disambiguation.py)"
Cohesion: 0.21
Nodes (5): list_disambiguation(), resolve_disambiguation(), get_evaluation_metrics(), require_role(), test_rbac_role_boundaries()

### Community 35 - "backend/dpr_auditai (engine_a.py)"
Cohesion: 0.33
Nodes (4): SevenPointEvidence, CandidateFinding, _convert_nirikshak_evidence(), run_engine_a()

### Community 37 - "frontend/package.json (package.json)"
Cohesion: 0.20
Nodes (9): eslint@^9.18.0, eslint-config-next@15.5.0, @types/node@^22.10.0, name, private, version, eslint, eslint-config-next (+1 more)

### Community 38 - "backend/dpr_auditai (completeness.py)"
Cohesion: 0.31
Nodes (3): CompletenessTemplateItem, evaluate_completeness(), template_for_project()

### Community 39 - "nirikshak/nirikshak (extract_curves())"
Cohesion: 0.25
Nodes (5): _cell(), extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 40 - "frontend/eslint.config.mjs (eslint.config.mjs)"
Cohesion: 0.25
Nodes (6): compat, __dirname, eslintConfig, __filename, @eslint/eslintrc@^3.2.0, @eslint/eslintrc

### Community 42 - "frontend/package.json (dependencies)"
Cohesion: 0.29
Nodes (7): dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0, react-dom@19.1.0, pdfjs-dist, react-dom

### Community 44 - "frontend/package.json (scripts)"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, start, test

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 378 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (Settings)`, `backend/dpr_auditai (disambiguation.py)`, `backend/dpr_auditai (uuid)`, `backend/dpr_auditai (completeness.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (test_corridor_and_export_seal.py)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (typing)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (exporter.py)`, `backend/dpr_auditai (execute_audit_pipeline())`, `ground_truth/runner.py (runner.py)`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `BundleFacts` (e.g. with `run_engine_a()` and `run_engine_b()`) actually correct?**
  _`BundleFacts` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `nirikshak/nirikshak (app.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.06377151799687011 - nodes in this community are weakly interconnected._
- **Why does `execute_audit_pipeline()` connect `backend/dpr_auditai (execute_audit_pipeline())` to `backend/dpr_auditai (Settings)`, `backend/dpr_auditai (Project)`, `backend/dpr_auditai (uuid)`, `backend/dpr_auditai (engine_a.py)`, `backend/dpr_auditai (completeness.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (router.py)`, `backend/dpr_auditai (test_corridor_and_export_seal.py)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (typing)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (nirikshak_bridge.py)`, `backend/dpr_auditai (spatial.py)`, `backend/dpr_auditai (engine_b.py)`, `backend/tests (run_engine_c())`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Are the 37 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 37 INFERRED edges - model-reasoned connections that need verification._
- **Should `backend/dpr_auditai (Settings)` be split into smaller, more focused modules?**
  _Cohesion score 0.07459505541346974 - nodes in this community are weakly interconnected._