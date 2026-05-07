# Simple Multi-Agent RAG Backend

Phase 7 provides a minimal FastAPI backend scaffold with health checks,
environment-backed configuration, typed API schemas, Ollama-first model
provider setup, PDF download/page extraction, and ChromaDB vector ingestion
plus retrieval-backed chat.

## Run locally

Install dependencies:

```powershell
pip install -r requirements.txt
```

Create a local `.env` file:

```powershell
Copy-Item .env.example .env
```

Then fill in:

- `PDF_URL`

The default model provider is local Ollama:

```powershell
ollama pull llama3.1
ollama pull nomic-embed-text
ollama serve
```

To use OpenAI instead, set `LLM_PROVIDER=openai` and provide `OPENAI_API_KEY`.

Start the API from the `backend` directory:

```powershell
uvicorn app.main:app --reload
```

Endpoints:

- `GET /`
- `GET /health`
- `POST /ingest`
- `GET /details`
- `POST /chat`
- `GET /pdf/files`
- `POST /pdf/upload`
- `GET /pdf/load`
- `POST /vector/ingest`
- `GET /vector/search?query=...`

`GET /health` returns:

```json
{ "status": "ok" }
```

`GET /pdf/load` downloads the configured `PDF_URL` into `backend/data/`, extracts
text with `pypdf`, and returns the page count plus the local file path.

`POST /pdf/upload` accepts a multipart `file` field containing a PDF. It stores
new PDFs in `backend/data/uploads/` using a sanitized filename. If a file with
the same sanitized filename already exists, it returns the existing file without
overwriting it. `GET /pdf/files` returns the uploaded PDF list.

`POST /ingest` runs the ingestion graph, stores document chunks in ChromaDB, and
writes the extracted financial summary to `backend/data/company_summary.json`.
Send `{ "filename": "uploaded.pdf" }` to ingest an uploaded PDF; omit the body
or use `null` to fall back to the configured `PDF_URL`.

`GET /details` returns the saved financial summary. If ingestion has not run yet,
it returns a clear message asking you to run `POST /ingest` first.

`POST /chat` accepts a JSON body with `question`, retrieves relevant chunks, and
returns a grounded answer plus source chunks. If the vector database is missing
or empty, it returns a clear message asking you to run `POST /ingest` first.

`POST /vector/ingest` loads the configured PDF, splits it into chunks, embeds the
chunks with the configured provider, and stores them in the local ChromaDB
collection.

`GET /vector/search?query=net%20sales` returns the top matching chunks with page
number and source metadata.
