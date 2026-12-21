"""Settings read from Aquaculture_Webapp/.env (see .env.example)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
REPORTS_DIR = DATA_DIR / "reports"

load_dotenv(PROJECT_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip()
# Vertex AI: on Google Cloud the ADK agents can run on Vertex with the service account instead of an API key.
# Needs GOOGLE_CLOUD_PROJECT (and GOOGLE_CLOUD_LOCATION, default us-central1). Gemma and Live keep using the API key.
USE_VERTEX = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").strip().lower() in ("1", "true", "yes")
GOOGLE_CLOUD_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
GOOGLE_CLOUD_LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1").strip()
# A Vertex AI API key ("express mode", starts with AQ.) instead of the service account. Billed to that key's project.
VERTEX_API_KEY = os.getenv("VERTEX_API_KEY", "").strip()
VERTEX_READY = USE_VERTEX and bool(VERTEX_API_KEY or GOOGLE_CLOUD_PROJECT)
GEMINI_READY = bool((GEMINI_API_KEY or VERTEX_READY) and GEMINI_MODEL)
GEMINI_BACKEND = "vertex" if VERTEX_READY else "gemini_api"
# Grounding with Google Search for general questions in Ask the Lake. Needs search quota on the key (paid tier).
GROUNDING = os.getenv("GROUNDING", "true").strip().lower() not in ("0", "false", "no")
# Optional second and third models on the same key. Empty = that feature is off.
GEMMA_MODEL = os.getenv("GEMMA_MODEL", "").strip()               # small model that writes the first alert
GEMMA_READY = bool(GEMINI_API_KEY and GEMMA_MODEL)
GEMINI_LIVE_MODEL = os.getenv("GEMINI_LIVE_MODEL", "").strip()   # Live API model for spoken conversation
LIVE_READY = bool(GEMINI_API_KEY and GEMINI_LIVE_MODEL)

# Azure OpenAI instead of Google: LLM_PROVIDER=azure runs every agent (and the first alert) on one Azure chat
# deployment through LiteLLM. Gemini Live voice and Google Search grounding are Google-only, so they turn off.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "").strip()
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "").strip()
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21").strip()
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "").strip()
USE_AZURE = LLM_PROVIDER == "azure" and bool(AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_DEPLOYMENT)
if USE_AZURE:
    GEMINI_MODEL = AZURE_OPENAI_DEPLOYMENT      # the name the dashboard shows
    GEMINI_READY = True
    GEMINI_BACKEND = "azure_openai"
    GROUNDING = False
    GEMMA_MODEL = AZURE_OPENAI_DEPLOYMENT
    GEMMA_READY = True
    LIVE_READY = False

DATA_SOURCE = os.getenv("DATA_SOURCE", "simulator").strip().lower()      # simulator | boat
INGEST_API_KEY = os.getenv("INGEST_API_KEY", "").strip()
REPLAN_MODE = os.getenv("REPLAN_MODE", "gemini").strip().lower()         # gemini | onboard
# Web origins allowed to call the API from another host (comma-separated). Empty = same origin only.
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
# Shared login for a public deployment (HTTP Basic auth). Empty password = no login (local use).
APP_USERNAME = os.getenv("APP_USERNAME", "aquasentinel").strip()
APP_PASSWORD = os.getenv("APP_PASSWORD", "").strip()

_model_dir = Path(os.getenv("MODEL_DIR", "../Aquaculture_Model"))
MODEL_DIR = _model_dir if _model_dir.is_absolute() else (PROJECT_DIR / _model_dir).resolve()

DB_PATH = Path(os.getenv("DB_PATH", DATA_DIR / "aquasentinel.db"))
# Optional Google Cloud persistence (cloud.py): findings in Firestore, frames and PDFs in Cloud Storage
FIRESTORE_ENABLED = os.getenv("FIRESTORE_ENABLED", "").strip().lower() in ("1", "true", "yes")
FIRESTORE_DATABASE = os.getenv("FIRESTORE_DATABASE", "(default)").strip()
GCS_BUCKET = os.getenv("GCS_BUCKET", "").strip()
LAKE_FILE = Path(os.getenv("LAKE_FILE", DATA_DIR / "lake.geojson"))
POND_TZ = os.getenv("POND_TIMEZONE", "Asia/Kolkata")

# Languages the dashboard and the agents support: English, Tamil, Hindi, Telugu, Kannada.
# Names for the models are in agents/service.py (LANGUAGES), agents/edge.py and agents/voice.py.
LANGUAGE_CODES = ("en", "ta", "hi", "te", "kn")

# The six parameters the boat reports. `turbidity` is the sensor added for the fish-health model.
PARAMS = ["ph", "do", "temp", "ec", "nitrate", "turbidity"]
PARAM_META = {
    "ph": {"label": "pH", "unit": "", "digits": 2},
    "do": {"label": "Dissolved oxygen", "unit": "mg/L", "digits": 2},
    "temp": {"label": "Temperature", "unit": "°C", "digits": 1},
    "ec": {"label": "Conductivity", "unit": "µS/cm", "digits": 0},
    "nitrate": {"label": "Nitrate", "unit": "mg/L", "digits": 1},
    "turbidity": {"label": "Turbidity", "unit": "NTU", "digits": 1},
}
TDS_PER_EC = 0.64        # TDS (ppm) ~ 0.64 x conductivity (µS/cm), the usual freshwater approximation
