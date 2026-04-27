from __future__ import annotations

from typing import Dict, Any

from app.agents.schemas import (
    IntentOutput,
    ComparisonOutput,
)
from app.agents.state import (
    cache_fda_result,
    get_cached_fda_result,
)
from app.agents.state import DocPalState
from app.core.llm import (
    intent_llm,
    response_llm,
)
from app.core.prompts import (
    INTENT_PROMPT,
    QA_PROMPT,
    COMPARE_PROMPT,
    RESPONSE_PROMPT,
    INVALID_REQUEST_MESSAGE,
    NO_DATA_FOUND_MESSAGE,
    COMPARE_RESPONSE_PROMPT,
)
from app.services.openfda import fetch_fda_label


# =============================================================================
# HELPERS
# =============================================================================

def _latest_user_message(state: DocPalState) -> str:
    messages = state.get("messages", [])
    if not messages:
        return ""
    return messages[-1].get("content", "")


def _ensure_cache(state: DocPalState) -> Dict[str, dict]:
    if "fda_cache" not in state or state["fda_cache"] is None:
        state["fda_cache"] = {}
    return state["fda_cache"]


def _safe_get_fda(state: DocPalState, drug_name: str) -> dict:
    """
    Session-aware FDA fetch with persistent caching.
    """
    cached = get_cached_fda_result(state, drug_name)

    if cached:
        return cached

    result = fetch_fda_label(drug_name)

    if "error" not in result:
        cache_fda_result(state, drug_name, result)

    return result


def _extract_sections(label_data: dict) -> Dict[str, Any]:
    """
    Works with normalized openFDA structure.
    """
    return label_data.get("sections", {})


# =============================================================================
# NODE: CLASSIFY INTENT
# =============================================================================

def classify_intent_node(state: DocPalState) -> DocPalState:
    user_message = _latest_user_message(state)
    current_drug = state.get("current_drug")

    chain = INTENT_PROMPT | intent_llm.with_structured_output(IntentOutput)

    result = chain.invoke(
        {
            "user_message": user_message,
            "current_drug": current_drug,
        }
    )

    state["intent"] = result.intent
    state["current_question"] = user_message

    if result.drug_name:
        state["current_drug"] = result.drug_name.lower()

    if result.intent == "compare":
        state["comparison_pair"] = {
            "drug_a": result.compare_drug_a.lower() if result.compare_drug_a else "",
            "drug_b": result.compare_drug_b.lower() if result.compare_drug_b else "",
        }

    if result.intent == "invalid":
        state["response"] = result.reason or INVALID_REQUEST_MESSAGE
    
    if result.intent == "invalid" and current_drug:
        lowered = user_message.lower()

        followup_markers = [
            "it",
            "this drug",
            "that medication",
            "can i take",
            "side effects",
            "during pregnancy",
            "with alcohol",
        ]

        if any(marker in lowered for marker in followup_markers):
            state["intent"] = "follow_up"

    return state


# =============================================================================
# NODE: QA
# =============================================================================

def qa_node(state: DocPalState) -> DocPalState:
    drug_name = state.get("current_drug")

    if not drug_name:
        state["response"] = INVALID_REQUEST_MESSAGE
        return state

    fda_data = _safe_get_fda(state, drug_name)

    if "error" in fda_data:
        state["response"] = NO_DATA_FOUND_MESSAGE
        return state

    state["current_drug"] = drug_name

    sections = _extract_sections(fda_data)

    prompt = QA_PROMPT.format(
        drug_name=drug_name,
        fda_data=sections,
        question=state.get("current_question", ""),
    )

    draft = response_llm.invoke(prompt)

    state["response"] = getattr(draft, "content", str(draft))

    return state


# =============================================================================
# NODE: FOLLOW-UP
# =============================================================================

def follow_up_node(state: DocPalState) -> DocPalState:
    drug_name = state.get("current_drug")

    if not drug_name:
        state["response"] = INVALID_REQUEST_MESSAGE
        return state

    cached = get_cached_fda_result(state, drug_name)

    if not cached:
        cached = _safe_get_fda(state, drug_name)

    if "error" in cached:
        state["response"] = NO_DATA_FOUND_MESSAGE
        return state

    sections = _extract_sections(cached)

    prompt = QA_PROMPT.format(
        drug_name=drug_name,
        fda_data=sections,
        question=state.get("current_question", ""),
    )

    draft = response_llm.invoke(prompt)

    state["response"] = getattr(draft, "content", str(draft))

    return state


# =============================================================================
# NODE: COMPARE
# =============================================================================

def compare_node(state: DocPalState) -> DocPalState:
    pair = state.get("comparison_pair")

    if not pair:
        state["response"] = INVALID_REQUEST_MESSAGE
        return state

    drug_a = pair["drug_a"]
    drug_b = pair["drug_b"]

    data_a = _safe_get_fda(state, drug_a)
    data_b = _safe_get_fda(state, drug_b)

    if "error" in data_a or "error" in data_b:
        state["response"] = NO_DATA_FOUND_MESSAGE
        return state

    sections_a = _extract_sections(data_a)
    sections_b = _extract_sections(data_b)

    # First pass → structured evidence extraction
    evidence_prompt = COMPARE_PROMPT.format(
        drug_a=drug_a,
        drug_a_data=sections_a,
        drug_b=drug_b,
        drug_b_data=sections_b,
        question=state.get("current_question", ""),
    )

    evidence_result = response_llm.invoke(evidence_prompt)
    evidence_text = getattr(evidence_result, "content", str(evidence_result))

    # Second pass → markdown table formatting
    formatting_prompt = COMPARE_RESPONSE_PROMPT.format(
        drug_a=drug_a.title(),
        drug_b=drug_b.title(),
    )

    final_result = response_llm.invoke(
        f"{formatting_prompt}\n\nComparison Evidence:\n{evidence_text}"
    )

    final_markdown = getattr(final_result, "content", str(final_result))

    structured = ComparisonOutput(
        drug_a=drug_a,
        drug_b=drug_b,
        summary=final_markdown,
        differences=[],
        similarities=[],
    )

    state["response"] = structured.summary
    return state
# =============================================================================
# NODE: FINAL RESPONSE
# =============================================================================

def response_node(state: DocPalState) -> DocPalState:
    """
    Final response pass.
    Skip reformatting for compare intent to preserve markdown tables.
    """
    if not state.get("response"):
        state["response"] = INVALID_REQUEST_MESSAGE
        return state

    if state.get("intent") == "compare":
        return state

    prompt = RESPONSE_PROMPT.format(
        intent=state.get("intent"),
        context={
            "current_drug": state.get("current_drug"),
            "comparison_pair": state.get("comparison_pair"),
        },
        draft_response=state["response"],
    )

    final = response_llm.invoke(prompt)

    state["response"] = getattr(final, "content", str(final))

    return state