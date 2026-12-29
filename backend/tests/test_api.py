from fastapi.testclient import TestClient
from app.main import app

def test_health():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_professor_endpoint_empty_by_default():
    client = TestClient(app)
    response = client.get("/api/v1/professors")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
