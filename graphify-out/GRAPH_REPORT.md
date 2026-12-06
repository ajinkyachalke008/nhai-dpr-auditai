# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 175 files · ~71,979 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1171 nodes · 3729 edges · 67 communities (46 shown, 21 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 341 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- nirikshak/nirikshak (bundle.py)
- backend/dpr_auditai (uuid)
- frontend/src (types.ts)
- backend/dpr_auditai (Settings)
- nirikshak/nirikshak (test_nirikshak.py)
- nirikshak/nirikshak (engine.py)
- frontend/src (api-client.ts)
- frontend/src (AppShell.tsx)
- backend/dpr_auditai (db/models.py)
- backend/dpr_auditai (security/__init__.py)
- backend/dpr_auditai (Project)
- backend/dpr_auditai (document_registry.py)
- nirikshak/nirikshak (DocumentSet)
- frontend/src (NewDprWizard.tsx)
- backend/dpr_auditai (VaultService)
- frontend/src (CorridorStripViewer.tsx)
- backend/dpr_auditai (test_corridor_and_export_seal.py)
- frontend/package.json (package.json)
- frontend/src (UnifiedAuditConsole.tsx)
- backend/dpr_auditai (Finding)
- nirikshak/app.py (app.py)
- backend/dpr_auditai (typing)
- nirikshak/nirikshak (BundleFacts)
- backend/dpr_auditai (worker.py)
- ground_truth/runner.py (runner.py)
- nirikshak/nirikshak (tables.py)
- backend/dpr_auditai (spatial.py)
- frontend/tsconfig.json (compilerOptions)
- backend/dpr_auditai (exports.py)
- backend/dpr_auditai (engine_b.py)
- nirikshak/samples (generate_sample_bundle.py)
- backend/docker-compose.yml (postgres)
- backend/dpr_auditai (router.py)
- backend/dpr_auditai (test_intel_router_and_extractors.py)
- backend/dpr_auditai (schemas.py)
- backend/tests (run_engine_c())
- backend/dpr_auditai (SevenPointEvidence)
- backend/dpr_auditai (engine_a.py)
- frontend/package.json (vitest)
- nirikshak/nirikshak (chainage.py)
- nirikshak/nirikshak (nirikshak/models.py)
- backend/alembic (env.py)
- frontend/src (chainage.ts)
- backend/dpr_auditai (render_evidence())
- frontend/eslint.config.mjs (eslint.config.mjs)
- nirikshak/nirikshak (HarnessReport)
- backend/dpr_auditai (resolve_disambiguation())
- backend/dpr_auditai (GUID)
- frontend/package.json (scripts)
- nirikshak/nirikshak (Table)
- frontend/package.json (dependencies)
- frontend/src (layout.tsx)
- frontend/postcss.config.mjs (postcss.config.mjs)
- backend/pyproject.toml (dpr-auditai-backend)

## God Nodes (most connected - your core abstractions)
1. `BundleFacts` - 67 edges
2. `Project` - 62 edges
3. `UnifiedAuditConsole()` - 47 edges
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
- `_build_corridor_telemetry()` --calls--> `_criterion()`  [INFERRED]
  backend/dpr_auditai/api/worker.py → nirikshak/nirikshak/extract/bundle.py
- `_build_corridor_telemetry()` --calls--> `parse_chainage()`  [INFERRED]
  backend/dpr_auditai/api/worker.py → nirikshak/nirikshak/ingest/chainage.py
- `_eval_case()` --uses--> `Settings`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/config.py
- `_eval_case()` --uses--> `Project`  [INFERRED]
  ground_truth/runner.py → backend/dpr_auditai/db/models.py
- `_resolve_observation_chainage()` --uses--> `BundleFacts`  [INFERRED]
  backend/dpr_auditai/engines/engine_a.py → nirikshak/nirikshak/extract/bundle.py

## Import Cycles
- None detected.

## Communities (67 total, 21 thin omitted)

### Community 0 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.07
Nodes (36): extract_alignment_curves(), _bridge_kind(), build_facts(), _cell(), check_appendix_a4(), CostSummary, _count_key(), _culvert_kind() (+28 more)

