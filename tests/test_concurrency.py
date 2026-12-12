import uuid
from concurrent.futures import ThreadPoolExecutor

from app.limiter import check_fixed_window


def test_fixed_window_allows_exactly_limit_under_concurrency():
    tenant_id = uuid.uuid4().int % 10**9
    limit = 10

    def call(_):
        allowed, _count, _ttl = check_fixed_window(tenant_id, limit, 30)
        return allowed

    with ThreadPoolExecutor(max_workers=50) as pool:
        results = list(pool.map(call, range(100)))

    assert sum(results) == limit
