"""FastAPI dependencies shared by authenticated routes."""

from fastapi import Header

from app.core.security import validate_api_key


def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Validate the caller's ``X-API-Key`` header."""
    validate_api_key(x_api_key)
