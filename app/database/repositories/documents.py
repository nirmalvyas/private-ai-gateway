"""Persistence operations for document chunks in the Chroma collection."""

from uuid import uuid4


class DocumentRepository:
    """Expose the collection operations used by indexing and retrieval services."""

    def __init__(self, collection):
        """Create a repository around an initialized Chroma collection."""
        self.collection = collection

    def add_chunks(
        self,
        chunks: list[str],
        embeddings: list,
        document_id: str | None = None,
        document_metadata: dict | None = None,
    ):
        """Store chunks with shared document metadata and return their document ID."""
        document_id = document_id or str(uuid4())
        ids = [f"{document_id}-{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "document_id": document_id,
                "chunk_index": index,
                **(document_metadata or {}),
            }
            for index in range(len(chunks))
        ]
        self.collection.add(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return document_id

    def query(self, embedding: list, top_k: int):
        """Return the nearest chunks with their metadata and distances."""
        return self.collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

    def count(self) -> int:
        """Return the number of stored chunks."""
        return self.collection.count()
