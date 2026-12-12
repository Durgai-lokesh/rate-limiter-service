import hashlib
import secrets

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models
from app.db import Base, engine, get_db
from app.auth import get_current_tenant
from app.ratelimit import enforce_rate_limit

Base.metadata.create_all(bind=engine)

app = FastAPI()


class TenantCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/tenants", status_code=201)
def create_tenant(body: TenantCreate, db: Session = Depends(get_db)):
    raw_key = secrets.token_urlsafe(32)
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()

    tenant = models.Tenant(name=body.name)
    tenant.api_keys.append(models.ApiKey(key_hash=key_hash))
    tenant.limit = models.Limit()
    db.add(tenant)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Tenant name already exists")

    return {"tenant_id": tenant.id, "name": tenant.name, "api_key": raw_key}

@app.get("/ping")
def ping(tenant: models.Tenant = Depends(enforce_rate_limit)):
    return {"tenant": tenant.name, "message": "pong"}
