# Graph Report - NHAI abinivesh  (2026-12-06)

## Corpus Check
- 154 files · ~51,819 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1009 nodes · 3022 edges · 59 communities (34 shown, 25 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 299 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- frontend/src (api-client.ts)
- nirikshak/nirikshak (app.py)
- backend/dpr_auditai (Settings)
- nirikshak/nirikshak (BundleFacts)
- backend/dpr_auditai (document_registry.py)
- backend/dpr_auditai (uuid)
- nirikshak/nirikshak (bundle.py)
- backend/dpr_auditai (deps.py)
- backend/dpr_auditai (worker.py)
- backend/dpr_auditai (Project)
- nirikshak/nirikshak (re)
- backend/dpr_auditai (VaultService)
- backend/dpr_auditai (spatial.py)
- frontend/tsconfig.json (compilerOptions)
- backend/dpr_auditai (findings.py)
- backend/dpr_auditai (engine_a.py)
- backend/dpr_auditai (db/models.py)
- backend/docker-compose.yml (postgres)
- backend/dpr_auditai (nirikshak_bridge.py)
- backend/dpr_auditai (engine_b.py)
- backend/dpr_auditai (seven_point.py)
- backend/dpr_auditai (documents.py)
- nirikshak/nirikshak (chainage.py)
- backend/dpr_auditai (disambiguation.py)
- backend/dpr_auditai (security/__init__.py)
- backend/dpr_auditai (schemas.py)
- backend/tests (run_engine_c())
- frontend/package.json (devDependencies)
- ground_truth/runner.py (run_all())
- nirikshak/nirikshak (extract_alignment_curves())
- backend/dpr_auditai (completeness.py)
- frontend/package.json (package.json)
- frontend/eslint.config.mjs (eslint.config.mjs)
- nirikshak/nirikshak (Document)
- nirikshak/nirikshak (HarnessReport)
- frontend/package.json (dependencies)
- backend/dpr_auditai (GUID)
- frontend/package.json (scripts)
- frontend/package.json (vitest.config.ts)
- frontend/package.json (@testing-library/jest-dom)
- nirikshak/nirikshak (_road_kind())
- nirikshak/nirikshak (RoadTable)
- frontend/package.json (@types/react@^19.1.0)
- frontend/postcss.config.mjs (postcss.config.mjs)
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

## Communities (59 total, 25 thin omitted)

### Community 0 - "frontend/src (api-client.ts)"
Cohesion: 0.05
Nodes (84): Next.js 15 PDF.js Officer Console Docs (frontend/README.md), nextConfig, EvaluationPage(), metadata, LoginPage(), handleSubmit(), CompletenessPage(), handleOverride() (+76 more)

### Community 1 - "nirikshak/nirikshak (app.py)"
Cohesion: 0.05
Nodes (37): main(), evidence_block(), get_audit(), get_bundle(), get_harness(), kpi(), main(), page_accuracy() (+29 more)

### Community 2 - "backend/dpr_auditai (Settings)"
Cohesion: 0.05
Nodes (28): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), create_app(), get_me(), login(), refresh_token() (+20 more)

### Community 3 - "nirikshak/nirikshak (BundleFacts)"
Cohesion: 0.07
Nodes (46): NIRIKSHAK 19-Rule Deterministic Engine (R001-R019), BundleFacts, _criterion(), Structure, _bump_road_total(), _bump_stated_len(), _bump_subestimate(), clone_facts() (+38 more)

### Community 4 - "backend/dpr_auditai (document_registry.py)"
Cohesion: 0.05
Nodes (35): CompletenessCheck, export_bundle(), extract_kmz_coordinates(), extract_pptx_text(), extract_dxf_conditional(), extract_pdf_document(), IntelRouter, _paddle_ocr_fallback() (+27 more)

### Community 5 - "backend/dpr_auditai (uuid)"
Cohesion: 0.09
Nodes (26): downgrade(), upgrade(), lifespan(), _ensure_default_users(), AuditLog, Base, FindingTransition, Structure (+18 more)

### Community 6 - "nirikshak/nirikshak (bundle.py)"
Cohesion: 0.15
Nodes (23): _bridge_kind(), build_facts(), check_appendix_a4(), CostSummary, _count_key(), _culvert_kind(), extract_bypasses(), extract_clearance_spec() (+15 more)

