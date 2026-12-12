import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def new_tenant_key():
    name = f"test-{uuid.uuid4().hex[:8]}"
    return client.post("/tenants", json={"name": name}).json()["api_key"]


def test_one_tenant_hitting_limit_does_not_affect_another():
    key_a = new_tenant_key()
    key_b = new_tenant_key()

    for _ in range(10):
        assert client.get("/ping", headers={"X-API-Key": key_a}).status_code == 200
    assert client.get("/ping", headers={"X-API-Key": key_a}).status_code == 429

    assert client.get("/ping", headers={"X-API-Key": key_b}).status_code == 200