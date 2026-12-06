# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 159 files · ~56,683 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1065 nodes · 3200 edges · 71 communities (46 shown, 25 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 312 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- backend/dpr_auditai (db/models.py)
- backend/dpr_auditai (Settings)
- backend/dpr_auditai (config.py)
- nirikshak/nirikshak (engine.py)
- nirikshak/nirikshak (DocumentSet)
- nirikshak/app.py (app.py)
- backend/dpr_auditai (router.py)
- backend/dpr_auditai (worker.py)
- backend/dpr_auditai (schemas.py)
- frontend/src (FindingStatusPanel.tsx)
- nirikshak/nirikshak (bundle.py)
- ground_truth/runner.py (runner.py)
- backend/dpr_auditai (deps.py)
- backend/dpr_auditai (typing)
- nirikshak/nirikshak (re)
- backend/dpr_auditai (Project)
- backend/dpr_auditai (main.py)
- backend/dpr_auditai (VaultService)
- backend/dpr_auditai (nirikshak_bridge.py)
- nirikshak/nirikshak (BundleFacts)
- frontend/src (api-client.ts)
- frontend/tsconfig.json (compilerOptions)
- nirikshak/nirikshak (nirikshak/render.py)
- backend/docker-compose.yml (postgres)
- frontend/src (types.ts)
- nirikshak/nirikshak (Document)
- backend/dpr_auditai (security/__init__.py)
- backend/dpr_auditai (seven_point.py)
- nirikshak/samples (generate_sample_bundle.py)
- frontend/src (react)
- frontend/src (CorridorStripViewer.tsx)
- frontend/src (AppNav())
- backend/tests (run_engine_c())
- nirikshak/nirikshak (chainage.py)
- frontend/src (review/page.tsx)
- frontend/package.json (devDependencies)
- frontend/src (disambiguation/page.tsx)
- backend/dpr_auditai (exports.py)
- backend/dpr_auditai (documents.py)
- backend/dpr_auditai (findings.py)
- nirikshak/nirikshak (extract_alignment_curves())
- frontend/package.json (package.json)
- nirikshak/nirikshak (nirikshak/models.py)
- backend/dpr_auditai (reports.py)
- nirikshak/nirikshak (Structure)
- frontend/eslint.config.mjs (eslint.config.mjs)
- nirikshak/nirikshak (Table)
- nirikshak/nirikshak (HarnessReport)
- frontend/package.json (dependencies)
- backend/dpr_auditai (GUID)
- frontend/package.json (scripts)
- nirikshak/nirikshak (AuditResult)
- frontend/package.json (vitest.config.ts)
- frontend/package.json (@testing-library/jest-dom)
- frontend/package.json (@types/react@^19.1.0)
- frontend/postcss.config.mjs (postcss.config.mjs)
- backend/pyproject.toml (dpr-auditai-backend)

## God Nodes (most connected - your core abstractions)
1. `BundleFacts` - 65 edges
2. `Project` - 60 edges
3. `Settings` - 42 edges
4. `UserContext` - 38 edges
5. `execute_audit_pipeline()` - 35 edges
6. `VaultService` - 33 edges
7. `DocumentSet` - 33 edges
8. `_eval_case()` - 31 edges
9. `SourceRef` - 27 edges
10. `Finding` - 26 edges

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

## Communities (71 total, 25 thin omitted)

### Community 0 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.06
Nodes (36): downgrade(), upgrade(), lifespan(), _ensure_default_users(), AuditLog, Base, Document, DocumentRevision (+28 more)

### Community 1 - "backend/dpr_auditai (Settings)"
Cohesion: 0.07
Nodes (28): create_app(), _load_export_context(), Settings, CompletenessCheck, Finding, compute_signoff_seal(), export_bundle(), _primary_evidence_caption() (+20 more)

### Community 2 - "backend/dpr_auditai (config.py)"
Cohesion: 0.07
Nodes (20): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), login(), refresh_token(), get_settings(), narrate_finding_local() (+12 more)

### Community 3 - "nirikshak/nirikshak (engine.py)"
Cohesion: 0.16
Nodes (27): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), _criterion(), fmt(), fmt_km(), CheckResult, SourceRef, _obs(), r001_appendix_a4() (+19 more)

### Community 4 - "nirikshak/nirikshak (DocumentSet)"
Cohesion: 0.11
Nodes (10): attach_spreadsheets(), _cache_path(), _doc_id(), DocumentSet, _kind_for(), load_bundle(), Page, _safe_join() (+2 more)

### Community 5 - "nirikshak/app.py (app.py)"
Cohesion: 0.16
Nodes (19): evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main(), page_accuracy(), page_coverage() (+11 more)

### Community 6 - "backend/dpr_auditai (router.py)"
Cohesion: 0.12
Nodes (14): extract_dxf_conditional(), extract_pdf_document(), IntelRouter, _paddle_ocr_fallback(), _page_raster_stats(), PdfExtractionMeta, _pdfplumber_tables(), read_xlsx_bounded() (+6 more)