### Community 1 - "backend/dpr_auditai (uuid)"
Cohesion: 0.11
Nodes (21): lifespan(), _ensure_default_users(), AuditLog, ProjectMembership, Structure, UncertainMatch, User, create_engine_and_sessionmaker() (+13 more)

### Community 2 - "frontend/src (types.ts)"
Cohesion: 0.07
Nodes (41): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), pdfjs-dist@4.10.38, CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, DisambiguationQueue(), DisambiguationQueueProps, EvidenceInspectorPdfJs() (+33 more)

### Community 3 - "backend/dpr_auditai (Settings)"
Cohesion: 0.08
Nodes (18): get_vault(), create_app(), login(), refresh_token(), get_settings(), Settings, narrate_finding_local(), validate_narration_numbers() (+10 more)

### Community 4 - "nirikshak/nirikshak (test_nirikshak.py)"
Cohesion: 0.10
Nodes (15): run_harness(), attach_spreadsheets(), _cache_path(), default_bundle_dir(), _doc_id(), _kind_for(), load_bundle(), _safe_join() (+7 more)

### Community 5 - "nirikshak/nirikshak (engine.py)"
Cohesion: 0.15
Nodes (27): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), _criterion(), Structure, fmt(), CheckResult, SourceRef, _obs(), r001_appendix_a4() (+19 more)

### Community 6 - "frontend/src (api-client.ts)"
Cohesion: 0.15
Nodes (34): CompletenessPage(), handleOverride(), DisambiguationPage(), handleResolve(), ExportsPage(), handleDownload(), ReviewPage(), handleTransition() (+26 more)

### Community 7 - "frontend/src (AppShell.tsx)"
Cohesion: 0.15
Nodes (30): nextConfig, LoginPage(), handleSubmit(), AppNav(), AppNavProps, AppShell(), BrandMark(), BrandMarkProps (+22 more)

### Community 8 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.10
Nodes (9): downgrade(), upgrade(), Base, FindingTransition, RuleDefinition, _utcnow(), seed_rule_definitions(), transition_finding() (+1 more)

### Community 9 - "backend/dpr_auditai (security/__init__.py)"
Cohesion: 0.13
Nodes (7): get_app_settings(), get_current_user(), get_db(), get_project_scope(), get_session_maker(), require_role(), resolve_project_role()

### Community 10 - "backend/dpr_auditai (Project)"
Cohesion: 0.14
Nodes (16): get_audit_status(), trigger_audit(), get_me(), create_project(), delete_project(), get_completeness(), get_project_audit_logs(), get_project_corridor() (+8 more)

### Community 11 - "backend/dpr_auditai (document_registry.py)"
Cohesion: 0.11
Nodes (14): list_documents(), patch_document_authority(), upload_documents(), Document, DocumentRevision, _check_magic_and_pages(), classify_doc_type(), _expand_uploads() (+6 more)

### Community 12 - "nirikshak/nirikshak (DocumentSet)"
Cohesion: 0.13
Nodes (10): _make_verifier(), Document, DocumentSet, _bbox_for(), crop_with_context(), _page_image(), page_with_highlight(), png_bytes() (+2 more)

### Community 13 - "frontend/src (NewDprWizard.tsx)"
Cohesion: 0.15
Nodes (24): ProjectDashboardPage(), ProjectsPage(), handleRefreshSample(), AppShellProps, ACCEPTED_EXTS, categorizeFileName(), DocCategory, fmtBytes() (+16 more)

