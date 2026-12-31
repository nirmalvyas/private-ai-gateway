"""Question answering endpoint backed by retrieved document chunks."""

from fastapi import APIRouter, Depends, Request

from app.api.dependencies.auth import verify_api_key
from app.schemas.ask import AskRequest, AskResponse
from app.services.rag import answer

router = APIRouter()


@router.post(
    "/ask",
    response_model=AskResponse,
    dependencies=[Depends(verify_api_key)],
)
def ask_documents(request: AskRequest, http_request: Request):
    """Return a generated answer and metadata for retrieved sources."""
    repository = http_request.app.state.documents
    return answer(request.question, request.top_k, repository)
