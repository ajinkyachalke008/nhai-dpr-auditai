# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 159 files · ~56,354 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1060 nodes · 3191 edges · 65 communities (44 shown, 21 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 312 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- nirikshak/nirikshak (BundleFacts)
- nirikshak/nirikshak (app.py)
- frontend/package.json (package.json)
- backend/dpr_auditai (Settings)
- backend/dpr_auditai (VaultService)
- backend/dpr_auditai (worker.py)
- backend/dpr_auditai (uuid)
- backend/dpr_auditai (router.py)
- backend/dpr_auditai (test_corridor_and_export_seal.py)
- nirikshak/nirikshak (bundle.py)
- frontend/src (types.ts)
- backend/dpr_auditai (typing)
- frontend/src (FindingStatusPanel.tsx)
- backend/dpr_auditai (engine_a.py)
- backend/dpr_auditai (routes/auth.py)
- backend/dpr_auditai (UserContext)
- nirikshak/nirikshak (re)
- backend/dpr_auditai (db/models.py)
- backend/dpr_auditai (Project)
- frontend/src (apiFetch())
- backend/dpr_auditai (spatial.py)
- frontend/tsconfig.json (compilerOptions)
- frontend/src (api-client.ts)
- backend/docker-compose.yml (postgres)
- nirikshak/nirikshak (extract_alignment_curves())
- ground_truth/runner.py (runner.py)
- frontend/src (completeness/page.tsx)
- backend/dpr_auditai (audits.py)
- backend/dpr_auditai (test_finding_lifecycle_and_reaudit.py)
- backend/dpr_auditai (engine_b.py)
- frontend/src (review/page.tsx)
- backend/dpr_auditai (schemas.py)
- backend/dpr_auditai (auxiliary.py)
- nirikshak/nirikshak (chainage.py)
- backend/tests (run_engine_c())
- backend/dpr_auditai (document_registry.py)
- nirikshak/samples (generate_sample_bundle.py)
- backend/dpr_auditai (documents.py)
- backend/dpr_auditai (ensure_nirikshak_on_path())
- backend/dpr_auditai (structure_linker.py)
- backend/alembic (env.py)
- frontend/src (next)
- nirikshak/nirikshak (DocumentSet)
- backend/tests (nirikshak_bridge.py)
- nirikshak/nirikshak (Table)
- nirikshak/nirikshak (Document)
- backend/dpr_auditai (GUID)
- frontend/src (disambiguation/page.tsx)
- nirikshak/nirikshak (_road_kind())
- nirikshak/nirikshak (RoadTable)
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

## Communities (65 total, 21 thin omitted)

### Community 0 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.06
Nodes (48): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), BundleFacts, _criterion(), Structure, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts() (+40 more)

### Community 1 - "nirikshak/nirikshak (app.py)"
Cohesion: 0.06
Nodes (36): _utcnow(), main(), evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main() (+28 more)

### Community 2 - "frontend/package.json (package.json)"
Cohesion: 0.05
Nodes (45): compat, __dirname, eslintConfig, __filename, dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0 (+37 more)

### Community 3 - "backend/dpr_auditai (Settings)"
Cohesion: 0.09
Nodes (14): get_app_settings(), get_current_user(), get_vault(), create_app(), get_settings(), Settings, narrate_finding_local(), validate_narration_numbers() (+6 more)

