import secrets

from fastapi import Header, HTTPException

from app.config import settings


def require_internal_secret(x_internal_secret: str = Header(default="")):
    if not secrets.compare_digest(x_internal_secret, settings.internal_api_secret):
        raise HTTPException(status_code=401, detail="Invalid internal secret")
