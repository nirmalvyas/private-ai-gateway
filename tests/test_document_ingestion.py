"""Privacy-focused tests for extraction and document indexing services."""

import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.services.documents import index_text, ingest_document


class FakeDocumentRepository:
    """Capture repository inputs without opening the real ChromaDB store."""

    def __init__(self):
        self.chunks = None
        self.metadata = None

    def add_chunks(self, chunks, embeddings, document_id=None, document_metadata=None):
        self.chunks = list(chunks)
        self.metadata = document_metadata or {}
        return document_id or "test-document-id"


class DocumentIngestionTests(unittest.TestCase):
    """Verify redaction is applied before embedding and persistence."""

    def setUp(self):
        self.repository = FakeDocumentRepository()

    @patch("app.services.documents.embed")
    def test_ingest_redacts_pii_before_embedding_and_storage(self, embed_mock):
        raw_pii = "Contact alice@example.com or use PAN ABCDE1234F."
        embed_mock.side_effect = lambda chunks: [[0.1, 0.2] for _ in chunks]

        document_id, safe_filename, file_type, chunks, counts = ingest_document(
            "alice@example.com.txt",
            raw_pii.encode("utf-8"),
            self.repository,
        )

        embedding_input = "\n".join(embed_mock.call_args.args[0])
        stored_text = "\n".join(self.repository.chunks)
        self.assertEqual(document_id, "test-document-id")
        self.assertEqual(safe_filename, "document.txt")
        self.assertEqual(file_type, ".txt")
        self.assertGreater(counts["email"], 0)
        self.assertGreater(counts["pan_like"], 0)
        self.assertNotIn("alice@example.com", embedding_input)
        self.assertNotIn("ABCDE1234F", embedding_input)
        self.assertNotIn("alice@example.com", stored_text)
        self.assertNotIn("ABCDE1234F", stored_text)
        self.assertIn("[REDACTED_EMAIL]", stored_text)
        self.assertEqual(self.repository.metadata["filename"], "document.txt")
        self.assertNotIn("alice@example.com", str(self.repository.metadata))
        self.assertEqual(self.repository.metadata["file_type"], ".txt")
        self.assertEqual(self.repository.metadata["pii_detection_total"], 2)
        self.assertEqual(len(chunks), len(self.repository.chunks))

    @patch("app.services.documents.embed")
    def test_index_endpoint_service_redacts_before_embedding_and_storage(self, embed_mock):
        raw_pii = "Email: bob@example.org"
        embed_mock.side_effect = lambda chunks: [[0.3, 0.4] for _ in chunks]

        document_id, chunks = index_text(raw_pii, self.repository)

        embedding_input = "\n".join(embed_mock.call_args.args[0])
        stored_text = "\n".join(self.repository.chunks)
        self.assertEqual(document_id, "test-document-id")
        self.assertNotIn("bob@example.org", embedding_input)
        self.assertNotIn("bob@example.org", stored_text)
        self.assertIn("[REDACTED_EMAIL]", stored_text)
        self.assertEqual(self.repository.metadata["pii_email_count"], 1)

    @patch("app.services.documents.embed")
    def test_index_does_not_persist_when_embedding_count_is_invalid(self, embed_mock):
        embed_mock.return_value = []

        with self.assertRaises(HTTPException) as error:
            index_text("Reach me at carol@example.net", self.repository)

        self.assertEqual(error.exception.status_code, 502)
        self.assertIsNone(self.repository.chunks)

    def test_ingest_rejects_unsupported_file_before_processing(self):
        with self.assertRaises(HTTPException) as error:
            ingest_document("document.exe", b"content", self.repository)

        self.assertEqual(error.exception.status_code, 415)
        self.assertIsNone(self.repository.chunks)

    def test_ingest_rejects_oversized_upload(self):
        with patch("app.services.documents.MAX_FILE_SIZE", 4):
            with self.assertRaises(HTTPException) as error:
                ingest_document("document.txt", b"12345", self.repository)

        self.assertEqual(error.exception.status_code, 413)
        self.assertIsNone(self.repository.chunks)

    @patch("app.services.documents.embed")
    def test_ingest_rejects_document_with_no_extractable_text(self, embed_mock):
        with self.assertRaises(HTTPException) as error:
            ingest_document("empty.txt", b"   \n", self.repository)

        self.assertEqual(error.exception.status_code, 400)
        embed_mock.assert_not_called()
        self.assertIsNone(self.repository.chunks)

    @patch("app.services.documents.embed")
    def test_pii_detector_failure_does_not_embed_or_persist(self, embed_mock):
        with patch("app.services.documents.redact_text", side_effect=RuntimeError("failed")):
            with self.assertLogs("app.services.documents", level="ERROR") as logs:
                with self.assertRaises(HTTPException) as error:
                    ingest_document(
                        "private-name@example.invalid.txt",
                        b"synthetic text",
                        self.repository,
                    )

        self.assertEqual(error.exception.status_code, 500)
        self.assertNotIn("private-name@example.invalid", error.exception.detail)
        self.assertNotIn("private-name@example.invalid", " ".join(logs.output))
        self.assertIn("operation_id=", " ".join(logs.output))
        embed_mock.assert_not_called()
        self.assertIsNone(self.repository.chunks)

    @patch("app.services.documents.embed")
    def test_embedding_failure_does_not_persist(self, embed_mock):
        embed_mock.side_effect = HTTPException(status_code=502, detail="embedding failed")

        with self.assertRaises(HTTPException):
            ingest_document("document.txt", b"synthetic text", self.repository)

        self.assertIsNone(self.repository.chunks)

    @patch("app.services.documents.embed")
    def test_persistence_failure_is_not_reported_as_success(self, embed_mock):
        embed_mock.return_value = [[0.1, 0.2]]
        self.repository.add_chunks = unittest.mock.Mock(side_effect=RuntimeError("storage failed"))

        with self.assertLogs("app.services.documents", level="ERROR") as logs:
            with self.assertRaises(HTTPException) as error:
                ingest_document("document.txt", b"synthetic text", self.repository)

        self.assertEqual(error.exception.status_code, 503)
        self.assertNotIn("storage failed", error.exception.detail)
        self.assertIn("operation_id=", " ".join(logs.output))


