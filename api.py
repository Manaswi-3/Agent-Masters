"""
FastAPI REST layer for PEA Agent.
Endpoints:
  POST /api/run          — trigger agent manually
  GET  /api/metadata     — last run metadata
  GET  /api/config       — server config (test_mode flag, safe for frontend)
  GET  /api/extension-pending
  GET  /api/bench-forecast
  GET  /api/email-log
  GET  /api/health
"""

import os
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from agents.pea_agent import PEAAgent

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger("api")

app = FastAPI(
    title="PEA Agent API",
    description="Project Extension Agent — ITC Infotech Hackathon 2026",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Read TEST_MODE config from environment ────────────────────────────────────
def _get_test_mode_config() -> dict:
    """Read TEST_MODE settings from environment. Never exposes SMTP password."""
    return {
        "test_mode":       os.getenv("TEST_MODE", "false").lower() == "true",
        "test_email":      os.getenv("TEST_EMAIL", ""),
        "max_test_emails": int(os.getenv("MAX_TEST_EMAILS", "3")),
    }

# ── Shared agent factory ──────────────────────────────────────────────────────
def _make_agent() -> PEAAgent:
    """
    Instantiate PEAAgent with config from environment variables.
    TEST_MODE settings are injected here so the agent dispatches safely.
    """
    tm = _get_test_mode_config()
    return PEAAgent(
        ris_csv_path     = os.getenv("RIS_CSV_PATH", "data/ris_data.xlsx"),
        so_csv_path      = os.getenv("SO_CSV_PATH",  "data/so_data.xlsx"),
        smtp_host        = os.getenv("SMTP_HOST",     "smtp.gmail.com"),
        smtp_port        = int(os.getenv("SMTP_PORT", "587")),
        smtp_user        = os.getenv("SMTP_USER",     ""),
        smtp_password    = os.getenv("SMTP_PASSWORD", ""),
        smtp_use_tls     = os.getenv("SMTP_USE_TLS",  "true").lower() == "true",
        sender_email     = os.getenv("SENDER_EMAIL",  ""),
        # TEST MODE
        test_mode        = tm["test_mode"],
        test_email       = tm["test_email"],
        max_test_emails  = tm["max_test_emails"],
    )

_last_result: dict = {}

# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "agent": "PEA", "version": "1.0.0"}


@app.get("/api/config")
def get_config():
    """
    Returns safe, non-sensitive server config for the frontend.
    Only exposes test_mode flag and test_email — NEVER the SMTP password.
    """
    tm = _get_test_mode_config()
    return {
        "test_mode":   tm["test_mode"],
        "test_email":  tm["test_email"],   # shown in UI badge, not sensitive
    }


@app.post("/api/run")
def run_agent():
    """Manually trigger the PEA agent pipeline."""
    global _last_result
    tm = _get_test_mode_config()
    if tm["test_mode"]:
        logger.warning(
            "[API] Agent run triggered in TEST MODE — emails capped at %d → %s",
            tm["max_test_emails"], tm["test_email"],
        )
    try:
        agent = _make_agent()
        result = agent.run()
        _last_result = result
        return {"success": True, "metadata": result["metadata"]}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"Data file not found: {e}")
    except Exception as e:
        logger.error("Agent run failed: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/metadata")
def get_metadata():
    if not _last_result:
        return {"message": "No run executed yet."}
    return _last_result.get("metadata", {})


@app.get("/api/extension-pending")
def get_extension_pending():
    if not _last_result:
        return []
    return _last_result.get("extension_pending", [])


@app.get("/api/bench-forecast")
def get_bench_forecast():
    if not _last_result:
        return []
    return _last_result.get("bench_forecast", [])


@app.get("/api/email-log")
def get_email_log():
    if not _last_result:
        return []
    return _last_result.get("email_log", [])