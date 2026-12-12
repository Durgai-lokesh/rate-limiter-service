# Multi-tenant Rate Limiting Service

A FastAPI service that authenticates tenants by API key and enforces per-tenant
rate limits using Redis and Lua scripts, with PostgreSQL for configuration.

## Architecture

```
Client --X-API-Key--> FastAPI
                       |-- auth:    SHA-256(key) -> PostgreSQL (tenants, api_keys, limits)
                       |-- limiter: Lua script   -> Redis (counters / token buckets)
                       '-- response: 200, 429 (+ Retry-After), or 503 if fail-closed
```

## Features

- API-key authentication; only a SHA-256 hash of each key is stored
- Per-tenant limits stored in PostgreSQL (`capacity`, `refill_per_sec`)
- Two algorithms, both atomic via Redis Lua: **fixed window** and **token bucket**
- `429 Too Many Requests` with `Retry-After`, plus `X-RateLimit-Limit` and `X-RateLimit-Remaining`
- Configurable behaviour when Redis is down (fail open or fail closed)

## Run it

```
docker compose up -d
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Create a tenant with `POST /tenants`, then call
`GET /ping` with the returned key in the `X-API-Key` header.

Run the tests (needs Docker, PostgreSQL and Redis running):

```
pytest
```

## Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | /health | none | Liveness check |
| POST | /tenants | none (see limitations) | Create a tenant; returns its API key once |
| GET | /ping | API key + rate limit | Example protected route |

## Configuration

| Variable | Values | Default |
|---|---|---|
| `RATE_LIMIT_ALGORITHM` | `fixed_window`, `token_bucket` | `fixed_window` |
| `RATE_LIMIT_FAIL_MODE` | `open`, `closed` | `open` |

## Design decisions

- **Hashed API keys.** A database leak exposes no usable keys. SHA-256 is acceptable
  because the keys are long and random; passwords would need bcrypt or argon2.
- **Lua scripts for atomicity.** Checking and updating a counter in separate Redis
  calls is a race. `demos/naive_vs_lua.py` fires 200 calls from 50 threads at a limit
  of 10: in one run the naive GET/SET version allowed **49** and the Lua script
  allowed exactly **10** (the naive number varies per run).
- **Redis `TIME` in the token bucket**, so API servers with different clocks cannot
  skew the refill calculation.
- **Fail open by default.** A limiter outage should not take down the service. Verified
  by stopping the Redis container: requests kept returning 200 and the error was logged.
  Use `closed` for security-critical paths. Redis calls have 0.5 s timeouts.
- **Atomic tenant creation.** The tenant, its key and its limit row are committed together;
  a unique constraint turns duplicate names into a 409.

## Known limitations

- `POST /tenants` is unauthenticated; add an admin key before deploying.
- Database credentials are hard-coded for local development.
- `create_all` only creates missing tables; schema changes need Alembic migrations.
- Tests use the real PostgreSQL and Redis and leave test tenants behind.
- Fixed window allows a burst across a window boundary; the token bucket avoids this.

## Roadmap

- [x] Postgres: tenants, hashed API keys, limits
- [x] API key auth
- [x] Fixed window (Redis + Lua)
- [x] Concurrency test
- [x] Token bucket (Redis + Lua)
- [x] 429 + Retry-After + rate-limit headers
- [x] Docker Compose (Redis + Postgres)
- [ ] Sliding window
- [ ] Locust benchmarks and results
- [ ] Adaptive limit rule (optional)
