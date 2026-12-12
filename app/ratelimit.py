from fastapi import Depends, HTTPException, Response

from app import models
from app.auth import get_current_tenant
from app.limiter import check_fixed_window

WINDOW_SECONDS = 60


def enforce_rate_limit(
    response: Response,
    tenant: models.Tenant = Depends(get_current_tenant),
) -> models.Tenant:
    limit = tenant.limit.capacity
    allowed, count, ttl = check_fixed_window(tenant.id, limit, WINDOW_SECONDS)

    headers = {
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(max(0, limit - count)),
    }
    if not allowed:
        headers["Retry-After"] = str(max(ttl, 1))
        raise HTTPException(status_code=429, detail="Rate limit exceeded", headers=headers)

    for name, value in headers.items():
        response.headers[name] = value
    return tenant