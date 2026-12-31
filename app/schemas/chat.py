"""Request schema for direct chat."""
from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    """Prompt accepted by ``POST /chat``."""

    prompt: str = Field(min_length=1, max_length=4000)

    @field_validator("prompt")
    @classmethod
    def prompt_must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only prompts while preserving submitted text."""
        if not value.strip():
            raise ValueError("Prompt must contain non-whitespace characters.")
        return value


class ChatResponse(BaseModel):
    """Generated response returned by ``POST /chat``."""

    response: str


class HealthResponse(BaseModel):
    """Basic API health payload returned by ``GET /health``."""

    status: str
    model: str
