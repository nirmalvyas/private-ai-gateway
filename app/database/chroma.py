"""Construction helpers for the persistent ChromaDB client and collection."""

import chromadb

from app.core.config import CHROMA_COLLECTION, CHROMA_METADATA, CHROMA_PATH


def create_chroma_client():
    """Open the persistent ChromaDB store at the configured path."""
    return chromadb.PersistentClient(path=CHROMA_PATH)


def get_collection(client):
    """Get or create the gateway's existing document collection."""
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        metadata=CHROMA_METADATA,
    )
