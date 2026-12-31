"""Backward-compatible ASGI entry point; app.main:app is the modular entry point."""
from app.main import app
from app.core.config import API_KEY, EMBEDDING_MODEL, MAX_FILE_SIZE, MODEL, OLLAMA_URL
from app.database.chroma import create_chroma_client, get_collection
from app.services.pii import PII_PATTERNS
from app.utils.chunking import chunk_text
from app.api.dependencies.auth import verify_api_key
from app.api.routes.ask import ask_documents
from app.api.routes.chat import chat
from app.api.routes.documents import extract_document, index_document
from app.api.routes.health import health
from app.api.routes.pii import redact_pii
from app.api.routes.search import search_documents
from app.schemas.ask import AskRequest
from app.schemas.chat import ChatRequest
from app.schemas.documents import IndexRequest
from app.schemas.pii import PIIRequest
from app.schemas.search import SearchRequest
