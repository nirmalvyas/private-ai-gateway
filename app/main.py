"""FastAPI application assembly and resource lifecycle management."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import ask, chat, documents, health, pii, search
from app.core.logging import configure_logging
from app.database.chroma import create_chroma_client, get_collection
from app.database.repositories.documents import DocumentRepository


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Initialize shared storage once before serving requests."""
    configure_logging()
    client = create_chroma_client()
    application.state.chroma_client = client
    application.state.documents = DocumentRepository(get_collection(client))
    yield


app = FastAPI(title="Private AI Gateway", version="0.1.0", lifespan=lifespan)
# Keep route modules independent of this module to avoid circular imports.
for module in (health, chat, documents, pii, search, ask):
    app.include_router(module.router)