### Community 7 - "backend/dpr_auditai (deps.py)"
Cohesion: 0.15
Nodes (7): get_app_settings(), get_db(), get_project_scope(), get_session_maker(), get_audit_status(), trigger_audit(), AuditRun

### Community 8 - "backend/dpr_auditai (worker.py)"
Cohesion: 0.16
Nodes (9): execute_audit_pipeline(), _set_stage(), Document, DocumentRevision, RuleDefinition, seed_rule_definitions(), _authority_sort_key(), override_document_authority() (+1 more)

### Community 9 - "backend/dpr_auditai (Project)"
Cohesion: 0.22
Nodes (10): get_current_user(), create_project(), get_completeness(), get_project_audit_logs(), get_project_summary(), list_projects(), Project, ProjectMembership (+2 more)

### Community 10 - "nirikshak/nirikshak (re)"
Cohesion: 0.14
Nodes (12): _chainages_in_row(), classify(), _clean(), column_index(), find_total(), header_text(), is_int(), numeric() (+4 more)

### Community 11 - "backend/dpr_auditai (VaultService)"
Cohesion: 0.21
Nodes (3): delete_project(), VaultService, test_vault_encrypt_range_stream_and_crypto_shred()

### Community 12 - "backend/dpr_auditai (spatial.py)"
Cohesion: 0.18
Nodes (8): make_canonical_key(), normalise_direction(), normalise_side(), extract_schedule_bundle_facts(), find_section_page(), test_chainage_decimal_suffix_and_bounds(), test_side_direction_and_basis_isolated_key(), Canonical Project Model & Chainage Normalization

### Community 13 - "frontend/tsconfig.json (compilerOptions)"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 14 - "backend/dpr_auditai (findings.py)"
Cohesion: 0.20
Nodes (5): list_findings(), patch_finding_status(), render_evidence(), Finding, transition_finding()

### Community 15 - "backend/dpr_auditai (engine_a.py)"
Cohesion: 0.18
Nodes (5): SevenPointEvidence, CandidateFinding, _convert_nirikshak_evidence(), run_engine_a(), reconcile_reaudit_findings()

### Community 17 - "backend/docker-compose.yml (postgres)"
Cohesion: 0.12
Nodes (16): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, environment (+8 more)

### Community 18 - "backend/dpr_auditai (nirikshak_bridge.py)"
Cohesion: 0.18
Nodes (3): ensure_nirikshak_on_path(), extract_report_cost_and_contamination(), test_engine_a_xdoc_cost_drift_and_contamination()

### Community 19 - "backend/dpr_auditai (engine_b.py)"
Cohesion: 0.23
Nodes (7): run_engine_b(), BoqAuditPayload, extract_boq_payload(), _select_recap_sheet(), _to_float(), test_engine_b_ham_epc_utility_gst_and_three_way_classification(), test_boq_recap_wide_columns_and_duplicate_sheets()

### Community 20 - "backend/dpr_auditai (seven_point.py)"
Cohesion: 0.18
Nodes (4): EvidenceVerifier, _make_verifier(), test_verifier_four_modes(), 7-Point Evidence Verifier

### Community 21 - "backend/dpr_auditai (documents.py)"
Cohesion: 0.21
Nodes (5): get_vault(), list_documents(), patch_document_authority(), stream_document_file(), upload_documents()

### Community 22 - "nirikshak/nirikshak (chainage.py)"
Cohesion: 0.18
Nodes (6): _decimal_km_to_m(), fmt_km(), nearest(), parse_all(), parse_chainage(), parse_range()

### Community 23 - "backend/dpr_auditai (disambiguation.py)"
Cohesion: 0.21
Nodes (4): list_disambiguation(), resolve_disambiguation(), get_evaluation_metrics(), require_role()

### Community 25 - "backend/dpr_auditai (schemas.py)"
Cohesion: 0.27
Nodes (10): AuditRunRead, AuthorityOverrideRequest, CompletenessCheckRead, DisambiguationResolveRequest, DocumentRead, FindingRead, FindingTransitionRequest, ProjectCreate (+2 more)

