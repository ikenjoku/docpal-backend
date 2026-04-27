from app.agents.nodes import (
    qa_node,
    compare_node,
    response_node,
)

class FakeChain:
    def invoke(self, payload):
        return {
            "answer": "Mocked response"
        }

class FakeLLM:
    def __ror__(self, other):
        return self

    def invoke(self, payload):
        return "Mocked LLM output"

def test_qa_node_missing_drug():
    state = {"current_drug": None}
    result = qa_node(state)

    assert "response" in result


def test_compare_node_invalid_pair():
    state = {}
    result = compare_node(state)

    assert "response" in result


def test_response_node_compare_skips_reformat():
    state = {
        "intent": "compare",
        "response": "Already formatted",
    }

    result = response_node(state)

    assert result["response"] == "Already formatted"