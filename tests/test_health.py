def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "SpeakMate AI Backend"
    assert data["health"] == "/api/health"


def test_health_check_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database_connected"] is True
    assert "version" in data
    assert "timestamp" in data
    assert "gemini_configured" in data
