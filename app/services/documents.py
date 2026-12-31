"""Document format extraction and indexing orchestration."""

import logging
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from docx import Document
from fastapi import HTTPException, UploadFile
from pypdf import PdfReader

from app.core.config import MAX_FILE_SIZE
from app.services.embeddings import embed
from app.services.pii import redact_text
from app.utils.chunking import chunk_text

logger = logging.getLogger(__name__)
UPLOAD_READ_CHUNK_SIZE = 64 * 1024


async def read_upload_limited(upload: UploadFile) -> bytes:
    """Read an upload incrementally and reject it once it exceeds the limit.

    At most one byte beyond the configured limit is read to distinguish an
    exactly-at-limit upload from an oversized one.
    """
    content = bytearray()
    while True:
        remaining = MAX_FILE_SIZE - len(content)
        read_size = min(UPLOAD_READ_CHUNK_SIZE, remaining + 1)
        chunk = await upload.read(read_size)
        if not chunk:
            return bytes(content)
        if len(chunk) > remaining:
            raise HTTPException(status_code=413, detail="File exceeds the 10 MB limit.")
        content.extend(chunk)

def extract_content(content: bytes, extension: str) -> str:
    """Extract text from a supported file's bytes using its extension."""
    try:
        if extension == ".txt":
            return content.decode("utf-8-sig")
        if extension == ".pdf":
            reader = PdfReader(BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        document = Document(BytesIO(content))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    except Exception:
        raise HTTPException(status_code=400, detail="Could not extract text from this file.")


def extract_upload(filename: str, content: bytes):
    """Validate, extract, redact, and chunk an uploaded document in memory."""
    extension = Path(filename or "").suffix.lower()
    if extension not in {".txt", ".pdf", ".docx"}:
        raise HTTPException(status_code=415, detail="Unsupported file type. Upload a .txt, .pdf, or .docx file.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds the 10 MB limit.")
    text = extract_content(content, extension)
    redacted, counts = _redact_safely(text)
    chunks = chunk_text(redacted)
    return extension, redacted, counts, chunks


def index_text(text: str, repository):
    """Redact, chunk, embed, and persist caller-supplied text."""
    redacted_text, counts = _redact_safely(text)
    chunks = chunk_text(redacted_text)
    if not chunks:
        raise HTTPException(status_code=400, detail="No text to index.")
    embeddings = _embed_safely(chunks)
    _validate_embedding_count(embeddings, chunks)
    metadata = _make_metadata("text-input", ".txt", counts)
    document_id = _persist_safely(repository, chunks, embeddings, metadata)
    return document_id, chunks


def ingest_document(filename: str, content: bytes, repository):
    """Extract, redact, embed, and store an uploaded document safely.

    The raw extracted text is never passed to the embedding client or repository.
    """
    extension, _redacted_text, counts, chunks = extract_upload(filename, content)
    if not chunks:
        raise HTTPException(status_code=400, detail="No text to index.")

    embeddings = _embed_safely(chunks)
    _validate_embedding_count(embeddings, chunks)

    # User-provided names can contain PII; persist only a generic file label.
    safe_filename = f"document{extension}"
    metadata = _make_metadata(safe_filename, extension, counts)
    document_id = _persist_safely(repository, chunks, embeddings, metadata)
    return document_id, safe_filename, extension, chunks, counts


def _redact_safely(text: str) -> tuple[str, dict[str, int]]:
    """Redact text or return a generic failure without exposing input data."""
    operation_id = uuid4().hex
    try:
        return redact_text(text, "[REDACTED_{category}]")
    except Exception as error:
        logger.error(
            "PII redaction failed (operation_id=%s, error_type=%s)",
            operation_id,
            type(error).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail="Could not safely process document text.",
        ) from None


def _embed_safely(chunks: list[str]) -> list:
    """Call the embedding service without exposing provider errors to callers."""
    operation_id = uuid4().hex
    try:
        return embed(chunks)
    except HTTPException:
        raise
    except Exception as error:
        logger.error(
            "Document embedding failed (operation_id=%s, error_type=%s)",
            operation_id,
            type(error).__name__,
        )
        raise HTTPException(
            status_code=502,
            detail="Could not generate document embeddings.",
        ) from None


def _validate_embedding_count(embeddings: list, chunks: list[str]) -> None:
    """Reject incomplete embedding responses before any persistence occurs."""
    if len(embeddings) != len(chunks):
        raise HTTPException(
            status_code=502,
            detail="Embedding count did not match chunk count.",
        )


def _persist_safely(repository, chunks: list[str], embeddings: list, metadata: dict):
    """Persist redacted chunks and translate storage errors to a safe response."""
    operation_id = uuid4().hex
    try:
        return repository.add_chunks(
            chunks,
            embeddings,
            document_metadata=metadata,
        )
    except Exception as error:
        logger.error(
            "Document persistence failed (operation_id=%s, error_type=%s)",
            operation_id,
            type(error).__name__,
        )
        raise HTTPException(
            status_code=503,
            detail="Could not store document chunks.",
        ) from None


def _make_metadata(filename: str, file_type: str, counts: dict[str, int]) -> dict:
    """Build Chroma-compatible scalar metadata without storing source text."""
    metadata = {
        "filename": filename,
        "file_type": file_type,
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "pii_detection_total": sum(counts.values()),
    }
    metadata.update(
        {f"pii_{category}_count": count for category, count in counts.items()}
    )
    return metadata
