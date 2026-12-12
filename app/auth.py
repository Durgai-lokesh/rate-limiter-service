import hashlib

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.db import get_db


def get_current_tenant(
    x_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> models.Tenant:
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing API key")

    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()
    api_key = db.scalar(
        select(models.ApiKey).where(models.ApiKey.key_hash == key_hash)
    )
    if api_key is None:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return api_key.tenant