### Community 14 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.14
Nodes (5): stream_document_file(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred(), PostgreSQL 16 SET LOCAL RLS & AES-256-GCM Vault, FastAPI Backend & PostgreSQL 16 RLS Architecture (backend/README.md)

### Community 15 - "frontend/src (CorridorStripViewer.tsx)"
Cohesion: 0.17
Nodes (20): AlignmentProfileChart(), AlignmentProfileChartProps, OverviewCorridorRibbon(), OverviewCorridorRibbonProps, StructureClearanceDiagram(), StructureClearanceDiagramProps, TcsCrossSectionBlueprint(), TcsCrossSectionBlueprintProps (+12 more)

### Community 16 - "backend/dpr_auditai (test_corridor_and_export_seal.py)"
Cohesion: 0.15
Nodes (10): _downsample_points(), extract_kmz_coordinates(), extract_pptx_text(), _haversine_km(), _parse_coord_tokens(), render_pdf_evidence_png(), _build_test_kmz(), _make_sample_pdf_bytes() (+2 more)

### Community 17 - "frontend/package.json (package.json)"
Cohesion: 0.11
Nodes (24): devDependencies, eslint@^9.18.0, eslint-config-next@15.5.0, jsdom@^26.0.0, tailwindcss@^4.0.0, @tailwindcss/postcss@^4.0.0, @testing-library/jest-dom@^6.6.3, @types/node@^22.10.0 (+16 more)

### Community 18 - "frontend/src (UnifiedAuditConsole.tsx)"
Cohesion: 0.18
Nodes (20): EvaluationPage(), CorridorPage(), IconAlertTriangle(), IconCheckCircle(), AnimatedNumber(), SEV_CONFIG, SeverityBadge(), STATUS_STYLE (+12 more)

### Community 19 - "backend/dpr_auditai (Finding)"
Cohesion: 0.17
Nodes (9): get_evaluation_metrics(), CompletenessCheck, Finding, compute_signoff_seal(), export_bundle(), _primary_evidence_caption(), test_cropped_png_and_seal_state_flip(), test_exporter_all_five_formats() (+1 more)

### Community 20 - "nirikshak/app.py (app.py)"
Cohesion: 0.19
Nodes (16): evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main(), page_accuracy(), page_coverage() (+8 more)

### Community 21 - "backend/dpr_auditai (typing)"
Cohesion: 0.14
Nodes (4): ensure_nirikshak_on_path(), extract_report_cost_and_contamination(), test_engine_a_xdoc_cost_drift_and_contamination(), 7-Point Evidence Verifier

### Community 22 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.15
Nodes (14): BundleFacts, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts(), _duplicate(), _first_curve(), Injection (+6 more)

### Community 23 - "backend/dpr_auditai (worker.py)"
Cohesion: 0.13
Nodes (7): _build_corridor_telemetry(), execute_audit_pipeline(), _set_stage(), _parse_optional_float(), CompletenessTemplateItem, evaluate_completeness(), template_for_project()

### Community 24 - "ground_truth/runner.py (runner.py)"
Cohesion: 0.19
Nodes (9): test_ground_truth_isolated_from_harness_and_passes(), Isolated Ground Truth Evaluation Docs (ground_truth/README.md), main(), _make_pdf(), _matches_pred(), MatchStats, run_all(), _score_predictions() (+1 more)

### Community 25 - "nirikshak/nirikshak (tables.py)"
Cohesion: 0.13
Nodes (12): _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text(), is_int(), numeric() (+4 more)

### Community 26 - "backend/dpr_auditai (spatial.py)"
Cohesion: 0.18
Nodes (8): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_chainage_decimal_suffix_and_bounds(), test_side_direction_and_basis_isolated_key(), Canonical Project Model & Chainage Normalization

### Community 27 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 28 - "backend/dpr_auditai (exports.py)"
Cohesion: 0.16
Nodes (5): download_export(), get_export_seal(), _load_export_context(), record_audit_event(), render_evidence_crop_for_finding()

### Community 29 - "backend/dpr_auditai (engine_b.py)"
Cohesion: 0.16
Nodes (5): CandidateFinding, run_engine_b(), BoqAuditPayload, reconcile_reaudit_findings(), test_engine_b_ham_epc_utility_gst_and_three_way_classification()

### Community 30 - "nirikshak/samples (generate_sample_bundle.py)"
Cohesion: 0.19
Nodes (12): read_xlsx_bounded(), test_excel_trailing_space_blank_cutoff_and_formula_errors(), _minimal_xlsx_bytes(), _build_cost_and_tcs_xlsx(), _build_curves_xlsx(), _build_pdf(), main(), _schedule_a() (+4 more)

### Community 31 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 32 - "backend/dpr_auditai (router.py)"
Cohesion: 0.21
Nodes (9): extract_dxf_conditional(), extract_pdf_document(), IntelRouter, _paddle_ocr_fallback(), _page_raster_stats(), PdfExtractionMeta, _pdfplumber_tables(), SheetScanResult (+1 more)

### Community 33 - "backend/dpr_auditai (test_intel_router_and_extractors.py)"
Cohesion: 0.20
Nodes (7): extract_boq_payload(), _select_recap_sheet(), _to_float(), should_trigger_ocr(), test_boq_recap_wide_columns_and_duplicate_sheets(), test_conditional_ezdxf_skipped_when_absent_and_parses_when_present(), test_ocr_trigger_raster_area_and_density()

### Community 34 - "backend/dpr_auditai (schemas.py)"
Cohesion: 0.25
Nodes (11): AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest, DocumentRead, FindingRead, FindingTransitionRequest, LoginRequest (+3 more)

### Community 35 - "backend/tests (run_engine_c())"
Cohesion: 0.24
Nodes (6): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases(), overlap()

### Community 36 - "backend/dpr_auditai (SevenPointEvidence)"
Cohesion: 0.27
Nodes (3): SevenPointEvidence, EvidenceVerifier, test_verifier_four_modes()

### Community 37 - "backend/dpr_auditai (engine_a.py)"
Cohesion: 0.35
Nodes (5): _convert_nirikshak_evidence(), _extract_observation_span_meta(), _extract_r018_ranges(), _resolve_observation_chainage(), run_engine_a()

### Community 38 - "frontend/package.json (vitest)"
Cohesion: 0.20
Nodes (7): @testing-library/react@^16.3.0, @vitejs/plugin-react@^4.3.4, vitest@^3.0.5, baseFinding, @testing-library/react, @vitejs/plugin-react, vitest

### Community 39 - "nirikshak/nirikshak (chainage.py)"
Cohesion: 0.22
Nodes (4): _decimal_km_to_m(), fmt_km(), nearest(), parse_all()

### Community 41 - "backend/alembic (env.py)"
Cohesion: 0.28
Nodes (4): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online()

### Community 42 - "frontend/src (chainage.ts)"
Cohesion: 0.42
Nodes (8): ChainageSnapshot, BypassInterval, CorridorFindingPin, CorridorStructurePoint, RoadTableSegment, TcsGap, TcsInterval, VerticalCurvePoint

### Community 43 - "backend/dpr_auditai (render_evidence())"
Cohesion: 0.29
Nodes (3): list_findings(), patch_finding_status(), render_evidence()

### Community 44 - "frontend/eslint.config.mjs (eslint.config.mjs)"
Cohesion: 0.25
Nodes (6): compat, __dirname, eslintConfig, __filename, @eslint/eslintrc@^3.2.0, @eslint/eslintrc

### Community 48 - "frontend/package.json (scripts)"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, start, test

### Community 50 - "frontend/package.json (dependencies)"
Cohesion: 0.40
Nodes (5): dependencies, next@15.5.0, react@19.1.0, react-dom@19.1.0, react-dom

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 380 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (uuid)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (security/__init__.py)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (render_evidence())`, `backend/dpr_auditai (resolve_disambiguation())`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (test_corridor_and_export_seal.py)`, `backend/dpr_auditai (Finding)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (exports.py)`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Are the 46 inferred relationships involving `BundleFacts` (e.g. with `_extract_observation_span_meta()` and `_resolve_observation_chainage()`) actually correct?**
  _`BundleFacts` has 46 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `nirikshak/nirikshak (bundle.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.07268170426065163 - nodes in this community are weakly interconnected._
- **Why does `BundleFacts` connect `nirikshak/nirikshak (BundleFacts)` to `nirikshak/nirikshak (bundle.py)`, `backend/tests (run_engine_c())`, `nirikshak/nirikshak (test_nirikshak.py)`, `backend/dpr_auditai (engine_a.py)`, `nirikshak/nirikshak (engine.py)`, `nirikshak/nirikshak (DocumentSet)`, `backend/dpr_auditai (Finding)`, `backend/dpr_auditai (typing)`, `backend/dpr_auditai (spatial.py)`, `backend/dpr_auditai (engine_b.py)`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._
- **Are the 37 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 37 INFERRED edges - model-reasoned connections that need verification._
- **Should `backend/dpr_auditai (uuid)` be split into smaller, more focused modules?**
  _Cohesion score 0.10633484162895927 - nodes in this community are weakly interconnected._