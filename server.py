"""
Server entry point.
- Starts FastAPI via uvicorn
- Registers APScheduler daily cron for automatic runs
"""

import os
import logging
import uvicorn
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger("server")

from api import app, run_agent   # import app + the run function


def scheduled_run():
    """Called by APScheduler on cron schedule."""
    logger.info("Scheduled PEA run triggered by cron.")
    try:
        result = run_agent()
        logger.info("Scheduled run complete: %s", result)
    except Exception as e:
        logger.error("Scheduled run failed: %s", e)


def start_scheduler():
    scheduler = BackgroundScheduler()
    # Default: run daily at 08:00 AM; override via env vars
    cron_hour   = int(os.getenv("CRON_HOUR",   "8"))
    cron_minute = int(os.getenv("CRON_MINUTE", "0"))

    scheduler.add_job(
        scheduled_run,
        trigger=CronTrigger(hour=cron_hour, minute=cron_minute),
        id="pea_daily_run",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started — daily run at %02d:%02d", cron_hour, cron_minute)
    return scheduler


if __name__ == "__main__":
    scheduler = start_scheduler()
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    logger.info("Starting PEA Agent Server on %s:%d", host, port)
    uvicorn.run("api:app", host=host, port=port)