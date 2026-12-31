"""Semantic document search endpoint."""

from fastapi import APIRouter, Depends, Request

from app.api.dependencies.auth import verify_api_key
from app.schemas.search import SearchRequest, SearchResponse
from app.services.retrieval import retrieve

router = APIRouter()


@router.post(
    "/search",
    response_model=SearchResponse,
    dependencies=[Depends(verify_api_key)],
)
def search_documents(request: SearchRequest, http_request: Request):
    """Return the nearest indexed chunks for a question."""
    repository = http_request.app.state.documents
    results = retrieve(request.question, request.top_k, repository)
    matches = []
    for i, document in enumerate(results["documents"][0]):
        metadata = results["metadatas"][0][i] or {}
        matches.append(
            {
                "text": document,
                "document_id": metadata.get("document_id"),
                "chunk_index": metadata.get("chunk_index"),
                "distance": results["distances"][0][i],
            }
        )
    return {"question": request.question, "matches": matches}
