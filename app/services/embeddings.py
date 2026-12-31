"""Ollama embedding client used by indexing and retrieval."""

import requests
from fastapi import HTTPException

from app.core.config import EMBEDDING_MODEL, OLLAMA_EMBED_URL


def embed(inputs):
    """Embed one string or a list of strings with the configured Ollama model."""
    try:
        response = requests.post(OLLAMA_EMBED_URL, json={"model": EMBEDDING_MODEL, "input": inputs}, timeout=120)
        response.raise_for_status()
        return response.json()["embeddings"]
    except requests.RequestException:
        raise HTTPException(status_code=502, detail="Could not connect to the local Ollama embedding model.")
