"""LangGraph workflows for document ingestion and chat."""

from __future__ import annotations

from typing import Any, TypedDict

from langchain_core.documents import Document
from langgraph.graph import END, StateGraph

from app.agents.answer_agent import run_answer_agent
from app.agents.details_extraction_agent import run_details_extraction_agent
from app.agents.ingestion_agent import load_and_store_documents
from app.agents.retriever_agent import run_retriever_agent
from app.config import Settings
from app.schemas import ChatResponse, FinancialDetails, IngestResponse, SourceChunk


class DocumentGraphError(RuntimeError):
    """Raised when a document workflow fails with node context."""


class DocumentGraphState(TypedDict, total=False):
    question: str | None
    documents: list[Document]
    chunks: list[SourceChunk]
    details: dict[str, Any] | None
    answer: str | None
    sources: list[SourceChunk]
    chunk_count: int


def build_ingestion_graph(
    settings: Settings | None = None,
    *,
    filename: str | None = None,
):
    """Create the ingestion workflow: Ingestion Agent -> Details Extraction Agent."""

    def ingest_node(state: DocumentGraphState) -> DocumentGraphState:
        documents, chunk_count = load_and_store_documents(settings, filename=filename)
        return {
            **state,
            "documents": documents,
            "chunk_count": chunk_count,
        }

    def extract_details_node(state: DocumentGraphState) -> DocumentGraphState:
        details = run_details_extraction_agent(
            state.get("documents", []),
            settings,
            save=True,
        )
        return {
            **state,
            "details": details.model_dump(),
        }

    graph = StateGraph(DocumentGraphState)
    graph.add_node("ingestion_agent", ingest_node)
    graph.add_node("details_extraction_agent", extract_details_node)
    graph.set_entry_point("ingestion_agent")
    graph.add_edge("ingestion_agent", "details_extraction_agent")
    graph.add_edge("details_extraction_agent", END)
    return graph.compile()


def build_chat_graph(settings: Settings | None = None):
    """Create the chat workflow: Retriever Agent -> Answer Agent."""

    def retrieve_node(state: DocumentGraphState) -> DocumentGraphState:
        question = (state.get("question") or "").strip()
        if not question:
            raise ValueError("Question must not be empty.")

        chunks = run_retriever_agent(question, settings)
        return {
            **state,
            "question": question,
            "chunks": chunks,
            "sources": chunks,
        }

    def answer_node(state: DocumentGraphState) -> DocumentGraphState:
        question = state.get("question") or ""
        response = run_answer_agent(question, state.get("chunks", []), settings)
        return {
            **state,
            "answer": response.answer,
            "sources": response.sources,
        }

    graph = StateGraph(DocumentGraphState)
    graph.add_node("retriever_agent", retrieve_node)
    graph.add_node("answer_agent", answer_node)
    graph.set_entry_point("retriever_agent")
    graph.add_edge("retriever_agent", "answer_agent")
    graph.add_edge("answer_agent", END)
    return graph.compile()


def run_ingestion_graph(
    settings: Settings | None = None,
    *,
    filename: str | None = None,
) -> IngestResponse:
    """Run ingestion and details extraction, returning an API-ready response."""

    try:
        final_state = build_ingestion_graph(settings, filename=filename).invoke(
            {
                "question": None,
                "documents": [],
                "chunks": [],
                "details": None,
                "answer": None,
                "sources": [],
            }
        )
    except Exception as exc:
        raise DocumentGraphError(f"Ingestion graph failed: {exc}") from exc

    details_payload = final_state.get("details")
    details = (
        FinancialDetails.model_validate(details_payload)
        if details_payload is not None
        else None
    )

    return IngestResponse(
        status="ok",
        chunk_count=int(final_state.get("chunk_count", 0)),
        details=details,
    )


def run_chat_graph(
    question: str,
    settings: Settings | None = None,
) -> ChatResponse:
    """Run retrieval and answer generation, returning an API-ready response."""

    try:
        final_state = build_chat_graph(settings).invoke(
            {
                "question": question,
                "documents": [],
                "chunks": [],
                "details": None,
                "answer": None,
                "sources": [],
            }
        )
    except Exception as exc:
        raise DocumentGraphError(f"Chat graph failed: {exc}") from exc

    return ChatResponse(
        answer=final_state.get("answer")
        or "I could not find that information in the financial statement.",
        sources=final_state.get("sources", []),
    )
