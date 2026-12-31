"""Request schema for PII redaction."""
from pydantic import BaseModel, Field, field_validator


class PIIRequest(BaseModel):
    """Text accepted by ``POST /pii/redact``."""
    text: str = Field(min_length=1, max_length=100_000)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        """Reject text that contains no non-whitespace characters."""
        if not value.strip():
            raise ValueError("Text must contain non-whitespace characters.")
        return value


class PIIRedactResponse(BaseModel):
    """Redacted text and detection totals returned by the PII route."""

    redacted_text: str
    detections_by_category: dict[str, int]
    total_detections: int
