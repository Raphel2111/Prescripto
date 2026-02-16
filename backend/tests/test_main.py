from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "online", "service": "PrescriptoAI Enterprise", "environment": "Docker Production"}

def test_auth_rejection():
    # Attempt to access protected route without token
    response = client.get("/api/recommendations")
    assert response.status_code == 401
