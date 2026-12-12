import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_token_bucket_mode_blocks_after_burst(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_ALGORITHM", "token_bucket")
    name = f"test-{uuid.uuid4().hex[:8]}"
    key = client.post("/tenants", json={"name": name}).json()["api_key"]
    headers = {"X-API-Key": key}

    statuses = [client.get("/ping", headers=headers).status_code for _ in range(30)]

    assert statuses[:10] == [200] * 10
    assert 429 in statuses[10:]
    assert statuses.count(200) < 20