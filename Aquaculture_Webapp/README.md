# AquaSentinel dashboard

Web dashboard and Gemini agent layer for the AquaSentinel autonomous boat: plan a survey in plain
language, watch live water telemetry on a map, detect pollution, trace the plume to its source,
diagnose the likely cause, and produce reports and local-language alerts.

## Run

```bash
./run.sh          # first run installs everything; then open http://localhost:5173
```

Needs `uv` and Node.js. Add your Gemini key to `.env` (created on first run) and restart:

```
GEMINI_API_KEY=...            # https://aistudio.google.com/apikey
GEMINI_MODEL=gemini-3.8-flash # every agent uses exactly this model
GEMMA_MODEL=                  # optional: small model for the first alert, e.g. gemma-4-26b-a4b-it
GEMINI_LIVE_MODEL=            # optional: Live model for spoken conversation, e.g. gemini-3.8-live
```

Without a key the dashboard still runs: simulator, map, charts, anomaly detection, plume tracing,
zone health and table-only PDF reports. The agent features say that Gemini is not configured;
nothing is faked in their place.

Tests: `cd backend && .venv/bin/python -m pytest -q`. Lint: `uvx ruff check .` from the workspace root.
CI (`.github/workflows/ci.yml`) runs both test suites, ruff, and the dashboard's lint, type-check and build on every push.

Recorded benchmarks: with the app running, `cd backend && .venv/bin/python scripts/run_benchmarks.py` plays the four
pollution scenarios and saves `backend/data/benchmarks/latest.json` (and `.md`). The Benchmarks page shows it as the
last recorded run. It resets the demo's data.

## Languages, voice and screen sizes

- **Language**: pick English, தமிழ், हिन्दी, తెలుగు or ಕನ್ನಡ from the selector in the header. The choice is remembered
  in the browser and sent to the backend, so the agents (diagnosis, planner replies, inspector notes) write in it too.
  `?lang=ta` (or `hi`, `te`, `kn`) in the URL opens the app in a language directly. English, Tamil and Hindi strings live
  in `frontend/src/i18n.tsx`, Telugu and Kannada in `frontend/src/locales/`. To add a language: add its dictionary and
  an entry in `LANGS` there, its code in `LANGUAGE_CODES` in `backend/aquasentinel/config.py`, and its name in
  `LANGUAGES` (`agents/service.py`) and `LANGUAGE_NAMES` (`agents/edge.py`, `agents/voice.py`). A test checks the
  backend lists agree.
- **Typing in any language**: mission requests and Ask the Lake questions go to Gemini as written.
  Ask the Lake answers in the language of the question.
- **Voice**: the microphone button beside the mission box and the Ask the Lake box. Chrome, Edge and Safari use
  the browser's speech recogniser in the selected language. Other browsers record a short clip that Gemini
  transcribes (`POST /api/transcribe`, needs the key). The microphone works only on https or localhost.
- **Still English**: the PDF report (the PDF library cannot shape Indic scripts), the fish-health model's
  advice on the Zone health page (it comes from `../Aquaculture_Model`; the farmer view rewords it in the chosen language),
  tool-call details and backend error messages.
  A stored diagnosis stays in the language it was written in; use "Diagnose again" after switching.
- **Phones and tablets**: one column with a bottom tab bar on phones, two columns from 1024 px. To open it on a
  device on the same Wi-Fi: `HOST=0.0.0.0 ./run.sh` (trusted networks only; there is no login).

The Tamil, Hindi, Telugu and Kannada interface text was machine-written. Have a native speaker review it before public use.

## What is where

| Path | Purpose |
|---|---|
| `backend/aquasentinel/main.py` | FastAPI routes and the `/ws/live` WebSocket |
| `backend/aquasentinel/hub.py` | The Survey → Detect → Re-plan → Diagnose loop |
| `backend/aquasentinel/simulator.py` | Lake, pollution scenarios, boat, plume-tracing controller |
| `backend/aquasentinel/anomaly.py` | Robust z-score detector with CPCB limit checks |
| `backend/aquasentinel/zone_health.py` | Calls the fish-health model in `../Aquaculture_Model` |
| `backend/aquasentinel/agents/` | ADK agents (`service.py`) and their tools (`tools.py`) |
| `backend/aquasentinel/reports.py` | PDF report |
| `backend/aquasentinel/cloud.py` | Optional Firestore + Cloud Storage persistence (findings, frames, PDFs) |
| `backend/scripts/run_benchmarks.py` | Records a benchmark run against the simulator's hidden truth |
| `backend/data/lake.geojson` | Lake outline, inlets, outfalls, dock (demo outline; replace with a real one) |
| `backend/data/cpcb_criteria.json` | CPCB Designated Best Use classes used for grounding |
| `frontend/src/` | React dashboard (Vite, TypeScript, Tailwind, Leaflet) |

## Views

