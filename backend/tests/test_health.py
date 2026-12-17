from fastapi.testclient import TestClient


def test_health_check_root(client: TestClient) -> None:
    """Test top-level /health endpoint returns 200 OK and expected payload."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_health_check_api_v1(client: TestClient) -> None:
    """Test versioned /api/v1/health endpoint returns 200 OK and expected payload."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
