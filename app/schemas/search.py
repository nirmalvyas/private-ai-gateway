"""Request schema for nearest-chunk document search."""
from pydantic import BaseModel, Field, field_validator


class SearchRequest(BaseModel):
    """Question and result limit accepted by ``POST /search``."""
    question: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=10)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only search questions."""
        if not value.strip():
            raise ValueError("Question must contain non-whitespace characters.")
        return value


class SearchMatch(BaseModel):
    """One retrieved chunk and its similarity distance."""

    text: str
    document_id: str | None = None
    chunk_index: int | None = None
    distance: float


class SearchResponse(BaseModel):
    """Nearest document chunks returned by ``POST /search``."""

    question: str
    matches: list[SearchMatch]
