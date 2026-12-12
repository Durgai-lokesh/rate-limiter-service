import uuid

import redis
from fastapi.testclient import TestClient

from app import ratelimit
from app.main import app

client = TestClient(app)


def _new_key():
    name = f"test-{uuid.uuid4().hex[:8]}"
    return client.post("/tenants", json={"name": name}).json()["api_key"]


def _redis_down(*args, **kwargs):
    raise redis.exceptions.ConnectionError("simulated outage")


def test_fail_open_when_redis_is_down(monkeypatch):
    key = _new_key()
    monkeypatch.setattr(ratelimit, "check_fixed_window", _redis_down)
    monkeypatch.setenv("RATE_LIMIT_FAIL_MODE", "open")
    assert client.get("/ping", headers={"X-API-Key": key}).status_code == 200


def test_fail_closed_when_redis_is_down(monkeypatch):
    key = _new_key()
    monkeypatch.setattr(ratelimit, "check_fixed_window", _redis_down)
    monkeypatch.setenv("RATE_LIMIT_FAIL_MODE", "closed")
    assert client.get("/ping", headers={"X-API-Key": key}).status_code == 503