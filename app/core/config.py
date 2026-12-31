"""Central defaults and environment-backed settings for the gateway."""

import os

from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_EMBED_URL = "http://localhost:11434/api/embed"
MODEL = "gemma3:1b"
API_KEY = os.getenv("GATEWAY_API_KEY")
MAX_FILE_SIZE = 10 * 1024 * 1024
EMBEDDING_MODEL = "all-minilm"
CHROMA_PATH = "./data/chroma"
CHROMA_COLLECTION = "private_documents"
CHROMA_METADATA = {"hnsw:space": "cosine"}
