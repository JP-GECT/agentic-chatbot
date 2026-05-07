# AGENTS.md

## Project Overview
This is a multi-agent RAG system for querying financial documents. Backend uses FastAPI and LangGraph, frontend is React/TypeScript.

See [backend/README.md](backend/README.md) for detailed setup and API docs.

## Build Commands
- Backend: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`
- Frontend: `cd frontend && npm install && npm run dev`

## Architecture
- Agents: ingestion, details extraction, retriever, answer
- Services: LLM abstraction, PDF loading, vector store (ChromaDB)
- Graphs: document processing workflows

Key files:
- [app/main.py](backend/app/main.py) - FastAPI app
- [graphs/document_graph.py](backend/app/graphs/document_graph.py) - LangGraph workflows

## Conventions
- Use Pydantic for schemas
- Provider abstraction for LLM services
- Error handling with custom exceptions

## Pitfalls
- Ensure Ollama is running for local LLM
- Run /ingest before chat endpoints
- Check .env for PDF_URL and API keys

Link to [backend/backend-plan.md](backend/backend-plan.md) for design details.