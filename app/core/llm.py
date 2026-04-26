from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict

from pathlib import Path
import os

try:
    from dotenv import load_dotenv

    BASE_DIR = Path(__file__).resolve().parents[2]   # backend/
    ENV_PATH = BASE_DIR / ".env"

    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH)

except ImportError:
    pass

from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from app.services.openfda import fetch_fda_label
from app.agents.schemas import FDAFetchResult


# -----------------------------------------------------------------------------
# ENVIRONMENT SETUP
# -----------------------------------------------------------------------------

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
DEFAULT_TIMEOUT = int(os.getenv("OPENAI_TIMEOUT", "60"))
DEFAULT_MAX_RETRIES = int(os.getenv("OPENAI_MAX_RETRIES", "2"))

if not OPENAI_API_KEY:
    raise RuntimeError(
        "OPENAI_API_KEY is not set. Please export it in your environment."
    )


# -----------------------------------------------------------------------------
# TOOLING
# -----------------------------------------------------------------------------

@tool
def fda_lookup_tool(drug_name: str) -> Dict[str, Any]:
    """
    Retrieve FDA drug label data for a given medication.
    """
    result = fetch_fda_label(drug_name)

    if "error" in result:
        return FDAFetchResult(
            drug_name=drug_name,
            found=False,
            label_data={},
            error=result["error"],
        ).model_dump()

    return FDAFetchResult(
        drug_name=drug_name,
        found=True,
        label_data=result,
        error=None,
    ).model_dump()


# -----------------------------------------------------------------------------
# BASE MODEL FACTORY
# -----------------------------------------------------------------------------

def _build_chat_model(
    *,
    temperature: float = 0.0,
    model: str = DEFAULT_MODEL,
) -> ChatOpenAI:
    return ChatOpenAI(
        api_key=OPENAI_API_KEY,
        model=model,
        temperature=temperature,
        timeout=DEFAULT_TIMEOUT,
        max_retries=DEFAULT_MAX_RETRIES,
    )


# -----------------------------------------------------------------------------
# MODEL INSTANCES
# -----------------------------------------------------------------------------

@lru_cache(maxsize=1)
def get_intent_llm() -> ChatOpenAI:
    return _build_chat_model(temperature=0.0)


@lru_cache(maxsize=1)
def get_qa_llm() -> ChatOpenAI:
    return _build_chat_model(temperature=0.2)


@lru_cache(maxsize=1)
def get_compare_llm() -> ChatOpenAI:
    return _build_chat_model(temperature=0.2)


@lru_cache(maxsize=1)
def get_response_llm() -> ChatOpenAI:
    return _build_chat_model(temperature=0.3)


# -----------------------------------------------------------------------------
# TOOL-BOUND MODELS
# -----------------------------------------------------------------------------

@lru_cache(maxsize=1)
def get_qa_llm_with_tools() -> ChatOpenAI:
    return get_qa_llm().bind_tools([fda_lookup_tool])


@lru_cache(maxsize=1)
def get_compare_llm_with_tools() -> ChatOpenAI:
    return get_compare_llm().bind_tools([fda_lookup_tool])


# -----------------------------------------------------------------------------
# EXPORTS
# -----------------------------------------------------------------------------

intent_llm = get_intent_llm()
qa_llm = get_qa_llm()
compare_llm = get_compare_llm()
response_llm = get_response_llm()

qa_llm_tools = get_qa_llm_with_tools()
compare_llm_tools = get_compare_llm_with_tools()