- **Officer** (default): Live mission, Zone health, Ask the Lake, Reports & alerts, Impact.
- **Farmer** (header switch, `#farmer`, or `?view=farmer`): one zone on one phone screen. Status from the fish-health model, what happened, up to three
  things to do now, a Listen button (the browser's own speech, shown only when it has a voice for the language) and Talk.
  Gemini words the brief (`GET /api/farmer`); without Gemini the page shows the model's own advice.
- **Impact**: response times measured in this run (detection to first alert, to source estimate, to diagnosis; `GET /api/impact`), readings per hour
  against an assumed 20 manual samples a day, and a money calculator. Measured figures, assumptions and the scenario are labelled as such.
  The demo boat runs faster than the real hull, so the lab comparison multiplies the measured time by the speed setting. Benchmarks sit below.

The look follows `/DESIGN.md` at the workspace root; its tokens are mapped to CSS variables in `frontend/src/index.css`.

## Agents

Built with Google's Agent Development Kit. These use `GEMINI_MODEL` from `.env`.

| Agent | Job | Can call |
|---|---|---|
| Planner | Request → waypoint route; decides how to react to an anomaly | lake map, transect builder, `push_waypoints`, `start_plume_trace` |
| Visual inspector | Camera frame → bloom, foam, oil sheen, waste, outfall | image only |
| Diagnostician | Sensors + image + CPCB + zone health → probable cause with evidence | stats, readings, baseline, CPCB, zone health |
| Reporter | Ask the Lake answers, report narrative, alerts in English, Tamil, Hindi, Telugu and Kannada, and the farmer brief | stats, period comparison, anomalies, diagnoses, CPCB, zone health |

Two optional features use their own model on the same key:

| Feature | Model | What it does |
|---|---|---|
| First alert (`agents/edge.py`) | `GEMMA_MODEL` | Two sentences for the people who use the water, written the moment an anomaly opens (about 2 to 5 s), before tracing and diagnosis. Plain prompt, no tools, so the same prompt can run on the boat. Today the call goes to the Gemini API; on-boat inference is not built. Without the setting, a fixed rule writes the alert and the dashboard says so. |
| Live voice (`agents/voice.py`) | `GEMINI_LIVE_MODEL` | The Talk button in Ask the Lake and the farmer view: a spoken conversation over the Gemini Live API (`/ws/voice`), answered through the Reporter's read-only tools. Needs https or localhost for the microphone. Without the setting, the button is hidden. |

Safeguards: routes are rejected unless every waypoint and leg is on navigable water; data tools are
read-only with fixed query shapes; the simulator's hidden ground truth is never returned by a tool;
automatic diagnoses have a 45 s cooldown.

## The fish-health model

`zone_health.py` imports `predict_latest()` from `../Aquaculture_Model/app/main.py` unchanged and
treats each of the six lake zones as one pond. Inputs: boat temperature and pH, TDS as
0.64 × conductivity, and a turbidity sensor (the one addition to the boat's kit).

Limits worth knowing before a demo:
- The model was trained on simulated pond data and has no dissolved-oxygen or nitrate input. It
  reacts to industrial discharge and algal blooms; sewage and farm runoff mostly leave it at Healthy.
- It needs hours of sustained change. Start a scenario with "Discharge began 6 h ago" (or more) to see it react.
- In the simulator, each zone's 24 h history comes from a virtual fixed station at the zone's most
  exposed point, because one moving boat cannot supply 24 h at every point.

## Connecting the real boat

Set `DATA_SOURCE=boat` in `.env` (and `INGEST_API_KEY`), then have the boat:

```
POST /api/ingest          {"lat":..,"lon":..,"ph":..,"do":..,"temp":..,"ec":..,"nitrate":..,"turbidity":..}
POST /api/camera/frame    multipart JPEG
GET  /api/boat/waypoints  current route to follow
```
with header `X-API-Key`. Plume tracing by gradient runs only in the simulator's onboard controller;
for the real boat the Planner pushes waypoints, and the autopilot must implement the trace itself.

## Deploying

One container serves both API and dashboard. To build it on Cloud Build and deploy it to Cloud Run
(from the workspace root; needs the gcloud CLI, logged in, and a project with billing):

```bash
./deploy.sh <gcp-project-id> [region]     # region defaults to asia-south1 (Mumbai)
```

It reads `GEMINI_API_KEY`, `GEMINI_MODEL` and `APP_PASSWORD` from `.env`. `APP_PASSWORD` puts a shared
login (username `APP_USERNAME`, default `aquasentinel`) in front of the dashboard, API and WebSocket; the
boat endpoints keep their own `X-API-Key` check when `INGEST_API_KEY` is set. The service scales to
zero when idle, so data resets on the next start; `MIN_INSTANCES=1 ./deploy.sh ...` keeps it running.

To build the image locally instead:

```bash
docker build -f Aquaculture_Webapp/Dockerfile -t aquasentinel .
```

Deploy to Cloud Run with a single instance (`--max-instances 1`): live state and SQLite are in
process memory and on local disk. Firebase Hosting can serve `frontend/dist` instead, built with
`VITE_BACKEND_URL=<Cloud Run URL>` and with `ALLOWED_ORIGINS` set on the backend; Hosting rewrites
do not carry WebSockets, so the dashboard connects to Cloud Run directly.

`deploy.sh` turns on Firestore and a Cloud Storage bucket: findings (anomalies, diagnoses, missions, reports,
alerts) are copied to Firestore and restored when a new container starts, and camera frames and PDFs go to the
bucket. Raw readings and the simulator's live state still start fresh. `VERTEX=1 ./deploy.sh ...` runs the ADK agents
on Vertex AI with the service account.

Ask the Lake can ground general questions (regulations, fish care) with Google Search through a separate
`web_researcher` agent, with the source links Google returns. It needs Search quota on the key; without it the
answer comes from the lake data alone and says so. `GROUNDING=false` turns it off.

Not built yet from the deck's architecture: Pub/Sub, BigQuery, Firebase Auth, and
sending alerts by FCM or SMS. There are no user accounts: one shared password (`APP_PASSWORD`) guards a public deployment, and
`run.sh` binds to localhost because the gate is off when no password is set.

## What is simulated

Readings, camera frames and scenario signatures come from the simulator and are labelled as such in
the dashboard and in every PDF. The Benchmarks page measures the pipeline against the simulator's
hidden sources; those are not field-trial results.
