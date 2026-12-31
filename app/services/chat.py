"""Ollama text generation client."""

import requests
from fastapi import HTTPException

from app.core.config import MODEL, OLLAMA_URL


def generate(prompt: str, timeout=120):
    """Generate one non-streaming response from the configured local model."""
    try:
        response = requests.post(OLLAMA_URL, json={"model": MODEL, "prompt": prompt, "stream": False}, timeout=timeout)
        response.raise_for_status()
        return response.json()["response"]
    except requests.RequestException:
        raise HTTPException(status_code=502, detail="Could not get a response from the local Ollama service.")
