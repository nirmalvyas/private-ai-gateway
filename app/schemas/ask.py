"""Request schema for document-grounded question answering."""
from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    """Question and retrieval limit accepted by ``POST /ask``."""
    question: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=10)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only questions before retrieval."""
        if not value.strip():
            raise ValueError("Question must contain non-whitespace characters.")
        return value


class AnswerSource(BaseModel):
    """Metadata for a retrieved chunk supplied to the answer model."""

    source: int
    document_id: str | None = None
    chunk_index: int | None = None
    distance: float


class AskResponse(BaseModel):
    """Generated answer and retrieved sources returned by ``POST /ask``."""

    answer: str
    sources: list[AnswerSource]