### Community 26 - "backend/tests (run_engine_c())"
Cohesion: 0.24
Nodes (7): run_engine_c(), _empty_facts(), test_irc_sp84_hc_001_four_cases(), test_irc_sp84_sc_001_four_cases(), test_irc_sp84_vc_001_four_cases(), Curve, overlap()

### Community 27 - "frontend/package.json (devDependencies)"
Cohesion: 0.15
Nodes (13): devDependencies, jsdom@^26.0.0, tailwindcss@^4.0.0, @tailwindcss/postcss@^4.0.0, @testing-library/react@^16.3.0, @types/react-dom@^19.1.0, typescript@^5.7.2, vitest@^3.0.5 (+5 more)

### Community 28 - "ground_truth/runner.py (run_all())"
Cohesion: 0.30
Nodes (6): _make_pdf(), _matches_pred(), MatchStats, run_all(), _score_predictions(), _seed_ground_truth_cases()

### Community 29 - "nirikshak/nirikshak (extract_alignment_curves())"
Cohesion: 0.24
Nodes (6): extract_alignment_curves(), _cell(), extract_curves(), extract_vertical_curves(), _sheet_header(), VerticalCurve

### Community 30 - "backend/dpr_auditai (completeness.py)"
Cohesion: 0.27
Nodes (3): CompletenessTemplateItem, evaluate_completeness(), template_for_project()

### Community 31 - "frontend/package.json (package.json)"
Cohesion: 0.20
Nodes (9): eslint@^9.18.0, eslint-config-next@15.5.0, @types/node@^22.10.0, name, private, version, eslint, eslint-config-next (+1 more)

### Community 32 - "frontend/eslint.config.mjs (eslint.config.mjs)"
Cohesion: 0.25
Nodes (6): compat, __dirname, eslintConfig, __filename, @eslint/eslintrc@^3.2.0, @eslint/eslintrc

### Community 33 - "nirikshak/nirikshak (Document)"
Cohesion: 0.32
Nodes (3): _section_above(), _text_above(), Document

### Community 35 - "frontend/package.json (dependencies)"
Cohesion: 0.29
Nodes (7): dependencies, next@15.5.0, pdfjs-dist@4.10.38, react@19.1.0, react-dom@19.1.0, pdfjs-dist, react-dom

### Community 37 - "frontend/package.json (scripts)"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, start, test

## Knowledge Gaps
- **4 isolated node(s):** `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier`, `NIRIKSHAK 19-Rule Deterministic Engine (R001-R019)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 343 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project` connect `backend/dpr_auditai (Project)` to `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (uuid)`, `backend/dpr_auditai (deps.py)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (findings.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (documents.py)`, `backend/dpr_auditai (disambiguation.py)`, `backend/dpr_auditai (security/__init__.py)`, `backend/dpr_auditai (completeness.py)`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `BundleFacts` (e.g. with `run_engine_a()` and `run_engine_b()`) actually correct?**
  _`BundleFacts` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dpr-auditai-backend`, `Isolated Ground Truth Evaluation Docs (ground_truth/README.md)`, `7-Point Evidence Verifier` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `frontend/src (api-client.ts)` be split into smaller, more focused modules?**
  _Cohesion score 0.0518018018018018 - nodes in this community are weakly interconnected._
- **Why does `_eval_case()` connect `backend/dpr_auditai (uuid)` to `nirikshak/nirikshak (app.py)`, `backend/dpr_auditai (Settings)`, `backend/dpr_auditai (document_registry.py)`, `backend/dpr_auditai (worker.py)`, `backend/dpr_auditai (Project)`, `backend/dpr_auditai (VaultService)`, `backend/dpr_auditai (spatial.py)`, `backend/dpr_auditai (engine_a.py)`, `backend/dpr_auditai (db/models.py)`, `backend/dpr_auditai (nirikshak_bridge.py)`, `backend/dpr_auditai (engine_b.py)`, `backend/dpr_auditai (seven_point.py)`, `backend/tests (run_engine_c())`, `ground_truth/runner.py (run_all())`, `nirikshak/nirikshak (extract_alignment_curves())`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Project` (e.g. with `get_project_scope()` and `get_audit_status()`) actually correct?**
  _`Project` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `nirikshak/nirikshak (app.py)` be split into smaller, more focused modules?**
  _Cohesion score 0.05393000573723465 - nodes in this community are weakly interconnected._