### Community 4 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.09
Nodes (10): stream_document_file(), download_export(), get_export_seal(), _load_export_context(), list_findings(), render_evidence(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred() (+2 more)

### Community 5 - "backend/dpr_auditai (worker.py)"
Cohesion: 0.11
Nodes (14): _build_corridor_telemetry(), execute_audit_pipeline(), _set_stage(), Document, DocumentRevision, CompletenessTemplateItem, evaluate_completeness(), template_for_project() (+6 more)

### Community 6 - "backend/dpr_auditai (uuid)"
Cohesion: 0.15
Nodes (14): lifespan(), _ensure_default_users(), AuditLog, User, create_engine_and_sessionmaker(), get_scoped_db(), init_schema(), hash_password() (+6 more)

### Community 7 - "backend/dpr_auditai (router.py)"
Cohesion: 0.12
Nodes (15): extract_dxf_conditional(), extract_pdf_document(), IntelRouter, _paddle_ocr_fallback(), _page_raster_stats(), PdfExtractionMeta, _pdfplumber_tables(), read_xlsx_bounded() (+7 more)

### Community 8 - "backend/dpr_auditai (test_corridor_and_export_seal.py)"
Cohesion: 0.14
Nodes (10): compute_signoff_seal(), export_bundle(), _primary_evidence_caption(), render_pdf_evidence_png(), _build_test_kmz(), _make_sample_pdf_bytes(), test_cropped_png_and_seal_state_flip(), test_kmz_haversine_tracks_and_markers() (+2 more)

### Community 9 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.17
Nodes (22): _bridge_kind(), build_facts(), check_appendix_a4(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec() (+14 more)

### Community 10 - "frontend/src (types.ts)"
Cohesion: 0.12
Nodes (22): CorridorPage(), CorridorStripViewer(), CorridorStripViewerProps, formatChainage(), SelectedItem, SEV_COLOR, sampleCorridor, getCorridor() (+14 more)

### Community 11 - "backend/dpr_auditai (typing)"
Cohesion: 0.15
Nodes (3): patch_finding_status(), record_audit_event(), DPR-AuditAI Monorepo Documentation (README.md)

### Community 12 - "frontend/src (FindingStatusPanel.tsx)"
Cohesion: 0.15
Nodes (17): @testing-library/react@^16.3.0, vitest@^3.0.5, DisambiguationQueue(), DisambiguationQueueProps, BOQ_BADGE, FindingStatusPanel(), FindingStatusPanelProps, sampleMatches (+9 more)

### Community 13 - "backend/dpr_auditai (engine_a.py)"
Cohesion: 0.15
Nodes (7): SevenPointEvidence, _convert_nirikshak_evidence(), run_engine_a(), EvidenceVerifier, _make_verifier(), test_verifier_four_modes(), 7-Point Evidence Verifier

### Community 14 - "backend/dpr_auditai (routes/auth.py)"
Cohesion: 0.19
Nodes (9): login(), refresh_token(), TokenResponse, create_access_token(), create_refresh_token(), verify_password(), require_role(), test_argon2id_and_jwt_roundtrip() (+1 more)

### Community 15 - "backend/dpr_auditai (UserContext)"
Cohesion: 0.13
Nodes (7): get_project_scope(), get_me(), list_disambiguation(), resolve_disambiguation(), get_evaluation_metrics(), UserContext, resolve_project_role()

### Community 16 - "nirikshak/nirikshak (re)"
Cohesion: 0.14
Nodes (12): _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text(), is_int(), numeric() (+4 more)

### Community 17 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.16
Nodes (5): downgrade(), upgrade(), Base, RuleDefinition, seed_rule_definitions()

### Community 18 - "backend/dpr_auditai (Project)"
Cohesion: 0.25
Nodes (12): create_project(), delete_project(), get_completeness(), get_project_audit_logs(), get_project_corridor(), get_project_summary(), list_projects(), AuditRun (+4 more)

### Community 19 - "frontend/src (apiFetch())"
Cohesion: 0.23
Nodes (17): EvaluationPage(), ProjectsPage(), handleCreate(), handleUploadAndAudit(), AppNav(), AppNavProps, apiFetch(), clearAuthSession() (+9 more)

### Community 20 - "backend/dpr_auditai (spatial.py)"
Cohesion: 0.18
Nodes (8): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_chainage_decimal_suffix_and_bounds(), test_side_direction_and_basis_isolated_key(), Canonical Project Model & Chainage Normalization

### Community 21 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 22 - "frontend/src (api-client.ts)"
Cohesion: 0.22
Nodes (14): LoginPage(), handleSubmit(), ExportsPage(), handleDownload(), AuditTrailTable(), API_BASE, exportUrl(), getExportSeal() (+6 more)

### Community 23 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 24 - "nirikshak/nirikshak (extract_alignment_curves())"
Cohesion: 0.15
Nodes (7): extract_alignment_curves(), _cell(), Curve, extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 25 - "ground_truth/runner.py (runner.py)"
Cohesion: 0.22
Nodes (7): Isolated Ground Truth Evaluation Docs (ground_truth/README.md), _make_pdf(), _matches_pred(), MatchStats, run_all(), _score_predictions(), _seed_ground_truth_cases()

### Community 26 - "frontend/src (completeness/page.tsx)"
Cohesion: 0.23
Nodes (13): CompletenessPage(), handleOverride(), CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, EvidenceInspectorPdfJsProps, sampleChecks, sampleDocs (+5 more)

### Community 27 - "backend/dpr_auditai (audits.py)"
Cohesion: 0.17
Nodes (4): get_db(), get_session_maker(), get_audit_status(), trigger_audit()

### Community 28 - "backend/dpr_auditai (test_finding_lifecycle_and_reaudit.py)"
Cohesion: 0.19
Nodes (4): FindingTransition, CandidateFinding, reconcile_reaudit_findings(), transition_finding()

### Community 29 - "backend/dpr_auditai (engine_b.py)"
Cohesion: 0.25
Nodes (6): run_engine_b(), BoqAuditPayload, extract_boq_payload(), _select_recap_sheet(), _to_float(), test_engine_b_ham_epc_utility_gst_and_three_way_classification()

### Community 30 - "frontend/src (review/page.tsx)"
Cohesion: 0.24
Nodes (12): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), ReviewPage(), handleTransition(), EvidenceInspectorPdfJs(), renderWithPdfJs(), documentFileUrl(), evidenceRenderUrl(), getStoredToken() (+4 more)

### Community 31 - "backend/dpr_auditai (schemas.py)"
Cohesion: 0.25
Nodes (11): AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest, DocumentRead, FindingRead, FindingTransitionRequest, LoginRequest (+3 more)

### Community 32 - "backend/dpr_auditai (auxiliary.py)"
Cohesion: 0.24
Nodes (5): _downsample_points(), extract_kmz_coordinates(), extract_pptx_text(), _haversine_km(), _parse_coord_tokens()

### Community 33 - "nirikshak/nirikshak (chainage.py)"
Cohesion: 0.18
Nodes (6): _decimal_km_to_m(), fmt_km(), nearest(), parse_all(), parse_chainage(), parse_range()

### Community 34 - "backend/tests (run_engine_c())"
Cohesion: 0.24
Nodes (6): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases(), overlap()

### Community 35 - "backend/dpr_auditai (document_registry.py)"
Cohesion: 0.26
Nodes (5): _check_magic_and_pages(), classify_doc_type(), _expand_uploads(), parse_revision_and_date(), stage_and_register_upload()

### Community 36 - "nirikshak/samples (generate_sample_bundle.py)"
Cohesion: 0.29
Nodes (9): _build_cost_and_tcs_xlsx(), _build_curves_xlsx(), _build_pdf(), main(), _schedule_a(), _schedule_b(), _schedule_c(), _schedule_d() (+1 more)

### Community 37 - "backend/dpr_auditai (documents.py)"
Cohesion: 0.24
Nodes (3): list_documents(), patch_document_authority(), upload_documents()

### Community 38 - "backend/dpr_auditai (ensure_nirikshak_on_path())"
Cohesion: 0.25
Nodes (3): ensure_nirikshak_on_path(), extract_report_cost_and_contamination(), test_engine_a_xdoc_cost_drift_and_contamination()

### Community 39 - "backend/dpr_auditai (structure_linker.py)"
Cohesion: 0.31
Nodes (5): Structure, UncertainMatch, link_structures(), LinkResult, run_prelink_r008()

### Community 40 - "backend/alembic (env.py)"
Cohesion: 0.27
Nodes (4): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online()

### Community 41 - "frontend/src (next)"
Cohesion: 0.22
Nodes (3): nextConfig, metadata, next

### Community 45 - "nirikshak/nirikshak (Document)"
Cohesion: 0.32
Nodes (3): _section_above(), _text_above(), Document

### Community 47 - "frontend/src (disambiguation/page.tsx)"
Cohesion: 0.60
Nodes (5): DisambiguationPage(), handleResolve(), getProjectSummary(), listDisambiguation(), resolveDisambiguation()

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 360 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (Settings)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (documents.py)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (structure_linker.py)`, `backend/dpr_auditai (test_corridor_and_export_seal.py)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (uuid)`, `backend/dpr_auditai (typing)`, `backend/dpr_auditai (UserContext)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (audits.py)`, `backend/dpr_auditai (test_finding_lifecycle_and_reaudit.py)`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `BundleFacts` (e.g. with `run_engine_a()` and `run_engine_b()`) actually correct?**
  _`BundleFacts` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `nirikshak/nirikshak (BundleFacts)` be split into smaller, more focused modules?**
  _Cohesion score 0.059025394646533974 - nodes in this community are weakly interconnected._
- **Why does `BundleFacts` connect `nirikshak/nirikshak (BundleFacts)` to `backend/tests (run_engine_c())`, `backend/dpr_auditai (ensure_nirikshak_on_path())`, `backend/dpr_auditai (test_corridor_and_export_seal.py)`, `nirikshak/nirikshak (bundle.py)`, `nirikshak/nirikshak (DocumentSet)`, `backend/dpr_auditai (engine_a.py)`, `backend/dpr_auditai (spatial.py)`, `nirikshak/nirikshak (extract_alignment_curves())`, `backend/dpr_auditai (engine_b.py)`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 35 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 35 INFERRED edges - model-reasoned connections that need verification._
- **Should `nirikshak/nirikshak (app.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.0625694187338023 - nodes in this community are weakly interconnected._