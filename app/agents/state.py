from __future__ import annotations

from typing import TypedDict, Optional, Dict, List, Literal, Any


# =============================================================================
# DOMAIN STATE TYPES
# =============================================================================

class DrugProfileState(TypedDict, total=False):
    """
    Lightweight in-memory representation of a drug record
    stored inside the graph session.
    """

    drug_name: str
    label_data: Dict[str, Any]


class ComparisonPairState(TypedDict, total=False):
    """
    Comparison workflow state.
    """

    drug_a: str
    drug_b: str


# =============================================================================
# ROOT GRAPH STATE
# =============================================================================

class DocPalState(TypedDict, total=False):
    """
    Master LangGraph state object.

    This persists throughout a conversation/session and enables:
    - follow-up reasoning
    - cached FDA responses
    - drug comparison continuity
    """

    # -------------------------------------------------------------------------
    # Conversation history
    # -------------------------------------------------------------------------
    messages: List[Dict[str, str]]

    # -------------------------------------------------------------------------
    # Routing / classification
    # -------------------------------------------------------------------------
    intent: Literal["qa", "follow_up", "compare", "invalid"]

    # -------------------------------------------------------------------------
    # Active context
    # -------------------------------------------------------------------------
    current_drug: Optional[str]
    current_question: Optional[str]

    # -------------------------------------------------------------------------
    # Cached FDA data for session
    # Key = normalized drug name
    # -------------------------------------------------------------------------
    fda_cache: Dict[str, Dict[str, Any]]

    # -------------------------------------------------------------------------
    # Comparison state
    # -------------------------------------------------------------------------
    comparison_pair: Optional[ComparisonPairState]

    # -------------------------------------------------------------------------
    # Generated outputs
    # -------------------------------------------------------------------------
    response: Optional[str]

    # -------------------------------------------------------------------------
    # Diagnostics / metadata
    # -------------------------------------------------------------------------
    errors: List[str]
    debug: Dict[str, Any]


# =============================================================================
# STATE FACTORY
# =============================================================================

def create_initial_state(
    user_message: str,
) -> DocPalState:
    """
    Initialize clean graph state for a new session.

    Args:
        user_message: first user input

    Returns:
        Valid DocPalState
    """
    return {
        "messages": [
            {
                "role": "user",
                "content": user_message,
            }
        ],
        "intent": "invalid",
        "current_drug": None,
        "current_question": user_message,
        "fda_cache": {},
        "comparison_pair": None,
        "response": None,
        "errors": [],
        "debug": {},
    }


# =============================================================================
# STATE UTILITIES
# =============================================================================

def append_message(
    state: DocPalState,
    role: str,
    content: str,
) -> None:
    """
    Append a conversation message to state.
    """
    if "messages" not in state:
        state["messages"] = []

    state["messages"].append(
        {
            "role": role,
            "content": content,
        }
    )


def cache_fda_result(
    state: DocPalState,
    drug_name: str,
    payload: Dict[str, Any],
) -> None:
    """
    Persist FDA payload in session cache.
    """
    if "fda_cache" not in state or state["fda_cache"] is None:
        state["fda_cache"] = {}

    state["fda_cache"][drug_name.lower().strip()] = payload


def get_cached_fda_result(
    state: DocPalState,
    drug_name: str,
) -> Optional[Dict[str, Any]]:
    """
    Retrieve FDA payload from cache if available.
    """
    if not drug_name:
        return None

    cache = state.get("fda_cache", {})
    return cache.get(drug_name.lower().strip())


def add_error(
    state: DocPalState,
    error_message: str,
) -> None:
    """
    Track workflow errors.
    """
    if "errors" not in state:
        state["errors"] = []

    state["errors"].append(error_message)