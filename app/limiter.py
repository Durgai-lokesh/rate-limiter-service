from app.redis_client import redis_client

_FIXED_WINDOW = redis_client.register_script("""
local count = redis.call('INCR', KEYS[1])
if count == 1 then
  redis.call('EXPIRE', KEYS[1], tonumber(ARGV[2]))
end
local ttl = redis.call('TTL', KEYS[1])
local allowed = 0
if count <= tonumber(ARGV[1]) then
  allowed = 1
end
return {allowed, count, ttl}
""")


def check_fixed_window(tenant_id: int, limit: int, window_seconds: int):
    key = f"rl:fw:{tenant_id}"
    allowed, count, ttl = _FIXED_WINDOW(keys=[key], args=[limit, window_seconds])
    return bool(allowed), count, ttl