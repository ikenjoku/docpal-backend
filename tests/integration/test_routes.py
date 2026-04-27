def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_root_endpoint(client):
    response = client.get("/api/")

    assert response.status_code == 200
    assert "message" in response.json()


def test_chat_endpoint_success(client, monkeypatch):
    def mock_graph(state):
        return {
            "intent": "qa",
            "current_drug": "aspirin",
            "response": "Aspirin is used for pain relief.",
            "comparison_pair": None,
            "errors": [],
        }

    monkeypatch.setattr(
        "app.api.routes.run_docpal_graph",
        mock_graph,
    )

    payload = {
        "message": "What is aspirin?",
        "session_id": "abc123",
    }

    response = client.post("/api/chat", json=payload)

    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["response"] == "Aspirin is used for pain relief."


def test_chat_endpoint_failure(client, monkeypatch):
    def mock_graph(state):
        raise Exception("Graph crashed")

    monkeypatch.setattr(
        "app.api.routes.run_docpal_graph",
        mock_graph,
    )

    payload = {
        "message": "Trigger failure",
        "session_id": "xyz789",
    }

    response = client.post("/api/chat", json=payload)

    assert response.status_code == 500
    assert "Workflow execution failed" in response.json()["detail"]