### Community 7 - "backend/dpr_auditai (worker.py)"
Cohesion: 0.12
Nodes (8): _build_corridor_telemetry(), execute_audit_pipeline(), _set_stage(), SevenPointEvidence, CandidateFinding, _convert_nirikshak_evidence(), run_engine_a(), reconcile_reaudit_findings()

### Community 8 - "backend/dpr_auditai (schemas.py)"
Cohesion: 0.13
Nodes (15): list_disambiguation(), resolve_disambiguation(), AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest, DocumentRead, FindingRead (+7 more)

### Community 9 - "frontend/src (FindingStatusPanel.tsx)"
Cohesion: 0.15
Nodes (18): CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, EvidenceInspectorPdfJsProps, BOQ_BADGE, FindingStatusPanel(), FindingStatusPanelProps, sampleChecks (+10 more)

### Community 10 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.18
Nodes (20): _bridge_kind(), build_facts(), check_appendix_a4(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec() (+12 more)

### Community 11 - "ground_truth/runner.py (runner.py)"
Cohesion: 0.18
Nodes (9): test_ground_truth_isolated_from_harness_and_passes(), Isolated Ground Truth Evaluation Docs (ground_truth/README.md), main(), _make_pdf(), _matches_pred(), MatchStats, run_all(), _score_predictions() (+1 more)

### Community 12 - "backend/dpr_auditai (deps.py)"
Cohesion: 0.15
Nodes (6): get_app_settings(), get_db(), get_project_scope(), get_session_maker(), get_audit_status(), trigger_audit()

### Community 13 - "backend/dpr_auditai (typing)"
Cohesion: 0.16
Nodes (7): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_side_direction_and_basis_isolated_key(), Canonical Project Model & Chainage Normalization

### Community 14 - "nirikshak/nirikshak (re)"
Cohesion: 0.14
Nodes (12): _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text(), is_int(), numeric() (+4 more)

### Community 15 - "backend/dpr_auditai (Project)"
Cohesion: 0.26
Nodes (12): get_current_user(), create_project(), delete_project(), get_completeness(), get_project_audit_logs(), get_project_corridor(), get_project_summary(), list_projects() (+4 more)

### Community 16 - "backend/dpr_auditai (main.py)"
Cohesion: 0.14
Nodes (3): get_me(), resolve_project_role(), DPR-AuditAI Monorepo Documentation (README.md)

### Community 17 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.22
Nodes (3): stream_document_file(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred()

### Community 18 - "backend/dpr_auditai (nirikshak_bridge.py)"
Cohesion: 0.19
Nodes (7): ensure_nirikshak_on_path(), run_engine_b(), BoqAuditPayload, extract_boq_payload(), _select_recap_sheet(), _to_float(), test_engine_b_ham_epc_utility_gst_and_three_way_classification()

### Community 19 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.18
Nodes (14): BundleFacts, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts(), _duplicate(), _first_curve(), Injection (+6 more)

### Community 20 - "frontend/src (api-client.ts)"
Cohesion: 0.27
Nodes (18): ExportsPage(), handleDownload(), ProjectsPage(), handleCreate(), handleUploadAndAudit(), API_BASE, apiFetch(), createProject() (+10 more)

### Community 21 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 22 - "nirikshak/nirikshak (nirikshak/render.py)"
Cohesion: 0.17
Nodes (8): _bbox_for(), crop_with_context(), _page_image(), page_with_highlight(), png_bytes(), _quote_bbox(), resolve_doc(), SampleBundleIntegrationTests

### Community 23 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 24 - "frontend/src (types.ts)"
Cohesion: 0.16
Nodes (14): AuditTrailTable(), AuditLogItem, AuditRunItem, AuthUser, BoqClassification, CompletenessState, DisambiguationCandidate, FindingStatus (+6 more)

### Community 25 - "nirikshak/nirikshak (Document)"
Cohesion: 0.14
Nodes (7): extract_road_tables(), RangeRow, _road_kind(), RoadTable, _section_above(), _text_above(), Document

### Community 26 - "backend/dpr_auditai (security/__init__.py)"
Cohesion: 0.19
Nodes (4): get_evaluation_metrics(), transition_finding(), record_audit_event(), require_role()

### Community 27 - "backend/dpr_auditai (seven_point.py)"
Cohesion: 0.18
Nodes (4): EvidenceVerifier, _make_verifier(), test_verifier_four_modes(), 7-Point Evidence Verifier

### Community 28 - "nirikshak/samples (generate_sample_bundle.py)"
Cohesion: 0.20
Nodes (9): _build_cost_and_tcs_xlsx(), _build_curves_xlsx(), _build_pdf(), main(), _schedule_a(), _schedule_b(), _schedule_c(), _schedule_d() (+1 more)

### Community 29 - "frontend/src (react)"
Cohesion: 0.15
Nodes (8): nextConfig, metadata, LoginPage(), handleSubmit(), login(), setAuthSession(), next, react

### Community 30 - "frontend/src (CorridorStripViewer.tsx)"
Cohesion: 0.21
Nodes (12): CorridorPage(), CorridorStripViewer(), CorridorStripViewerProps, formatChainage(), SelectedItem, SEV_COLOR, sampleCorridor, getCorridor() (+4 more)

### Community 31 - "frontend/src (AppNav())"
Cohesion: 0.25
Nodes (11): EvaluationPage(), CompletenessPage(), handleOverride(), AppNav(), AppNavProps, clearAuthSession(), getCompleteness(), getEvaluation() (+3 more)

### Community 32 - "backend/tests (run_engine_c())"
Cohesion: 0.24
Nodes (7): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases(), Curve, overlap()

### Community 33 - "nirikshak/nirikshak (chainage.py)"
Cohesion: 0.19
Nodes (6): test_chainage_decimal_suffix_and_bounds(), _decimal_km_to_m(), nearest(), parse_all(), parse_chainage(), parse_range()

### Community 34 - "frontend/src (review/page.tsx)"
Cohesion: 0.26
Nodes (10): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), ReviewPage(), handleTransition(), EvidenceInspectorPdfJs(), renderWithPdfJs(), documentFileUrl(), evidenceRenderUrl(), listFindings() (+2 more)

### Community 35 - "frontend/package.json (devDependencies)"
Cohesion: 0.15
Nodes (13): devDependencies, jsdom@^26.0.0, tailwindcss@^4.0.0, @tailwindcss/postcss@^4.0.0, @testing-library/react@^16.3.0, @types/react-dom@^19.1.0, typescript@^5.7.2, vitest@^3.0.5 (+5 more)

### Community 36 - "frontend/src (disambiguation/page.tsx)"
Cohesion: 0.29
Nodes (10): DisambiguationPage(), handleResolve(), DisambiguationQueue(), DisambiguationQueueProps, sampleMatches, getProjectSummary(), listDisambiguation(), resolveDisambiguation() (+2 more)

### Community 37 - "backend/dpr_auditai (exports.py)"
Cohesion: 0.22
Nodes (3): get_vault(), download_export(), get_export_seal()

### Community 38 - "backend/dpr_auditai (documents.py)"
Cohesion: 0.24
Nodes (3): list_documents(), patch_document_authority(), upload_documents()

### Community 39 - "backend/dpr_auditai (findings.py)"
Cohesion: 0.25
Nodes (3): list_findings(), patch_finding_status(), render_evidence()

### Community 40 - "nirikshak/nirikshak (extract_alignment_curves())"
Cohesion: 0.24
Nodes (6): extract_alignment_curves(), _cell(), extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 41 - "frontend/package.json (package.json)"
Cohesion: 0.20
Nodes (9): eslint@^9.18.0, eslint-config-next@15.5.0, @types/node@^22.10.0, name, private, version, eslint, eslint-config-next (+1 more)

### Community 44 - "nirikshak/nirikshak (Structure)"
Cohesion: 0.22
Nodes (3): Structure, default_bundle_dir(), RuleNullSafetyTests

### Community 45 - "frontend/eslint.config.mjs (eslint.config.mjs)"
Cohesion: 0.25
Nodes (6): compat, __dirname, eslintConfig, __filename, @eslint/eslintrc@^3.2.0, @eslint/eslintrc

### Community 48 - "frontend/package.json (dependencies)"
Cohesion: 0.29
Nodes (7): dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0, react-dom@19.1.0, pdfjs-dist, react-dom

### Community 50 - "frontend/package.json (scripts)"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, start, test

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 364 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (Settings)`, `backend/dpr_auditai (exports.py)`, `backend/dpr_auditai (documents.py)`, `backend/dpr_auditai (findings.py)`, `backend/dpr_auditai (schemas.py)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (deps.py)`, `backend/dpr_auditai (main.py)`, `backend/dpr_auditai (VaultService)`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `BundleFacts` (e.g. with `run_engine_a()` and `run_engine_b()`) actually correct?**
  _`BundleFacts` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `backend/dpr_auditai (db/models.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.06077606358111267 - nodes in this community are weakly interconnected._
- **Why does `execute_audit_pipeline()` connect `backend/dpr_auditai (worker.py)` to `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (Settings)`, `backend/tests (run_engine_c())`, `backend/dpr_auditai (router.py)`, `nirikshak/nirikshak (extract_alignment_curves())`, `backend/dpr_auditai (reports.py)`, `backend/dpr_auditai (deps.py)`, `backend/dpr_auditai (typing)`, `backend/dpr_auditai (Project)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (nirikshak_bridge.py)`, `backend/dpr_auditai (security/__init__.py)`, `backend/dpr_auditai (seven_point.py)`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Are the 35 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 35 INFERRED edges - model-reasoned connections that need verification._
- **Should `backend/dpr_auditai (Settings)` be split into smaller, more focused modules?**
  _Cohesion score 0.06572769953051644 - nodes in this community are weakly interconnected._