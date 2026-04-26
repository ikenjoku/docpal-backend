from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

# -----------------------------------------------------------------------------
# OPTIONAL .env LOADING
# -----------------------------------------------------------------------------

try:
    from dotenv import load_dotenv

    BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
    ENV_PATH = BASE_DIR / ".env"

    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH)

except ImportError:
    pass


# -----------------------------------------------------------------------------
# LOGGING CONFIGURATION
# -----------------------------------------------------------------------------

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"


def configure_logging() -> None:
    """
    Configure application-wide logging.
    Safe to call multiple times.
    """
    root_logger = logging.getLogger()

    if root_logger.handlers:
        return

    logging.basicConfig(
        level=LOG_LEVEL,
        format=LOG_FORMAT,
    )


def get_logger(name: str) -> logging.Logger:
    """
    Standard logger factory.
    """
    configure_logging()
    return logging.getLogger(name)


logger = get_logger("docpal")


# -----------------------------------------------------------------------------
# LANGSMITH CONFIGURATION
# -----------------------------------------------------------------------------

LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY")
LANGCHAIN_TRACING_V2 = os.getenv("LANGCHAIN_TRACING_V2", "true")
LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "DocPal")


def configure_langsmith() -> bool:
    """
    Configure LangSmith tracing if API key is available.

    Returns:
        bool: True if tracing enabled, False otherwise
    """
    if not LANGSMITH_API_KEY:
        logger.warning("LANGSMITH_API_KEY not found — tracing disabled.")
        return False

    os.environ["LANGSMITH_API_KEY"] = LANGSMITH_API_KEY
    os.environ["LANGCHAIN_TRACING_V2"] = LANGCHAIN_TRACING_V2
    os.environ["LANGCHAIN_PROJECT"] = LANGCHAIN_PROJECT

    logger.info("LangSmith tracing enabled.")
    return True


# -----------------------------------------------------------------------------
# TRACE HELPERS
# -----------------------------------------------------------------------------

def trace_event(
    event_name: str,
    details: Optional[dict] = None,
) -> None:
    """
    Lightweight structured event logging.
    Useful alongside LangSmith traces.
    """
    payload = details or {}
    logger.info(f"[TRACE] {event_name} | {payload}")


def trace_error(
    event_name: str,
    error: Exception,
    details: Optional[dict] = None,
) -> None:
    """
    Structured error logging.
    """
    payload = details or {}
    logger.error(
        f"[ERROR] {event_name} | {payload} | {type(error).__name__}: {str(error)}"
    )


# -----------------------------------------------------------------------------
# STARTUP INITIALIZATION
# -----------------------------------------------------------------------------

def initialize_observability() -> None:
    """
    One-call setup for logging + LangSmith.
    Call this during FastAPI startup.
    """
    configure_logging()
    configure_langsmith()
    logger.info("Observability initialized.")