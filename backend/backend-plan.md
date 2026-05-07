# Simple Multi-Agent RAG Backend Plan with Ollama Support

## Summary
Build the backend in small phases so each step can be tested before adding the next one. The backend will use FastAPI, LangChain, LangGraph, ChromaDB, and one public financial statement PDF.

For local testing, use Ollama as the default LLM provider. Keep OpenAI support optional by hiding model setup behind one `llm.py` service.

The final backend will support:
- PDF ingestion
- Embeddings and vector database storage
- Four simple agents
- Chat Q&A over the document
- JSON financial summary extraction for the UI
- Local model testing through Ollama

## Phase 1: Create Basic Backend Structure

Create a simple FastAPI backend with this structure:

```text
backend/
  app/
    main.py
    config.py
    schemas.py
    api/
      routes.py
    services/
      pdf_loader.py
      vector_store.py
      llm.py
    agents/
      ingestion_agent.py
      details_extraction_agent.py
      retriever_agent.py
      answer_agent.py
    graphs/
      document_graph.py
  data/
  vector_store/
  requirements.txt
  README.md
```

Add basic endpoints:
- `GET /health`
- `GET /`

Success criteria:
- Backend starts with `uvicorn`.
- `/health` returns `{ "status": "ok" }`.

## Phase 2: Add Configuration, Schemas, and Model Provider Setup

Add environment-based settings:
- `LLM_PROVIDER=ollama`
- `OLLAMA_BASE_URL=http://localhost:11434`
- `OLLAMA_CHAT_MODEL=llama3.1`
- `OLLAMA_EMBEDDING_MODEL=nomic-embed-text`
- `OPENAI_API_KEY`
- `OPENAI_CHAT_MODEL`
- `OPENAI_EMBEDDING_MODEL`
- `PDF_URL`
- `CHROMA_DIR`
- `DETAILS_JSON_PATH`
- `COLLECTION_NAME`

Add Pydantic schemas:
- `ChatRequest`
- `ChatResponse`
- `SourceChunk`
- `FinancialDetails`
- `IngestResponse`

Create `services/llm.py`:
- `get_chat_model()` returns `ChatOllama` when `LLM_PROVIDER=ollama`.
- `get_embedding_model()` returns `OllamaEmbeddings` when `LLM_PROVIDER=ollama`.
- Keep OpenAI as an optional fallback provider.

Success criteria:
- Backend can load config from `.env`.
- API responses use typed schemas.
- Ollama model selection is controlled from config.
- No agent imports Ollama or OpenAI directly.

## Phase 3: Implement PDF Loading

Create `pdf_loader.py`.

Responsibilities:
- Download the public PDF from `PDF_URL`.
- Save it under `backend/data/`.
- Extract text page by page using `pypdf`.
- Return documents with:
  - `page_content`
  - `metadata.page`
  - `metadata.source`

Success criteria:
- A test script or endpoint can load the PDF.
- Extracted text is non-empty.
- Page numbers are preserved.

## Phase 4: Implement Vector Store and Embeddings

Create `vector_store.py`.

Responsibilities:
- Split PDF text into chunks.
- Create embeddings through `get_embedding_model()`.
- Store chunks in local ChromaDB.
- Reuse existing ChromaDB collection when available.
- Retrieve top matching chunks for a query.

Chunking defaults:
- Chunk size: `1000`
- Chunk overlap: `150`
- Retrieval count: `5`

Success criteria:
- Ingestion stores chunks in ChromaDB using Ollama embeddings.
- A sample query returns relevant chunks.
- Metadata includes page number and source.

## Phase 5: Create the Four Agents

Create one simple agent per responsibility:

1. **Ingestion Agent**
   - Loads PDF.
   - Splits text.
   - Stores embeddings.
   - Returns chunk count.

2. **Details Extraction Agent**
   - Reads extracted document text.
   - Uses `get_chat_model()`.
   - Extracts important financial details.
   - Returns valid JSON.
   - Saves JSON to `backend/data/company_summary.json`.

3. **Retriever Agent**
   - Accepts a user question.
   - Retrieves relevant chunks from ChromaDB.
   - Returns chunks and metadata.

4. **Answer Agent**
   - Accepts question plus retrieved context.
   - Uses `get_chat_model()`.
   - Produces a grounded answer.
   - Returns answer and sources.

Success criteria:
- Each agent can be called independently.
- Each agent has a small, clear input/output contract.
- Agents are provider-agnostic.
- The details agent never invents values; missing values become `null`.

## Phase 6: Connect Agents with LangGraph

Create `document_graph.py`.

Build two simple flows:

```text
Ingestion Agent -> Details Extraction Agent
```

```text
Retriever Agent -> Answer Agent
```

Keep graph state simple:

```python
{
  "question": str | None,
  "documents": list,
  "chunks": list,
  "details": dict | None,
  "answer": str | None,
  "sources": list
}
```

Success criteria:
- Running the ingestion graph creates embeddings and details JSON.
- Running the chat graph returns answer plus sources.
- Graph errors are returned clearly to the API layer.

## Phase 7: Expose API Endpoints

Add final backend endpoints:

- `POST /ingest`
  - Runs the ingestion graph.
  - Returns chunk count and extracted details.

- `GET /details`
  - Reads and returns `company_summary.json`.

- `POST /chat`
  - Runs the chat graph.
  - Returns answer and source chunks.

- `GET /health`
  - Confirms the backend is running.

Success criteria:
- Frontend can call all required endpoints.
- API returns consistent JSON.
- API handles missing vector database with a clear message asking to run ingestion first.

## Phase 8: Add Prompting and JSON Validation Rules

Add prompts for the details and answer agents.

Answer prompt rules:
- Use only retrieved context.
- Do not invent financial figures.
- If the answer is not in the context, say:
  “I could not find that information in the financial statement.”
- Keep answers concise.
- Include sources.

Details extraction prompt rules:
- Return only valid JSON.
- Extract only values found in the document.
- Use `null` for missing fields.
- Include source pages where possible.

Because Ollama models can be less consistent with strict JSON:
- Validate details output with Pydantic.
- If JSON parsing fails, retry once with a stricter “JSON only” prompt.
- If retry still fails, return a clear extraction error instead of saving invalid JSON.

Success criteria:
- Chat answers are grounded in retrieved chunks.
- Details extraction returns valid JSON or a clear error.
- Financial numbers are not guessed.

## Phase 9: Ollama Local Setup

Document required local setup:

```bash
ollama pull llama3.1
ollama pull nomic-embed-text
ollama serve
```

Recommended `.env` defaults:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_CHAT_MODEL=llama3.1
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

Success criteria:
- Backend works without an OpenAI API key when Ollama is running locally.
- Switching to OpenAI later only requires changing `.env`.

## Phase 10: Backend Testing

Add simple tests or manual test scripts for:
- Health endpoint
- Ollama chat model connection
- Ollama embedding model connection
- PDF download and extraction
- Vector ingestion
- Details JSON extraction
- Retrieval
- Chat response
- Missing ingestion case

Manual test questions:
- “What was Apple’s net sales in 2023?”
- “What was Apple’s net income?”
- “What was Apple’s operating income?”
- “What are the main risk factors?”
- “Who audited the financial statements?”

Success criteria:
- All backend functions work end to end with Ollama.
- The frontend can depend on stable API responses.

## Assumptions

- Use Apple’s 2023 Form 10-K as the first public PDF.
- Use Ollama by default for local testing.
- Keep OpenAI support optional and configurable.
- Use ChromaDB locally for simplicity.
- Keep one document only in v1.
- Avoid authentication, uploads, background jobs, and deployment complexity in this version.
