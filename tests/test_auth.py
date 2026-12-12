import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def make_tenant():
    name = f"test-{uuid.uuid4().hex[:8]}"
    response = client.post("/tenants", json={"name": name})
    assert response.status_code == 201
    return name, response.json()["api_key"]


def test_ping_without_key_is_401():
    response = client.get("/ping")
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing API key"


def test_ping_with_wrong_key_is_401():
    response = client.get("/ping", headers={"X-API-Key": "not-a-real-key"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"


def test_ping_with_valid_key_is_200():
    name, key = make_tenant()
    response = client.get("/ping", headers={"X-API-Key": key})
    assert response.status_code == 200
    assert response.json() == {"tenant": name, "message": "pong"}


def test_duplicate_tenant_name_is_409():
    name, _ = make_tenant()
    response = client.post("/tenants", json={"name": name})
    assert response.status_code == 409