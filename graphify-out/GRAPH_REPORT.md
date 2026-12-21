# Graph Report - Aquacultur WS  (2026-11-11)

## Corpus Check
- 71 files · ~64,544 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 7, .csv 3, .joblib 1)

## Summary
- 986 nodes · 2179 edges · 55 communities (43 shown, 12 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 95 edges (avg confidence: 0.86)
- Token cost: 88,048 input · 0 output

## Community Hubs (Navigation)
- Hub Loop, Boat and Detector
- Gemini Agent Service
- Frontend Dependencies
- Agent Data Tools
- Fish Health API Tests
- Frontend Types and Live Store
- First Alert and Auth Tests
- App Shell, Farmer and Impact Pages
- Fish Health API Ingestion
- Live Page and Lake Map
- Reports, Benchmarks and UI Cards
- Fish Health Prediction and SHAP
- Lake Geometry and Navigation
- Webapp API Routes
- Design System Tokens
- Zone Health Page and Charts
- Simulator World and Core Tests
- TypeScript App Config
- Fish Health Model Docs
- Reading Store
- Synthetic Pond Dataset Generator
- PDF Report Builder
- TypeScript Node Config
- Training Scripts and Logging
- Model Benchmarking
- Agents and Detection Pipeline Docs
- Ask the Lake and Voice UI
- Agent API Endpoints
- Translations (i18n)
- Dashboard README and Deployment
- Password Gate
- Feature Engineering
- Mission Planning Endpoints
- Zone Health Bridge
- Reporter, Farmer View and Voice Docs
- Camera and Transcribe Endpoints
- Sensor Rig and Ingest Docs
- Simulated Camera Frames
- Farmer and Voice Endpoints
- Demo Video Plan
- Advice and Feature Explanations
- Feature and Prediction Docs
- Scenario and Boat Commands
- CPCB Classification
- Lint Config
- Real Boat Endpoints
- Cloud Build Config
- Pollution Scenario Shape
- Backend Requirements
- TypeScript Root Config
- Deploy Script
- Run Script

## God Nodes (most connected - your core abstractions)
1. `useI18n()` - 45 edges
2. `Hub` - 38 edges
3. `api()` - 23 edges
4. `Boat` - 22 edges
5. `ErrorNote()` - 20 edges
6. `Live()` - 20 edges
7. `150-second ten-scene storyboard` - 20 edges
8. `Lake` - 19 edges
9. `World` - 19 edges
10. `Store` - 19 edges

## Surprising Connections (you probably didn't know these)
- `Real boat connection (/api/ingest, camera frame, waypoints)` --semantically_similar_to--> `POST /ingest/{pond_id}`  [INFERRED] [semantically similar]
  Aquaculture_Webapp/README.md → Aquaculture_Model/README.md
- `In-memory per-pond live buffers (26 h)` --semantically_similar_to--> `Cloud Run deployment (deploy.sh, single instance)`  [INFERRED] [semantically similar]
  Aquaculture_Model/README.md → Aquaculture_Webapp/README.md
- `Theme colour and inline SVG favicon (#0f766e teal)` --conceptually_related_to--> `DESIGN.md (MongoDB-design-analysis design system)`  [AMBIGUOUS]
  Aquaculture_Webapp/frontend/index.html → DESIGN.md
- `Zone health: fish-health model per lake zone (zone_health.py)` --references--> `24 h history requirement and reliable flag`  [INFERRED]
  Aquaculture_Webapp/README.md → Aquaculture_Model/README.md
- `Webapp backend requirements.txt` --references--> `Model bundle models/fish_health_model.joblib`  [INFERRED]
  Aquaculture_Webapp/backend/requirements.txt → Aquaculture_Model/README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **AquaSentinel detect-to-diagnose agent flow** — aquaculture_webapp_readme_simulator, aquaculture_webapp_readme_anomaly_detector, aquaculture_webapp_readme_planner_agent, aquaculture_webapp_readme_plume_tracing, aquaculture_webapp_readme_visual_inspector_agent, aquaculture_webapp_readme_diagnostician_agent, aquaculture_webapp_readme_cpcb_criteria, aquaculture_webapp_readme_zone_health [EXTRACTED 1.00]
- **Fish-health prediction pipeline (rig to advice)** — aquaculture_model_readme_esp32_water_quality_rig, aquaculture_model_readme_data_cleaning, aquaculture_model_readme_engineered_features, aquaculture_model_readme_lightgbm_model, aquaculture_model_readme_critical_weight, aquaculture_model_readme_treeshap_top_factors, aquaculture_model_readme_rule_based_advice [INFERRED 0.85]
- **Label simulated results and never fake output** — aquaculture_webapp_readme_no_key_degradation, aquaculture_webapp_readme_simulator, aquaculture_webapp_readme_benchmarks_page, aquaculture_webapp_docs_demo_video_plan_only_built_features_rule, aquaculture_model_readme_simulated_training_data, aquaculture_webapp_readme_impact_view [INFERRED 0.85]

## Communities (55 total, 12 thin omitted)

### Community 0 - "Hub Loop, Boat and Detector"
Cohesion: 0.05
Nodes (6): Detector, status(), Hub, _ratio(), Boat, Trace

### Community 1 - "Gemini Agent Service"
Cohesion: 0.05
Nodes (28): Alert, Alerts, ask(), diagnose(), farmer_brief(), FarmerBrief, Finding, _in_language() (+20 more)

### Community 2 - "Frontend Dependencies"
Cohesion: 0.06
Nodes (43): dependencies, leaflet@^1.9.4, lucide-react@^1.55.0, react@^19.2.8, react-dom@^19.2.8, react-leaflet@^5.0.0, react-markdown@^10.1.0, remark-gfm@^4.0.1 (+35 more)

### Community 3 - "Agent Data Tools"
Cohesion: 0.09
Nodes (22): _anomaly_view(), classify_water_quality(), compare_periods(), cpcb_criteria(), get_baseline(), get_boat_status(), get_hotspots(), get_lake_map() (+14 more)

### Community 4 - "Fish Health API Tests"
Cohesion: 0.07
Nodes (15): test_bad_input(), test_ingest_and_status(), test_ingest_future_timestamp_keeps_history(), test_ingest_memory_is_bounded(), test_ingest_mixed_timezones(), test_ingest_too_old_rejected(), test_predict_critical_and_healthy(), test_sensor_fault_removed() (+7 more)

### Community 5 - "Frontend Types and Live Store"
Cohesion: 0.09
Nodes (31): wsUrl(), Ctx, LiveContext, LiveProvider(), Msg, reduce(), metaSummary(), missionSummary() (+23 more)

### Community 6 - "First Alert and Auth Tests"
Cohesion: 0.09
Nodes (12): _facts(), _parse(), _prompt(), quick_alert(), rule_alert(), gated(), _anomaly(), client() (+4 more)

### Community 7 - "App Shell, Farmer and Impact Pages"
Cohesion: 0.13
Nodes (29): App(), osDark(), readRoute(), Route, Shell(), TabId, TABS, appendVoice() (+21 more)

### Community 8 - "Fish Health API Ingestion"
Cohesion: 0.10
Nodes (10): check_key(), clear_pond(), health(), ingest(), _local_naive(), model_info(), pond_status(), Reading (+2 more)

### Community 9 - "Live Page and Lake Map"
Cohesion: 0.17
Nodes (25): fmt(), boatIcon(), Fit(), label(), LakeMap(), pin(), Props, RAMP (+17 more)

### Community 11 - "Reports, Benchmarks and UI Cards"
Cohesion: 0.19
Nodes (24): api(), apiUrl(), Card(), ErrorNote(), GeminiOff(), Spinner(), useAction(), Bench (+16 more)

### Community 12 - "Fish Health Prediction and SHAP"
Cohesion: 0.11
Nodes (11): DataQuality, _explain(), Factor, predict(), predict_latest(), predict_series(), Prediction, PredictRequest (+3 more)

### Community 13 - "Lake Geometry and Navigation"
Cohesion: 0.13
Nodes (3): _frange(), Lake, Place

### Community 14 - "Webapp API Routes"
Cohesion: 0.13
Nodes (14): agents_status(), anomalies(), anomaly_frame(), benchmarks(), camera_latest(), impact(), lifespan(), list_alerts() (+6 more)

### Community 15 - "Design System Tokens"
Cohesion: 0.14
Nodes (18): Phone layout scene in Hindi, dark theme, DESIGN.md (MongoDB-design-analysis design system), Badges and status, Brand teal deep (#001e2b) hero/footer/code surfaces, Card components (12px radius, hairline border), Code block and code mockup card, Colour tokens, Euclid Circular A typeface (+10 more)

### Community 16 - "Zone Health Page and Charts"
Cohesion: 0.17
Nodes (18): LineChart(), Props, Pt, HEALTH, HealthBadge(), healthColor(), STATUS, StatusChip() (+10 more)

### Community 17 - "Simulator World and Core Tests"
Cohesion: 0.17
Nodes (6): World, run_survey(), test_clean_lake_raises_no_alarm(), test_discharge_already_active_at_startup_is_caught_on_first_pass(), test_scenario_is_detected_and_traced_to_source(), test_zone_model_risk_rises_under_sustained_industrial_discharge()

### Community 18 - "TypeScript App Config"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 19 - "Fish Health Model Docs"
Cohesion: 0.18
Nodes (12): Aquaculture Fish Health API README, API configuration environment variables, LightGBM + XGBoost ensemble (rejected), Unified logging format (app/logging_config.py), Model bundle models/fish_health_model.joblib, Retrain pipeline (generate dataset, benchmark, train_final), Aquaculture_Model requirements.txt (serving pins), fastapi==0.143.0 (+4 more)

### Community 21 - "Synthetic Pond Dataset Generator"
Cohesion: 0.14
Nodes (8): m_mlp(), ar1(), do_saturation(), nh3_fraction(), pulse(), schedule(), simulate_pond(), stress()

### Community 22 - "PDF Report Builder"
Cohesion: 0.17
Nodes (6): build_pdf(), _fmt(), _markdown(), flush(), _md_inline(), _table()

### Community 23 - "TypeScript Node Config"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 25 - "Model Benchmarking"
Cohesion: 0.14
Nodes (4): m_lgb(), m_xgb(), score(), seq_matrix()

### Community 26 - "Agents and Detection Pipeline Docs"
Cohesion: 0.24
Nodes (13): 150-second ten-scene storyboard, True-source check on the map, Google Agent Development Kit agents, Robust z-score anomaly detector with CPCB limit checks (anomaly.py), Benchmarks page (simulator-measured), Community alerts in English, Tamil and Hindi, CPCB Designated Best Use criteria (cpcb_criteria.json), Diagnostician agent (+5 more)

### Community 27 - "Ask the Lake and Voice UI"
Cohesion: 0.20
Nodes (10): BACKEND, clock(), Props, Props, VoiceButton(), SUGGESTIONS, Turn, ToolCall (+2 more)

### Community 28 - "Agent API Endpoints"
Cohesion: 0.19
Nodes (11): _agent_call(), agents_test(), AlertIn, ask(), AskIn, create_alert(), create_report(), diagnose() (+3 more)

### Community 29 - "Translations (i18n)"
Cohesion: 0.15
Nodes (14): Ctx, DICT, en, fill(), hi, I18n, I18nProvider(), initial() (+6 more)

### Community 30 - "Dashboard README and Deployment"
Cohesion: 0.19
Nodes (11): Feature coverage checklist, AquaSentinel frontend HTML entry (index.html), #root mount point loading /src/main.tsx, Theme colour and inline SVG favicon (#0f766e teal), AquaSentinel dashboard README, Shared APP_PASSWORD login gate, AquaSentinel dashboard and Gemini agent layer, AquaSentinel autonomous boat (+3 more)

### Community 31 - "Password Gate"
Cohesion: 0.24
Nodes (5): _basic_ok(), _cookie_ok(), _header(), PasswordGate, _token()

### Community 32 - "Feature Engineering"
Cohesion: 0.29
Nodes (4): build_features(), clean(), feature_columns(), _pond_features()

### Community 33 - "Mission Planning Endpoints"
Cohesion: 0.17
Nodes (7): BoatReading, MissionIn, plan_mission(), preset_mission(), PresetIn, settings(), SettingsIn

### Community 35 - "Reporter, Farmer View and Voice Docs"
Cohesion: 0.25
Nodes (11): Rule-based operator advice, reportlab, Ask the Lake, Farmer view, Impact view, Live voice over Gemini Live API (agents/voice.py, /ws/voice), Multilingual interface (English, Tamil, Hindi), Officer view (+3 more)

### Community 36 - "Camera and Transcribe Endpoints"
Cohesion: 0.25
Nodes (5): camera_frame(), camera_inspect(), _read_image(), reset(), transcribe()

### Community 37 - "Sensor Rig and Ingest Docs"
Cohesion: 0.27
Nodes (10): ESP32 direct push with NTP time sync, ESP32 water-quality rig (DS18B20, TDS, turbidity, pH), Fish Health API (FastAPI), Health classes: Healthy / Stressed / Critical, POST /ingest/{pond_id}, GET /ponds/{pond_id}/status, POST /predict/series, ThingSpeak channel (field mapping) (+2 more)

### Community 39 - "Farmer and Voice Endpoints"
Cohesion: 0.25
Nodes (4): _short(), farmer(), live(), voice_socket()

### Community 40 - "Demo Video Plan"
Cohesion: 0.29
Nodes (5): AquaSentinel 2:30 product demo video plan, AI Builder Cup, Final quality checklist, Recording instructions and setup, Voice-over script (~260 words)

### Community 42 - "Feature and Prediction Docs"
Cohesion: 0.29
Nodes (7): Sensor data cleaning and 5-min resampling, Domain features (Emerson toxic-ammonia fraction, oxygen saturation, compensated TDS), 80 engineered time-window features, 24 h history requirement and reliable flag, POST /predict, TreeSHAP top_factors per prediction, Daily pH swing x turbidity (algal-bloom indicator)

### Community 43 - "Scenario and Boat Commands"
Cohesion: 0.29
Nodes (6): add_scenario(), boat_command(), BoatCommand, clear_scenarios(), _need_sim(), ScenarioIn

### Community 44 - "CPCB Classification"
Cohesion: 0.33
Nodes (4): classify(), _meets(), collect(), test_cpcb_classification()

### Community 45 - "Lint Config"
Cohesion: 0.33
Nodes (5): plugins, rules, react/only-export-components, react/rules-of-hooks, $schema

### Community 46 - "Real Boat Endpoints"
Cohesion: 0.40
Nodes (3): boat_waypoints(), _check_ingest_key(), ingest()

### Community 47 - "Cloud Build Config"
Cohesion: 0.40
Nodes (4): images, steps, args, name

### Community 49 - "Backend Requirements"
Cohesion: 0.67
Nodes (3): Webapp backend requirements.txt, google-adk, google-genai

## Ambiguous Edges - Review These
- `Theme colour and inline SVG favicon (#0f766e teal)` → `DESIGN.md (MongoDB-design-analysis design system)`  [AMBIGUOUS]
  Aquaculture_Webapp/frontend/index.html · relation: conceptually_related_to

## Knowledge Gaps
- **12 isolated node(s):** `Domain features (Emerson toxic-ammonia fraction, oxygen saturation, compensated TDS)`, `POST /predict/series`, `google-genai`, `Impact view`, `Shared APP_PASSWORD login gate` (+7 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 346 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Hub` connect `Hub Loop, Boat and Detector` to `Zone Health Bridge`, `Backend Module Imports`, `Webapp API Routes`, `Simulator World and Core Tests`, `Reading Store`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `Hub` (e.g. with `Detector` and `Boat`) actually correct?**
  _`Hub` has 5 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Domain features (Emerson toxic-ammonia fraction, oxygen saturation, compensated TDS)`, `POST /predict/series`, `google-genai` to the rest of the system?**
  _12 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Hub Loop, Boat and Detector` be split into smaller, more focused modules?**
  _Cohesion score 0.05442428730099963 - nodes in this community are weakly interconnected._
- **Why does `Lake` connect `Lake Geometry and Navigation` to `Hub Loop, Boat and Detector`, `Simulator World and Core Tests`, `Backend Module Imports`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `Boat` (e.g. with `Hub` and `Lake`) actually correct?**
  _`Boat` has 2 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Theme colour and inline SVG favicon (#0f766e teal)` and `DESIGN.md (MongoDB-design-analysis design system)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._