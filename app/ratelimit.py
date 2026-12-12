import logging
import math
import os

from fastapi import Depends, HTTPException, Response
from redis.exceptions import RedisError

from app import models
from app.auth import get_current_tenant
from app.limiter import check_fixed_window, check_token_bucket

WINDOW_SECONDS = 60
logger = logging.getLogger(__name__)


def enforce_rate_limit(
    response: Response,
    tenant: models.Tenant = Depends(get_current_tenant),
) -> models.Tenant:
    limit = tenant.limit.capacity
    algorithm = os.getenv("RATE_LIMIT_ALGORITHM", "fixed_window")

    try:
        if algorithm == "token_bucket":
            allowed, tokens, retry_ms = check_token_bucket(
                tenant.id, limit, tenant.limit.refill_per_sec
            )
            remaining = int(tokens)
            retry_after = max(1, math.ceil(retry_ms / 1000))
        else:
            allowed, count, ttl = check_fixed_window(tenant.id, limit, WINDOW_SECONDS)
            remaining = max(0, limit - count)
            retry_after = max(ttl, 1)
    except RedisError:
        mode = os.getenv("RATE_LIMIT_FAIL_MODE", "open")
        logger.error("Rate limiter unavailable (Redis error); failing %s", mode)
        if mode == "closed":
            raise HTTPException(status_code=503, detail="Rate limiter unavailable")
        return tenant

    headers = {
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(remaining),
    }
    if not allowed:
        headers["Retry-After"] = str(retry_after)
        raise HTTPException(status_code=429, detail="Rate limit exceeded", headers=headers)

    for name, value in headers.items():
        response.headers[name] = value
    return tenant