class FakeUpload:
    """Small async upload stand-in that records how much data is read."""

    def __init__(self, content: bytes):
        self.content = content
        self.offset = 0
        self.read_sizes = []

    async def read(self, size: int) -> bytes:
        self.read_sizes.append(size)
        chunk = self.content[self.offset : self.offset + size]
        self.offset += len(chunk)
        return chunk


class UploadReadTests(unittest.IsolatedAsyncioTestCase):
    """Verify upload limits are enforced during streaming reads."""

    async def test_oversized_upload_stops_after_one_byte_over_limit(self):
        from app.services.documents import read_upload_limited

        upload = FakeUpload(b"x" * 100)
        with (
            patch("app.services.documents.MAX_FILE_SIZE", 10),
            patch("app.services.documents.UPLOAD_READ_CHUNK_SIZE", 4),
        ):
            with self.assertRaises(HTTPException) as error:
                await read_upload_limited(upload)

        self.assertEqual(error.exception.status_code, 413)
        self.assertEqual(upload.offset, 11)
        self.assertEqual(upload.read_sizes, [4, 4, 3])

    async def test_upload_at_limit_is_accepted(self):
        from app.services.documents import read_upload_limited

        upload = FakeUpload(b"x" * 10)
        with (
            patch("app.services.documents.MAX_FILE_SIZE", 10),
            patch("app.services.documents.UPLOAD_READ_CHUNK_SIZE", 4),
        ):
            content = await read_upload_limited(upload)

        self.assertEqual(content, b"x" * 10)
        self.assertEqual(upload.offset, 10)


if __name__ == "__main__":
    unittest.main()
