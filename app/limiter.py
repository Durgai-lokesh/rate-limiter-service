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

_TOKEN_BUCKET = redis_client.register_script("""
-- A. inputs and the clock
local capacity = tonumber(ARGV[1])
local rate = tonumber(ARGV[2])
local t = redis.call('TIME')
local now_ms = t[1] * 1000 + math.floor(t[2] / 1000)

-- B. read the stored bucket (first request: start full)
local data = redis.call('HMGET', KEYS[1], 'tokens', 'ts')
local tokens = tonumber(data[1])
local ts = tonumber(data[2])
if tokens == nil then
  tokens = capacity
  ts = now_ms
end

-- C. refill for elapsed time (never above capacity), then spend one token
local elapsed = math.max(0, now_ms - ts)
tokens = math.min(capacity, tokens + elapsed * rate / 1000)
local allowed = 0
if tokens >= 1 then
  tokens = tokens - 1
  allowed = 1
end

-- D. save state, let idle buckets expire, report how long to wait
redis.call('HSET', KEYS[1], 'tokens', tokens, 'ts', now_ms)
redis.call('PEXPIRE', KEYS[1], math.ceil(capacity / rate * 1000) * 2)
local retry_ms = 0
if allowed == 0 then
  retry_ms = math.ceil((1 - tokens) / rate * 1000)
end
return {allowed, tostring(tokens), retry_ms}
""")


def check_token_bucket(tenant_id: int, capacity: int, refill_per_sec: float):
    key = f"rl:tb:{tenant_id}"
    allowed, tokens, retry_ms = _TOKEN_BUCKET(keys=[key], args=[capacity, refill_per_sec])
    return bool(allowed), float(tokens), int(retry_ms)
