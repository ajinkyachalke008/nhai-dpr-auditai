# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 161 files · ~60,162 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1089 nodes · 3356 edges · 73 communities (47 shown, 26 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 326 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- backend/dpr_auditai (test_corridor_and_export_seal.py)
- backend/dpr_auditai (Settings)
- ground_truth/runner.py (runner.py)
- nirikshak/nirikshak (app.py)
- nirikshak/nirikshak (engine.py)
- backend/dpr_auditai (typing)
- backend/dpr_auditai (VaultService)
- backend/tests (uuid)
- backend/dpr_auditai (Project)
- backend/dpr_auditai (worker.py)
- frontend/src (api-client.ts)
- backend/dpr_auditai (document_registry.py)
- backend/dpr_auditai (db/models.py)
- frontend/src (FindingStatusPanel.tsx)
- nirikshak/nirikshak (bundle.py)
- nirikshak/nirikshak (re)
- backend/dpr_auditai (schemas.py)
- nirikshak/nirikshak (test_nirikshak.py)
- nirikshak/nirikshak (DocumentSet)
- nirikshak/nirikshak (BundleFacts)
- backend/dpr_auditai (deps.py)
- frontend/tsconfig.json (compilerOptions)
- backend/dpr_auditai (spatial.py)
- backend/docker-compose.yml (postgres)
- frontend/src (completeness/page.tsx)
- frontend/src (UnifiedAuditConsole.tsx)
- nirikshak/nirikshak (chainage.py)
- backend/dpr_auditai (engine_a.py)
- backend/dpr_auditai (seven_point.py)
- backend/dpr_auditai (nirikshak_bridge.py)
- backend/dpr_auditai (engine_b.py)
- frontend/src (types.ts)
- backend/dpr_auditai (test_registry_precedence_completeness.p
- nirikshak/nirikshak (extract_alignment_curves())
- frontend/src (review/page.tsx)
- frontend/package.json (devDependencies)
- frontend/src (CorridorStripViewer.tsx)
- frontend/src (apiFetch())
- backend/tests (run_engine_c())
- nirikshak/nirikshak (nirikshak/models.py)
- frontend/package.json (package.json)
- nirikshak/nirikshak (Structure)
- frontend/eslint.config.mjs (eslint.config.mjs)
- nirikshak/nirikshak (Table)
- nirikshak/nirikshak (Document)
- nirikshak/nirikshak (HarnessReport)
- backend/dpr_auditai (FastAPI)
- backend/dpr_auditai (execute_audit_pipeline())
- frontend/package.json (dependencies)
- frontend/src (disambiguation/page.tsx)
- backend/dpr_auditai (GUID)
- frontend/package.json (scripts)
- frontend/package.json (vitest.config.ts)
- frontend/src (layout.tsx)
- frontend/package.json (@testing-library/jest-dom)
- nirikshak/nirikshak (RoadTable)
- frontend/package.json (@types/react@^19.1.0)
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
8. `UnifiedAuditConsole()` - 31 edges
9. `_eval_case()` - 31 edges
10. `Document` - 28 edges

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

## Communities (73 total, 26 thin omitted)

### Community 0 - "backend/dpr_auditai (test_corridor_and_export_seal.py)"
Cohesion: 0.05
Nodes (38): download_export(), get_export_seal(), _load_export_context(), CompletenessCheck, Finding, compute_signoff_seal(), export_bundle(), _primary_evidence_caption() (+30 more)

### Community 1 - "backend/dpr_auditai (Settings)"
Cohesion: 0.09
Nodes (17): create_app(), login(), refresh_token(), get_settings(), Settings, TokenResponse, narrate_finding_local(), validate_narration_numbers() (+9 more)

### Community 2 - "ground_truth/runner.py (runner.py)"
Cohesion: 0.08
Nodes (22): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), test_ground_truth_isolated_from_harness_and_passes(), Isolated Ground Truth Evaluation Docs (ground_truth/README.md), main(), _make_pdf() (+14 more)

