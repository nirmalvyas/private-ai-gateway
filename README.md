# Private AI Gateway

A FastAPI service for local chat, PII redaction, document extraction, semantic search, and retrieval-augmented answers. Generation and embeddings use Ollama running on the same machine; document vectors are stored in a local persistent ChromaDB database.

## How it works

- **Generation model:** `gemma3:1b`, served by local Ollama.
- **Embedding model:** `all-minilm`, also served by local Ollama.
- **Hardware target:** These model choices were selected for a machine with 8 GB of RAM. They are the project's current lightweight defaults; actual performance and available memory depend on the rest of the system and what else is running.
- **Vector store:** ChromaDB at `./data/chroma`, relative to the directory from which Uvicorn is started.
- **Authentication:** protected API routes require an `X-API-Key` header. `/health` is public.

The Ollama models are not downloaded by this application. Each user must install Ollama and pull both models locally before using chat, indexing, search, or ask routes. Document data and embeddings stay in the local ChromaDB directory.

## Requirements

- Python 3.10 or newer
- [Ollama](https://ollama.com/download) installed and running locally
- The generation and embedding models pulled into Ollama:

```shell
ollama pull gemma3:1b
ollama pull all-minilm
```

Ollama normally serves its API at `http://localhost:11434`. The current application uses that local address directly.

## Run locally

Clone the repository and enter its root directory (the directory containing this README and `requirements.txt`). Create and activate a virtual environment, then install the pinned dependencies.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS or Linux

```shell
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create a local `.env` file from the example and replace the placeholder with a private random key. Do not commit `.env` or share the key.

```shell
cp .env.example .env
```

On Windows PowerShell, use `Copy-Item .env.example .env` instead. Then start the API from the repository root:

```shell
python -m uvicorn app.main:app --reload
```

The API docs are available at `http://127.0.0.1:8000/docs`. Start Ollama before calling endpoints that use a model. The first request may take longer while Ollama loads a model.

## Configuration

| Setting | Default | Purpose |
|---|---|---|
| `GATEWAY_API_KEY` | unset | Shared API key required by protected routes |
| Ollama generation URL | `http://localhost:11434/api/generate` | Text generation endpoint |
| Ollama embedding URL | `http://localhost:11434/api/embed` | Embedding endpoint |
| Generation model | `gemma3:1b` | Chat and RAG responses |
| Embedding model | `all-minilm` | Document and query embeddings |
| ChromaDB path | `./data/chroma` | Persistent local vector data |
| ChromaDB collection | `private_documents` | Collection used for document chunks |

The models and service URLs are currently application defaults, not `.env` overrides. Run Uvicorn from the repository root so the relative ChromaDB path resolves consistently.

## API overview

All routes except `GET /health` require the `X-API-Key` header.

| Method and path | Description |
|---|---|
| `GET /health` | Returns basic service status and generation model name |
| `POST /chat` | Sends a prompt to the local generation model |
| `POST /pii/redact` | Redacts supported email, Aadhaar-like, PAN-like, and Indian mobile patterns |
| `POST /documents/extract` | Extracts and redacts a `.txt`, `.pdf`, or `.docx` upload, then returns text and chunks |
| `POST /documents/index` | Embeds and stores submitted text in ChromaDB |
| `POST /search` | Returns the nearest stored chunks for a question |
| `POST /ask` | Retrieves chunks and asks the local generation model to answer from them |

Example request (replace the key and prompt):

```shell
curl -X POST http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: replace-with-your-key' \
  -d '{"prompt":"Hello"}'
```

`/documents/extract` and `/documents/index` remain separate operations. The index endpoint accepts text and does not itself extract uploaded files. Both `/documents/index` and `/documents/ingest` redact supported PII before generating embeddings or storing chunks. `/documents/ingest` accepts a file upload and returns a redaction summary.

## Data and privacy

ChromaDB files are local application data and are ignored by Git. Back up `data/chroma` if you need to preserve indexed documents. Removing that directory deletes the local index. Uploaded files are processed in memory by the API; extracted or indexed content is stored locally in ChromaDB after the applicable route's processing.

PII detection is regex-based and only covers the patterns listed above. It is not a guarantee that all sensitive information is detected or removed. Review redacted output before relying on it for sensitive material.

## Project layout

```text
app/
  api/             FastAPI routes and shared authentication dependency
  core/            Configuration, security, and logging
  database/        ChromaDB setup and document repository
  schemas/         Pydantic request and response models
  services/        Extraction, PII, embeddings, retrieval, chat, and RAG logic
  utils/           Shared utilities such as text chunking
tests/             Automated tests for document ingestion and privacy handling
```

The ASGI application is `app.main:app`. A top-level `main.py` compatibility import is also retained.
