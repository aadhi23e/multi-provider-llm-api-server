from fastapi.testclient import TestClient

from multi_provider_api.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ok"
    assert data["application"] == "Multi-Provider LLM API Server"
    assert data["version"] == "1.0.0"