### Community 3 - "nirikshak/nirikshak (app.py)"
Cohesion: 0.14
Nodes (22): test_nirikshak_docx_uses_actual_rule_count(), evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main(), page_accuracy() (+14 more)

### Community 4 - "nirikshak/nirikshak (engine.py)"
Cohesion: 0.17
Nodes (26): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), _criterion(), fmt(), CheckResult, SourceRef, _obs(), r001_appendix_a4(), r002_required_docs() (+18 more)

### Community 5 - "backend/dpr_auditai (typing)"
Cohesion: 0.11
Nodes (9): list_disambiguation(), resolve_disambiguation(), ProjectMembership, transition_finding(), record_audit_event(), require_role(), resolve_project_role(), test_rbac_role_boundaries() (+1 more)

### Community 6 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.12
Nodes (6): list_documents(), stream_document_file(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred(), PostgreSQL 16 SET LOCAL RLS & AES-256-GCM Vault, FastAPI Backend & PostgreSQL 16 RLS Architecture (backend/README.md)

### Community 7 - "backend/tests (uuid)"
Cohesion: 0.16
Nodes (11): lifespan(), _ensure_default_users(), User, create_engine_and_sessionmaker(), init_schema(), hash_password(), test_project_delete_preserves_audit_tombstone(), test_intra_doc_r008_before_linking_and_basis_isolated_key() (+3 more)

### Community 8 - "backend/dpr_auditai (Project)"
Cohesion: 0.18
Nodes (15): get_me(), patch_document_authority(), create_project(), delete_project(), get_completeness(), get_project_audit_logs(), get_project_corridor(), get_project_dashboard() (+7 more)

### Community 9 - "backend/dpr_auditai (worker.py)"
Cohesion: 0.13
Nodes (6): downgrade(), upgrade(), _build_corridor_telemetry(), get_scoped_db(), seed_rule_definitions(), test_finding_transitions_rationale_rbac_and_reaudit()

### Community 10 - "frontend/src (api-client.ts)"
Cohesion: 0.13
Nodes (19): nextConfig, EvaluationPage(), LoginPage(), handleSubmit(), ProjectDashboardPage(), AppNav(), AppNavProps, API_BASE (+11 more)

### Community 11 - "backend/dpr_auditai (document_registry.py)"
Cohesion: 0.15
Nodes (10): upload_documents(), Document, DocumentRevision, _check_magic_and_pages(), classify_doc_type(), parse_revision_and_date(), stage_and_register_upload(), _authority_sort_key() (+2 more)

### Community 12 - "backend/dpr_auditai (db/models.py)"
Cohesion: 0.14
Nodes (11): AuditLog, Base, FindingTransition, RuleDefinition, Structure, UncertainMatch, _utcnow(), link_structures() (+3 more)

### Community 13 - "frontend/src (FindingStatusPanel.tsx)"
Cohesion: 0.14
Nodes (18): DisambiguationQueue(), DisambiguationQueueProps, EvidenceInspectorPdfJsProps, BOQ_BADGE, FindingStatusPanel(), FindingStatusPanelProps, sampleCorridor, sampleMatches (+10 more)

### Community 14 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.18
Nodes (20): _bridge_kind(), build_facts(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec(), extract_cost() (+12 more)

### Community 15 - "nirikshak/nirikshak (re)"
Cohesion: 0.11
Nodes (14): check_appendix_a4(), _road_kind(), _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text() (+6 more)

### Community 16 - "backend/dpr_auditai (schemas.py)"
Cohesion: 0.14
Nodes (13): list_findings(), patch_finding_status(), render_evidence(), AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest, DocumentRead (+5 more)

### Community 17 - "nirikshak/nirikshak (test_nirikshak.py)"
Cohesion: 0.15
Nodes (8): _cache_path(), _doc_id(), _kind_for(), load_bundle(), _safe_join(), stage_uploaded_files(), SampleBundleIntegrationTests, UploadStagingTests

### Community 18 - "nirikshak/nirikshak (DocumentSet)"
Cohesion: 0.14
Nodes (8): DocumentSet, _bbox_for(), crop_with_context(), _page_image(), page_with_highlight(), png_bytes(), _quote_bbox(), resolve_doc()

### Community 19 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.15
Nodes (14): BundleFacts, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts(), _duplicate(), _first_curve(), Injection (+6 more)

### Community 20 - "backend/dpr_auditai (deps.py)"
Cohesion: 0.15
Nodes (6): get_app_settings(), get_db(), get_project_scope(), get_session_maker(), get_audit_status(), trigger_audit()

### Community 21 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 22 - "backend/dpr_auditai (spatial.py)"
Cohesion: 0.19
Nodes (7): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_chainage_decimal_suffix_and_bounds(), test_side_direction_and_basis_isolated_key()

### Community 23 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 24 - "frontend/src (completeness/page.tsx)"
Cohesion: 0.23
Nodes (14): CompletenessPage(), handleOverride(), CompletenessMatrix(), CompletenessMatrixProps, STATE_BADGE, sampleChecks, sampleDocs, handleOverrideDoc() (+6 more)

### Community 25 - "frontend/src (UnifiedAuditConsole.tsx)"
Cohesion: 0.25
Nodes (16): ExportsPage(), handleDownload(), ConsoleTab, fmtInr(), fmtKm(), UnifiedAuditConsole(), handleDownload(), handleTransition() (+8 more)

### Community 26 - "nirikshak/nirikshak (chainage.py)"
Cohesion: 0.14
Nodes (8): extract_extent(), _decimal_km_to_m(), fmt_km(), nearest(), overlap(), parse_all(), parse_chainage(), parse_range()

### Community 27 - "backend/dpr_auditai (engine_a.py)"
Cohesion: 0.20
Nodes (5): SevenPointEvidence, CandidateFinding, _convert_nirikshak_evidence(), run_engine_a(), reconcile_reaudit_findings()

### Community 28 - "backend/dpr_auditai (seven_point.py)"
Cohesion: 0.18
Nodes (4): EvidenceVerifier, _make_verifier(), test_verifier_four_modes(), 7-Point Evidence Verifier

### Community 29 - "backend/dpr_auditai (nirikshak_bridge.py)"
Cohesion: 0.20
Nodes (3): ensure_nirikshak_on_path(), extract_report_cost_and_contamination(), test_engine_a_xdoc_cost_drift_and_contamination()

### Community 30 - "backend/dpr_auditai (engine_b.py)"
Cohesion: 0.25
Nodes (6): run_engine_b(), BoqAuditPayload, extract_boq_payload(), _select_recap_sheet(), _to_float(), test_engine_b_ham_epc_utility_gst_and_three_way_classification()

### Community 31 - "frontend/src (types.ts)"
Cohesion: 0.19
Nodes (12): AuditTrailTable(), AuditLogItem, CompletenessState, DisambiguationCandidate, FindingStatus, KmzMarker, KmzTrack, ProjectSummary (+4 more)

### Community 32 - "backend/dpr_auditai (test_registry_precedence_completeness.p"
Cohesion: 0.21
Nodes (5): CompletenessTemplateItem, evaluate_completeness(), template_for_project(), _minimal_pdf_bytes(), test_zip_slip_precedence_and_completeness_matrix()

### Community 33 - "nirikshak/nirikshak (extract_alignment_curves())"
Cohesion: 0.21
Nodes (7): extract_alignment_curves(), _cell(), Curve, extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 34 - "frontend/src (review/page.tsx)"
Cohesion: 0.26
Nodes (10): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), ReviewPage(), handleTransition(), EvidenceInspectorPdfJs(), renderWithPdfJs(), documentFileUrl(), evidenceRenderUrl(), listFindings() (+2 more)

### Community 35 - "frontend/package.json (devDependencies)"
Cohesion: 0.15
Nodes (13): devDependencies, jsdom@^26.0.0, tailwindcss@^4.0.0, @tailwindcss/postcss@^4.0.0, @testing-library/react@^16.3.0, @types/react-dom@^19.1.0, typescript@^5.7.2, vitest@^3.0.5 (+5 more)

### Community 36 - "frontend/src (CorridorStripViewer.tsx)"
Cohesion: 0.26
Nodes (10): CorridorPage(), CorridorStripViewer(), CorridorStripViewerProps, formatChainage(), SelectedItem, SEV_COLOR, getCorridor(), CorridorData (+2 more)

### Community 37 - "frontend/src (apiFetch())"
Cohesion: 0.44
Nodes (11): ProjectsPage(), handleCreate(), handleLoadSampleBundle(), handleUploadAndAudit(), apiFetch(), createProject(), getAuditStatus(), listProjects() (+3 more)

### Community 38 - "backend/tests (run_engine_c())"
Cohesion: 0.31
Nodes (5): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases()

### Community 40 - "frontend/package.json (package.json)"
Cohesion: 0.20
Nodes (9): eslint@^9.18.0, eslint-config-next@15.5.0, @types/node@^22.10.0, name, private, version, eslint, eslint-config-next (+1 more)

### Community 41 - "nirikshak/nirikshak (Structure)"
Cohesion: 0.22
Nodes (3): Structure, default_bundle_dir(), RuleNullSafetyTests

### Community 42 - "frontend/eslint.config.mjs (eslint.config.mjs)"
Cohesion: 0.25
Nodes (6): compat, __dirname, eslintConfig, __filename, @eslint/eslintrc@^3.2.0, @eslint/eslintrc

### Community 44 - "nirikshak/nirikshak (Document)"
Cohesion: 0.32
Nodes (3): _section_above(), _text_above(), Document

### Community 47 - "backend/dpr_auditai (execute_audit_pipeline())"
Cohesion: 0.29
Nodes (3): get_vault(), execute_audit_pipeline(), _set_stage()

### Community 48 - "frontend/package.json (dependencies)"
Cohesion: 0.29
Nodes (7): dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0, react-dom@19.1.0, pdfjs-dist, react-dom

### Community 49 - "frontend/src (disambiguation/page.tsx)"
Cohesion: 0.52
Nodes (6): DisambiguationPage(), handleResolve(), handleResolveDisambig(), getProjectSummary(), listDisambiguation(), resolveDisambiguation()

### Community 51 - "frontend/package.json (scripts)"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, start, test

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 368 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (test_corridor_and_export_seal.py)`, `backend/dpr_auditai (test_registry_precedence_completeness.p`, `backend/dpr_auditai (typing)`, `backend/dpr_auditai (VaultService)`, `backend/tests (uuid)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (execute_audit_pipeline())`, `backend/dpr_auditai (schemas.py)`, `backend/dpr_auditai (deps.py)`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `BundleFacts` (e.g. with `run_engine_a()` and `run_engine_b()`) actually correct?**
  _`BundleFacts` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `backend/dpr_auditai (test_corridor_and_export_seal.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.05225885225885226 - nodes in this community are weakly interconnected._
- **Why does `BundleFacts` connect `nirikshak/nirikshak (BundleFacts)` to `nirikshak/nirikshak (extract_alignment_curves())`, `nirikshak/nirikshak (app.py)`, `nirikshak/nirikshak (engine.py)`, `backend/tests (run_engine_c())`, `nirikshak/nirikshak (Structure)`, `nirikshak/nirikshak (bundle.py)`, `nirikshak/nirikshak (re)`, `nirikshak/nirikshak (test_nirikshak.py)`, `nirikshak/nirikshak (DocumentSet)`, `backend/dpr_auditai (spatial.py)`, `nirikshak/nirikshak (chainage.py)`, `backend/dpr_auditai (engine_a.py)`, `backend/dpr_auditai (nirikshak_bridge.py)`, `backend/dpr_auditai (engine_b.py)`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Are the 37 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 37 INFERRED edges - model-reasoned connections that need verification._
- **Should `backend/dpr_auditai (Settings)` be split into smaller, more focused modules?**
  _Cohesion score 0.09098039215686274 - nodes in this community are weakly interconnected._