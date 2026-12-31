"""Security checks shared by protected API routes."""

import secrets

from fastapi import HTTPException

from app.core.config import API_KEY


def validate_api_key(x_api_key: str | None) -> None:
    """Reject requests unless the configured gateway key matches the header."""
    if not API_KEY:
        raise HTTPException(status_code=500, detail="Gateway API key is not configured.")
    if not x_api_key or not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")
