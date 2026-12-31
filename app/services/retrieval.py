"""Semantic retrieval helpers shared by search and RAG."""

from app.services.embeddings import embed


def retrieve(question: str, top_k: int, repository):
    """Embed a question and return its nearest repository chunks."""
    return repository.query(embed(question)[0], top_k)
