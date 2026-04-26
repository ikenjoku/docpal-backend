from __future__ import annotations

from typing import Literal

from langgraph.graph import StateGraph, END
from app.core.observability import trace_event

from app.agents.state import DocPalState
from app.agents.nodes import (
    classify_intent_node,
    qa_node,
    follow_up_node,
    compare_node,
    response_node,
)

# =============================================================================
# ROUTING LOGIC
# =============================================================================

def route_after_classification(
    state: DocPalState,
) -> Literal["qa", "follow_up", "compare", "invalid"]:
    """
    Conditional router after classify_intent_node.

    Reads structured intent from graph state
    and determines next workflow branch.
    """
    intent = state.get("intent", "invalid")

    if intent == "qa":
        return "qa"

    if intent == "follow_up":
        return "follow_up"

    if intent == "compare":
        return "compare"

    return "invalid"


# =============================================================================
# GRAPH FACTORY
# =============================================================================

def build_docpal_graph():
    """
    Build and compile the DocPal LangGraph workflow.

    Workflow:
        START
          ↓
        classify_intent
          ├── qa → qa_node → response_node → END
          ├── follow_up → follow_up_node → response_node → END
          ├── compare → compare_node → response_node → END
          └── invalid → END
    """

    workflow = StateGraph(DocPalState)

    # -------------------------------------------------------------------------
    # Register Nodes
    # -------------------------------------------------------------------------
    workflow.add_node("classify_intent", classify_intent_node)
    workflow.add_node("qa_node", qa_node)
    workflow.add_node("follow_up_node", follow_up_node)
    workflow.add_node("compare_node", compare_node)
    workflow.add_node("response_node", response_node)

    # -------------------------------------------------------------------------
    # Entry Point
    # -------------------------------------------------------------------------
    workflow.set_entry_point("classify_intent")

    # -------------------------------------------------------------------------
    # Conditional Branching
    # -------------------------------------------------------------------------
    workflow.add_conditional_edges(
        "classify_intent",
        route_after_classification,
        {
            "qa": "qa_node",
            "follow_up": "follow_up_node",
            "compare": "compare_node",
            "invalid": END,
        },
    )

    # -------------------------------------------------------------------------
    # Common Response Flow
    # -------------------------------------------------------------------------
    workflow.add_edge("qa_node", "response_node")
    workflow.add_edge("follow_up_node", "response_node")
    workflow.add_edge("compare_node", "response_node")

    workflow.add_edge("response_node", END)

    # -------------------------------------------------------------------------
    # Compile
    # -------------------------------------------------------------------------
    return workflow.compile()


# =============================================================================
# SINGLETON GRAPH INSTANCE
# =============================================================================

docpal_graph = build_docpal_graph()


# =============================================================================
# EXECUTION HELPER
# =============================================================================

def run_docpal_graph(state: DocPalState) -> DocPalState:
    """
    Invoke DocPal graph with observability hooks.
    """
    trace_event(
        "graph_execution_started",
        {
            "question": state.get("current_question"),
        },
    )

    result = docpal_graph.invoke(state)

    trace_event(
        "graph_execution_completed",
        {
            "intent": result.get("intent"),
        },
    )

    return result