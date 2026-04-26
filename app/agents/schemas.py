# backend/app/agents/schemas.py

from typing import Optional, Literal, List, Dict, Any
from pydantic import BaseModel, Field


# ============================================================================
# INTENT CLASSIFICATION OUTPUT
# ============================================================================

class IntentOutput(BaseModel):
    """
    Structured output from the classify_intent LLM node.

    Determines what kind of request the user made and extracts
    required metadata for downstream routing.
    """

    intent: Literal["qa", "follow_up", "compare", "invalid"] = Field(
        ...,
        description="Detected user intent"
    )

    drug_name: Optional[str] = Field(
        default=None,
        description="Drug name if intent is qa"
    )

    compare_drug_a: Optional[str] = Field(
        default=None,
        description="First drug in comparison requests"
    )

    compare_drug_b: Optional[str] = Field(
        default=None,
        description="Second drug in comparison requests"
    )

    follow_up_valid: Optional[bool] = Field(
        default=None,
        description="Whether follow-up is valid given current session context"
    )

    reason: Optional[str] = Field(
        default=None,
        description="Explanation for invalid requests or ambiguity"
    )


# ============================================================================
# FDA TOOL OUTPUT
# ============================================================================

class FDAFetchResult(BaseModel):
    """
    Structured wrapper around FDA tool responses.
    """

    drug_name: str = Field(
        ...,
        description="Normalized drug name used for lookup"
    )

    found: bool = Field(
        ...,
        description="Whether FDA data was found"
    )

    label_data: Dict[str, Any] = Field(
        default_factory=dict,
        description="Raw FDA label payload"
    )

    error: Optional[str] = Field(
        default=None,
        description="Error if retrieval failed"
    )


# ============================================================================
# RESPONSE GENERATION OUTPUT
# ============================================================================

class ResponseOutput(BaseModel):
    """
    Final response payload returned to frontend.
    """

    answer: str = Field(
        ...,
        description="Formatted user-facing response"
    )

    citations_used: Optional[List[str]] = Field(
        default=None,
        description="FDA sections used in response generation"
    )

    confidence: Literal["high", "medium", "low"] = Field(
        default="high",
        description="Confidence level based on available FDA evidence"
    )


# ============================================================================
# COMPARISON OUTPUT
# ============================================================================

class ComparisonOutput(BaseModel):
    """
    Structured comparison result for two-drug workflows.
    """

    drug_a: str = Field(..., description="First drug")
    drug_b: str = Field(..., description="Second drug")

    summary: str = Field(
        ...,
        description="High-level comparison summary"
    )

    differences: List[str] = Field(
        default_factory=list,
        description="Key differences between drugs"
    )

    similarities: List[str] = Field(
        default_factory=list,
        description="Shared characteristics"
    )

    recommendation_context: Optional[str] = Field(
        default=None,
        description="Use-case specific interpretation if requested"
    )


# ============================================================================
# INTERNAL NORMALIZED DATA MODELS
# ============================================================================

class DrugProfile(BaseModel):
    """
    Canonical in-memory representation of a drug.
    """

    drug_name: str

    brand_names: Optional[List[str]] = None
    manufacturer_names: Optional[List[str]] = None
    product_type: Optional[List[str]] = None
    route: Optional[List[str]] = None

    sections: Dict[str, List[str]] = Field(default_factory=dict)

    raw_label_data: Dict[str, Any] = Field(default_factory=dict)


class ComparisonProfile(BaseModel):
    """
    In-memory comparison object stored in graph state.
    """

    drug_a: DrugProfile
    drug_b: DrugProfile

# =============================================================================
# REQUEST
# =============================================================================

class ChatRequest(BaseModel):
    """
    Incoming request from frontend / client.
    """

    message: str = Field(
        ...,
        description="User message (drug question, follow-up, or comparison request)",
        min_length=1,
    )

    session_id: Optional[str] = Field(
        default=None,
        description="Optional session ID for tracking conversation state",
    )


# =============================================================================
# RESPONSE
# =============================================================================

class ChatResponse(BaseModel):
    """
    Final response returned to the client after LangGraph execution.
    """

    success: bool = Field(
        ...,
        description="Whether the graph executed successfully",
    )

    response: str = Field(
        ...,
        description="Final formatted answer from the response node",
    )

    session_id: Optional[str] = Field(
        default=None,
        description="Session ID for conversation continuity",
    )

    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Extra structured outputs from graph execution",
    )


# =============================================================================
# OPTIONAL: INTERNAL DEBUG / EXTENDED OUTPUT (useful for dev mode)
# =============================================================================

class DebugChatResponse(ChatResponse):
    """
    Extended response for debugging graph execution.
    """

    raw_state: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Full LangGraph state (debug only)",
    )

    trace: Optional[List[str]] = Field(
        default=None,
        description="Node execution trace",
    )