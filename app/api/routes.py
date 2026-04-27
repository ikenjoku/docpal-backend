from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from uuid import uuid4
from app.core.session_store import session_store
from app.agents.state import append_message
from app.core.observability import trace_event, trace_error
from app.agents.schemas import ChatRequest, ChatResponse
from app.agents.state import create_initial_state
from app.agents.graph import run_docpal_graph


router = APIRouter(tags=["DocPal"])


# =============================================================================
# HEALTHCHECK
# =============================================================================

@router.get("/health")
async def health_check() -> dict:
    """
    Health endpoint for monitoring / AWS App Runner readiness.
    """
    return {
        "status": "ok",
        "service": "docpal-backend",
        "version": "1.0.0",
    }


# =============================================================================
# ROOT
# =============================================================================

@router.get("/")
async def root() -> dict:
    """
    Root endpoint.
    """
    return {
        "message": "DocPal API is running",
        "docs": "/docs",
    }


# =============================================================================
# CHAT ENDPOINT
# =============================================================================

@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    """
    Main conversational endpoint for DocPal.

    Receives user message, initializes graph state,
    runs LangGraph workflow, and returns AI response.
    """
    try:
        # Initialize workflow state
        state = create_initial_state(payload.message)

        # Execute graph
        trace_event(
            "chat_request_received",
            {
                "session_id": payload.session_id,
                "message": payload.message,
            },
        )
        # -------------------------------------------------------------
        # Load existing session OR create new one
        # -------------------------------------------------------------
        session_id = payload.session_id

        if session_id and session_store.exists(session_id):
            state = session_store.get_session(session_id)

            append_message(state, "user", payload.message)
            state["current_question"] = payload.message

        else:
            state = create_initial_state(payload.message)
            session_id = session_id or str(uuid4())

        result = run_docpal_graph(state)
        # -------------------------------------------------------------
        # Persist updated session
        # -------------------------------------------------------------
        session_store.update_session(session_id, result)

        # -------------------------------------------------------------
        # Build response
        # -------------------------------------------------------------
        response_text = result.get("response") or "No response generated."

        trace_event(
            "chat_request_completed",
            {
                "intent": result.get("intent"),
                "current_drug": result.get("current_drug"),
            },
        )
        # Extract generated response
        response_text = result.get("response") or "No response generated."

        return ChatResponse(
            success=True,
            response=response_text,
            session_id=session_id,
            metadata={
                "intent": result.get("intent"),
                "current_drug": result.get("current_drug"),
                "comparison_pair": result.get("comparison_pair"),
                "errors": result.get("errors", []),
                "cache_size": len(result.get("fda_cache", {})),
            },
        )

    except Exception as exc:
        trace_error(
            "chat_request_failed",
            exc,
            {"session_id": payload.session_id},
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Workflow execution failed: {str(exc)}",
        )