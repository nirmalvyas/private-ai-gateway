"""Unauthenticated service health route."""

from fastapi import APIRouter

from app.core.config import MODEL
from app.schemas.chat import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health():
    """Return the API's basic status and configured generation model."""
    return {"status": "ok", "model": MODEL}
