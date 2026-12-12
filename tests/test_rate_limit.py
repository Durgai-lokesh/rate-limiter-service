import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_ping_is_rate_limited():
    name = f"test-{uuid.uuid4().hex[:8]}"
    key = client.post("/tenants", json={"name": name}).json()["api_key"]
    headers = {"X-API-Key": key}

    statuses = [client.get("/ping", headers=headers).status_code for _ in range(12)]

    assert statuses[:10] == [200] * 10
    assert statuses[10:] == [429, 429]

    blocked = client.get("/ping", headers=headers)
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1
    assert blocked.headers["X-RateLimit-Remaining"] == "0"