"""Agent responsible for finding context chunks for a user question."""

from app.config import Settings
from app.schemas import SourceChunk
from app.services.vector_store import DEFAULT_RETRIEVAL_COUNT, retrieve_chunks


def run_retriever_agent(
    question: str,
    settings: Settings | None = None,
    *,
    k: int = DEFAULT_RETRIEVAL_COUNT,
) -> list[SourceChunk]:
    """Retrieve relevant chunks and normalize their metadata for downstream agents."""

    documents = retrieve_chunks(question, settings, k=k)

    return [
        SourceChunk(
            content=document.page_content,
            page=document.metadata.get("page"),
            source=document.metadata.get("source"),
        )
        for document in documents
    ]
