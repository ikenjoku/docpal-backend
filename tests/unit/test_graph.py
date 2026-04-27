from app.agents.graph import route_after_classification


def test_route_after_classification_qa():
    state = {"intent": "qa"}
    assert route_after_classification(state) == "qa"


def test_route_after_classification_follow_up():
    state = {"intent": "follow_up"}
    assert route_after_classification(state) == "follow_up"


def test_route_after_classification_compare():
    state = {"intent": "compare"}
    assert route_after_classification(state) == "compare"


def test_route_after_classification_invalid():
    state = {"intent": "random"}
    assert route_after_classification(state) == "invalid"