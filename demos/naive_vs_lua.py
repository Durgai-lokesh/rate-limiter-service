import uuid
from concurrent.futures import ThreadPoolExecutor

from app.limiter import check_fixed_window
from app.redis_client import redis_client

LIMIT = 10
CALLS = 200
WORKERS = 50


def naive_check(key, limit, window):
    count = redis_client.get(key)
    count = int(count) if count else 0
    if count >= limit:
        return False
    redis_client.set(key, count + 1, ex=window)
    return True


def run(fn):
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return sum(pool.map(lambda _: fn(), range(CALLS)))


if __name__ == "__main__":
    naive_key = f"demo:naive:{uuid.uuid4().hex}"
    naive_allowed = run(lambda: naive_check(naive_key, LIMIT, 30))

    tenant_id = uuid.uuid4().int % 10**9
    lua_allowed = run(lambda: check_fixed_window(tenant_id, LIMIT, 30)[0])

    print(f"limit={LIMIT}  calls={CALLS}")
    print(f"naive GET/SET allowed: {naive_allowed}")
    print(f"Lua script allowed:    {lua_allowed}")