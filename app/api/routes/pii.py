"""PII redaction endpoint."""

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import verify_api_key
from app.schemas.pii import PIIRedactResponse, PIIRequest
from app.services.pii import redact_text

router = APIRouter()


@router.post(
    "/pii/redact",
    response_model=PIIRedactResponse,
    dependencies=[Depends(verify_api_key)],
)
def redact_pii(request: PIIRequest):
    """Redact supported PII patterns and report detection counts."""
    text, counts = redact_text(request.text, "[##_{category}]")
    return {
        "redacted_text": text,
        "detections_by_category": counts,
        "total_detections": sum(counts.values()),
    }
