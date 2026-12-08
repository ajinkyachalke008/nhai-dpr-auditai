# Graph Report - NHAI abinivesh  (2026-12-08)

## Corpus Check
- 178 files · ~77,406 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1207 nodes · 3875 edges · 74 communities (50 shown, 24 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 351 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- nirikshak/nirikshak (app.py)
- frontend/src (CorridorStripViewer.tsx)
- backend/dpr_auditai (Settings)
- backend/tests (uuid)
- nirikshak/nirikshak (bundle.py)
- backend/dpr_auditai (io)
- frontend/src (AppShell.tsx)
- nirikshak/nirikshak (engine.py)
- frontend/src (NewDprWizard.tsx)
- nirikshak/nirikshak (tables.py)
- frontend/src (api-client.ts)
- frontend/src (types.ts)
- backend/dpr_auditai (typing)
- backend/dpr_auditai (documents.py)
- backend/dpr_auditai (VaultService)
- frontend/src (react)
- nirikshak/nirikshak (BundleFacts)
- ground_truth/runner.py (runner.py)
- backend/dpr_auditai (db/models.py)
- backend/dpr_auditai (Project)
- backend/dpr_auditai (main.py)
- frontend/src (UnifiedAuditConsole.tsx)
- backend/dpr_auditai (test_corridor_and_export_seal.py)
- backend/dpr_auditai (audits.py)
- backend/dpr_auditai (engine_a.py)
- nirikshak/samples (generate_sample_bundle.py)
- backend/dpr_auditai (spatial.py)
- backend/dpr_auditai (exporter.py)
- frontend/tsconfig.json (compilerOptions)
- backend/dpr_auditai (nirikshak_bridge.py)
- backend/docker-compose.yml (postgres)
- backend/dpr_auditai (engine_b.py)
- frontend/src (evaluation/page.tsx)
- backend/tests (run_engine_c())
- frontend/package.json (devDependencies)
- backend/dpr_auditai (record_audit_event())
- backend/dpr_auditai (Document)
- backend/dpr_auditai (SevenPointEvidence)
- backend/dpr_auditai (document_registry.py)
- backend/dpr_auditai (deps.py)
- backend/dpr_auditai (worker.py)
- backend/dpr_auditai (precedence.py)
- backend/dpr_auditai (structure_linker.py)
- nirikshak/nirikshak (nirikshak/models.py)
- frontend/package.json (package.json)
- backend/alembic (env.py)
- backend/dpr_auditai (completeness.py)
- nirikshak/nirikshak (extract_curves())
- backend/dpr_auditai (verifier/render.py)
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
1. `BundleFacts` - 67 edges
2. `Project` - 64 edges
3. `UnifiedAuditConsole()` - 48 edges
4. `Settings` - 44 edges
5. `UserContext` - 42 edges
6. `execute_audit_pipeline()` - 38 edges
7. `AppShell()` - 37 edges
8. `VaultService` - 34 edges
9. `DocumentSet` - 33 edges
10. `_eval_case()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `test_chainage_decimal_suffix_and_bounds()` --calls--> `parse_chainage()`  [INFERRED]
  backend/tests/test_spatial_chainage.py → nirikshak/nirikshak/ingest/chainage.py
- `_build_corridor_telemetry()` --calls--> `_criterion()`  [INFERRED]
  backend/dpr_auditai/api/worker.py → nirikshak/nirikshak/extract/bundle.py
- `_build_corridor_telemetry()` --calls--> `parse_chainage()`  [INFERRED]
  backend/dpr_auditai/api/worker.py → nirikshak/nirikshak/ingest/chainage.py
- `_eval_case()` --uses--> `Settings`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/config.py
- `_eval_case()` --uses--> `User`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/db/models.py
- `_eval_case()` --uses--> `Project`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/db/models.py

## Import Cycles
- None detected.

## Communities (74 total, 24 thin omitted)

### Community 0 - "nirikshak/nirikshak (app.py)"
Cohesion: 0.05
Nodes (42): test_nirikshak_docx_uses_actual_rule_count(), evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main(), page_accuracy() (+34 more)

### Community 1 - "frontend/src (CorridorStripViewer.tsx)"
Cohesion: 0.11
Nodes (36): AlignmentProfileChart(), AlignmentProfileChartProps, ACI_HEX, DxfCadPreview(), DxfCadPreviewProps, OverviewCorridorRibbon(), OverviewCorridorRibbonProps, StructureClearanceDiagram() (+28 more)

### Community 2 - "backend/dpr_auditai (Settings)"
Cohesion: 0.11
Nodes (17): get_me(), login(), refresh_token(), get_settings(), Settings, TokenResponse, User, narrate_finding_local() (+9 more)

### Community 3 - "backend/tests (uuid)"
Cohesion: 0.12
Nodes (15): lifespan(), _ensure_default_users(), AuditLog, create_engine_and_sessionmaker(), get_scoped_db(), init_schema(), hash_password(), test_project_delete_preserves_audit_tombstone() (+7 more)

### Community 4 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.11
Nodes (27): _bridge_kind(), build_facts(), check_appendix_a4(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec() (+19 more)

### Community 5 - "backend/dpr_auditai (io)"
Cohesion: 0.09
Nodes (17): extract_alignment_curves(), _clean_dxf_text(), _detect_dxf_structure_hint(), _downsample_xy(), extract_dxf_conditional(), extract_pdf_document(), IntelRouter, _paddle_ocr_fallback() (+9 more)

### Community 6 - "frontend/src (AppShell.tsx)"
Cohesion: 0.14
Nodes (30): nextConfig, ProjectDashboardPage(), AppNav(), AppNavProps, AppShell(), AppShellProps, NewDprWizardProps, BaseIcon() (+22 more)

### Community 7 - "nirikshak/nirikshak (engine.py)"
Cohesion: 0.17
Nodes (26): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), _criterion(), fmt(), CheckResult, SourceRef, _obs(), r001_appendix_a4(), r002_required_docs() (+18 more)

### Community 8 - "frontend/src (NewDprWizard.tsx)"
Cohesion: 0.16
Nodes (28): CorridorPage(), ProjectsPage(), handleRefreshSample(), ACCEPTED_EXTS, categorizeFileName(), DocCategory, fmtBytes(), NewDprWizard() (+20 more)

### Community 9 - "nirikshak/nirikshak (tables.py)"
Cohesion: 0.08
Nodes (18): _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text(), is_int(), numeric() (+10 more)

### Community 10 - "frontend/src (api-client.ts)"
Cohesion: 0.14
Nodes (28): CompletenessPage(), handleOverride(), DisambiguationPage(), handleResolve(), CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, sampleChecks (+20 more)

### Community 11 - "frontend/src (types.ts)"
Cohesion: 0.10
Nodes (24): DisambiguationQueue(), DisambiguationQueueProps, RevisionsDiffPanelProps, sampleMatches, canResolveDisambiguation(), AuditDiffDocumentChange, AuditDiffFinding, AuditDiffResponse (+16 more)

### Community 12 - "backend/dpr_auditai (typing)"
Cohesion: 0.13
Nodes (6): get_current_user(), get_evaluation_metrics(), patch_finding_status(), transition_finding(), require_role(), resolve_project_role()

### Community 13 - "backend/dpr_auditai (documents.py)"
Cohesion: 0.12
Nodes (14): get_vault(), list_documents(), patch_document_authority(), upload_documents(), AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest (+6 more)

### Community 14 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.15
Nodes (5): stream_document_file(), list_findings(), render_evidence(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred()

### Community 15 - "frontend/src (react)"
Cohesion: 0.14
Nodes (20): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), ReviewPage(), handleTransition(), EvidenceInspectorPdfJs(), renderWithPdfJs(), EvidenceInspectorPdfJsProps, BOQ_BADGE, FindingStatusPanel() (+12 more)

### Community 16 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.14
Nodes (14): BundleFacts, Structure, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts(), _duplicate(), _first_curve() (+6 more)

### Community 17 - "ground_truth/runner.py (runner.py)"
Cohesion: 0.16
Nodes (9): test_ground_truth_isolated_from_harness_and_passes(), Isolated Ground Truth Evaluation Docs (ground_truth/README.md), main(), _make_pdf(), _matches_pred(), MatchStats, run_all(), _score_predictions() (+1 more)

### Community 18 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.16
Nodes (7): downgrade(), upgrade(), Base, FindingTransition, RuleDefinition, seed_rule_definitions(), test_finding_transitions_rationale_rbac_and_reaudit()

### Community 19 - "backend/dpr_auditai (Project)"
Cohesion: 0.22
Nodes (13): create_project(), delete_project(), get_completeness(), get_project_audit_logs(), get_project_corridor(), get_project_dashboard(), get_project_summary(), list_projects() (+5 more)

### Community 20 - "backend/dpr_auditai (main.py)"
Cohesion: 0.10
Nodes (5): create_app(), test_api_end_to_end_workflow(), PostgreSQL 16 SET LOCAL RLS & AES-256-GCM Vault, FastAPI Backend & PostgreSQL 16 RLS Architecture (backend/README.md), DPR-AuditAI Monorepo Documentation (README.md)

### Community 21 - "frontend/src (UnifiedAuditConsole.tsx)"
Cohesion: 0.22
Nodes (19): ExportsPage(), handleDownload(), AuditTrailTable(), IconClock(), ConsoleTab, fmtInr(), fmtKm(), SEV_ORDER (+11 more)

### Community 22 - "backend/dpr_auditai (test_corridor_and_export_seal.py)"
Cohesion: 0.17
Nodes (9): _downsample_points(), extract_kmz_coordinates(), extract_pptx_text(), _haversine_km(), _parse_coord_tokens(), _build_test_kmz(), _make_sample_pdf_bytes(), test_corridor_endpoint_and_export_seal_api() (+1 more)

### Community 23 - "backend/dpr_auditai (audits.py)"
Cohesion: 0.22
Nodes (8): diff_audit_runs(), get_audit_status(), list_audit_runs(), _load_run_snapshot(), _summarize_run(), trigger_audit(), AuditRun, Finding

### Community 24 - "backend/dpr_auditai (engine_a.py)"
Cohesion: 0.17
Nodes (7): CandidateFinding, _convert_nirikshak_evidence(), _extract_observation_span_meta(), _extract_r018_ranges(), _resolve_observation_chainage(), run_engine_a(), reconcile_reaudit_findings()

### Community 25 - "nirikshak/samples (generate_sample_bundle.py)"
Cohesion: 0.16
Nodes (11): _minimal_xlsx_bytes(), Table, _build_cost_and_tcs_xlsx(), _build_curves_xlsx(), _build_pdf(), main(), _schedule_a(), _schedule_b() (+3 more)

### Community 26 - "backend/dpr_auditai (spatial.py)"
Cohesion: 0.18
Nodes (8): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_chainage_decimal_suffix_and_bounds(), test_side_direction_and_basis_isolated_key(), Canonical Project Model & Chainage Normalization

### Community 27 - "backend/dpr_auditai (exporter.py)"
Cohesion: 0.22
Nodes (6): CompletenessCheck, compute_signoff_seal(), export_bundle(), _primary_evidence_caption(), test_cropped_png_and_seal_state_flip(), test_exporter_all_five_formats()

### Community 28 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 29 - "backend/dpr_auditai (nirikshak_bridge.py)"
Cohesion: 0.18
Nodes (4): ensure_nirikshak_on_path(), extract_report_cost_and_contamination(), test_engine_a_xdoc_cost_drift_and_contamination(), 7-Point Evidence Verifier

### Community 30 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 31 - "backend/dpr_auditai (engine_b.py)"
Cohesion: 0.23
Nodes (7): run_engine_b(), BoqAuditPayload, extract_boq_payload(), _select_recap_sheet(), _to_float(), test_engine_b_ham_epc_utility_gst_and_three_way_classification(), test_boq_recap_wide_columns_and_duplicate_sheets()

### Community 32 - "frontend/src (evaluation/page.tsx)"
Cohesion: 0.19
Nodes (13): EvaluationPage(), LoginPage(), handleSubmit(), IconAlertTriangle(), IconCheckCircle(), AnimatedNumber(), SEV_CONFIG, STATUS_STYLE (+5 more)

### Community 33 - "backend/tests (run_engine_c())"
Cohesion: 0.21
Nodes (7): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases(), Curve, overlap()

### Community 34 - "frontend/package.json (devDependencies)"
Cohesion: 0.15
Nodes (13): devDependencies, jsdom@^26.0.0, tailwindcss@^4.0.0, @tailwindcss/postcss@^4.0.0, @testing-library/react@^16.3.0, @types/react-dom@^19.1.0, typescript@^5.7.2, vitest@^3.0.5 (+5 more)

### Community 35 - "backend/dpr_auditai (record_audit_event())"
Cohesion: 0.21
Nodes (3): list_disambiguation(), resolve_disambiguation(), record_audit_event()

### Community 36 - "backend/dpr_auditai (Document)"
Cohesion: 0.27
Nodes (4): download_export(), get_export_seal(), _load_export_context(), Document

### Community 37 - "backend/dpr_auditai (SevenPointEvidence)"
Cohesion: 0.26
Nodes (4): SevenPointEvidence, EvidenceVerifier, _make_verifier(), test_verifier_four_modes()

### Community 38 - "backend/dpr_auditai (document_registry.py)"
Cohesion: 0.26
Nodes (5): _check_magic_and_pages(), classify_doc_type(), _expand_uploads(), parse_revision_and_date(), stage_and_register_upload()

### Community 39 - "backend/dpr_auditai (deps.py)"
Cohesion: 0.29
Nodes (4): get_app_settings(), get_db(), get_project_scope(), get_session_maker()

### Community 40 - "backend/dpr_auditai (worker.py)"
Cohesion: 0.25
Nodes (4): _build_corridor_telemetry(), execute_audit_pipeline(), _set_stage(), _parse_optional_float()

### Community 41 - "backend/dpr_auditai (precedence.py)"
Cohesion: 0.29
Nodes (5): DocumentRevision, _utcnow(), _authority_sort_key(), override_document_authority(), resolve_authority_precedence()

### Community 42 - "backend/dpr_auditai (structure_linker.py)"
Cohesion: 0.31
Nodes (5): Structure, UncertainMatch, link_structures(), LinkResult, run_prelink_r008()

### Community 44 - "frontend/package.json (package.json)"
Cohesion: 0.20
Nodes (9): eslint@^9.18.0, eslint-config-next@15.5.0, @types/node@^22.10.0, name, private, version, eslint, eslint-config-next (+1 more)

### Community 45 - "backend/alembic (env.py)"
Cohesion: 0.28
Nodes (4): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online()

### Community 46 - "backend/dpr_auditai (completeness.py)"
Cohesion: 0.31
Nodes (3): CompletenessTemplateItem, evaluate_completeness(), template_for_project()

### Community 47 - "nirikshak/nirikshak (extract_curves())"
Cohesion: 0.25
Nodes (5): _cell(), extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 49 - "frontend/eslint.config.mjs (eslint.config.mjs)"
Cohesion: 0.25
Nodes (6): compat, __dirname, eslintConfig, __filename, @eslint/eslintrc@^3.2.0, @eslint/eslintrc

### Community 51 - "frontend/package.json (dependencies)"
Cohesion: 0.29
Nodes (7): dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0, react-dom@19.1.0, pdfjs-dist, react-dom

### Community 53 - "frontend/package.json (scripts)"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, start, test

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 391 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (record_audit_event())`, `backend/dpr_auditai (Document)`, `backend/tests (uuid)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (deps.py)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (structure_linker.py)`, `backend/dpr_auditai (typing)`, `backend/dpr_auditai (documents.py)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (completeness.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (test_corridor_and_export_seal.py)`, `backend/dpr_auditai (audits.py)`, `backend/dpr_auditai (exporter.py)`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Are the 46 inferred relationships involving `BundleFacts` (e.g. with `_extract_observation_span_meta()` and `_resolve_observation_chainage()`) actually correct?**
  _`BundleFacts` has 46 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `nirikshak/nirikshak (app.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.05040611562350693 - nodes in this community are weakly interconnected._
- **Why does `execute_audit_pipeline()` connect `backend/dpr_auditai (worker.py)` to `nirikshak/nirikshak (app.py)`, `backend/dpr_auditai (Settings)`, `backend/tests (uuid)`, `backend/dpr_auditai (io)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (Project)`, `backend/dpr_auditai (test_corridor_and_export_seal.py)`, `backend/dpr_auditai (audits.py)`, `backend/dpr_auditai (engine_a.py)`, `backend/dpr_auditai (spatial.py)`, `backend/dpr_auditai (nirikshak_bridge.py)`, `backend/dpr_auditai (engine_b.py)`, `backend/tests (run_engine_c())`, `backend/dpr_auditai (record_audit_event())`, `backend/dpr_auditai (Document)`, `backend/dpr_auditai (SevenPointEvidence)`, `backend/dpr_auditai (precedence.py)`, `backend/dpr_auditai (structure_linker.py)`, `backend/dpr_auditai (completeness.py)`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **Are the 39 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `diff_audit_runs()`) actually correct?**
  _`Project` has 39 INFERRED edges - model-reasoned connections that need verification._
- **Should `frontend/src (CorridorStripViewer.tsx)` be split into smaller, more focused modules?**
  _Cohesion score 0.10821256038647344 - nodes in this community are weakly interconnected._