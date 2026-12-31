"""Request schemas for document operations."""
from pydantic import BaseModel, Field, field_validator


class IndexRequest(BaseModel):
    """Text accepted by ``POST /documents/index``."""
    text: str = Field(min_length=1, max_length=100_000)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        """Reject empty or whitespace-only content before indexing."""
        if not value.strip():
            raise ValueError("Text must contain non-whitespace characters.")
        return value


class DocumentExtractResponse(BaseModel):
    """Extracted, redacted document text and its chunks."""

    file_type: str
    characters_returned: int
    redacted_text: str
    detections_by_category: dict[str, int]
    total_detections: int
    chunk_count: int
    chunks: list[str]


class DocumentIndexResponse(BaseModel):
    """Indexing result for a document's chunks."""

    document_id: str
    chunk_count: int
    status: str


class DocumentIngestResponse(BaseModel):
    """Result and redaction summary returned after document ingestion."""

    document_id: str
    filename: str
    file_type: str
    chunk_count: int
    status: str
    detections_by_category: dict[str, int]
    total_detections: int
