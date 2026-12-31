"""Document extraction and indexing endpoints."""

from fastapi import APIRouter, Depends, File, Request, UploadFile

from app.api.dependencies.auth import verify_api_key
from app.schemas.documents import (
    DocumentExtractResponse,
    DocumentIngestResponse,
    DocumentIndexResponse,
    IndexRequest,
)
from app.services.documents import (
    extract_upload,
    index_text,
    ingest_document,
    read_upload_limited,
)

router = APIRouter()


@router.post(
    "/documents/extract",
    response_model=DocumentExtractResponse,
    dependencies=[Depends(verify_api_key)],
)
async def extract_document(file: UploadFile = File(...)):
    """Extract and redact an uploaded document, returning text and chunks."""
    extension, redacted, counts, chunks = extract_upload(
        file.filename or "",
        await read_upload_limited(file),
    )
    return {
        "file_type": extension,
        "characters_returned": len(redacted),
        "redacted_text": redacted,
        "detections_by_category": counts,
        "total_detections": sum(counts.values()),
        "chunk_count": len(chunks),
        "chunks": chunks,
    }


@router.post(
    "/documents/index",
    response_model=DocumentIndexResponse,
    dependencies=[Depends(verify_api_key)],
)
def index_document(request: IndexRequest, http_request: Request):
    """Index caller-supplied text and return its generated document ID."""
    repository = http_request.app.state.documents
    document_id, chunks = index_text(request.text, repository)
    return {
        "document_id": document_id,
        "chunk_count": len(chunks),
        "status": "indexed",
    }


@router.post(
    "/documents/ingest",
    response_model=DocumentIngestResponse,
    dependencies=[Depends(verify_api_key)],
)
async def ingest_uploaded_document(
    http_request: Request,
    file: UploadFile = File(...),
):
    """Safely extract, redact, embed, and persist an uploaded document."""
    repository = http_request.app.state.documents
    filename = file.filename or "document"
    document_id, safe_filename, extension, chunks, counts = ingest_document(
        filename,
        await read_upload_limited(file),
        repository,
    )
    return {
        "document_id": document_id,
        "filename": safe_filename,
        "file_type": extension,
        "chunk_count": len(chunks),
        "status": "indexed",
        "detections_by_category": counts,
        "total_detections": sum(counts.values()),
    }
