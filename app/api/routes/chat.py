"""Authenticated direct chat route."""

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import verify_api_key
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat import generate

router = APIRouter()


@router.post(
    "/chat",
    response_model=ChatResponse,
    dependencies=[Depends(verify_api_key)],
)
def chat(request: ChatRequest):
    """Generate a response for the submitted prompt."""
    return {"response": generate(request.prompt)}
