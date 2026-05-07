"""Vector store, chunking, embedding, and retrieval helpers."""

from __future__ import annotations

import hashlib
from typing import Iterable

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import Settings, get_settings
from app.services.llm import get_embedding_model


DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 150
DEFAULT_RETRIEVAL_COUNT = 5


class VectorStoreNotReadyError(RuntimeError):
    """Raised when retrieval is requested before document ingestion."""


def _stable_chunk_id(document: Document, chunk_index: int) -> str:
    """Build a deterministic Chroma id so repeated ingestion can update chunks."""

    source = str(document.metadata.get("source", "unknown-source"))
    page = str(document.metadata.get("page", "unknown-page"))
    digest = hashlib.sha1(document.page_content.encode("utf-8")).hexdigest()[:16]
    return f"{source}:{page}:{chunk_index}:{digest}"


def split_documents(
    documents: Iterable[Document],
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    """Split page-level PDF documents into retrieval-sized chunks."""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = splitter.split_documents(
        [document for document in documents if document.page_content.strip()]
    )
    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = index
        chunk.metadata["chunk_id"] = _stable_chunk_id(chunk, index)
    return chunks


def get_vector_store(settings: Settings | None = None) -> Chroma:
    """Return the configured Chroma collection, creating it if needed."""

    settings = settings or get_settings()
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)

    return Chroma(
        collection_name=settings.collection_name,
        embedding_function=get_embedding_model(settings),
        persist_directory=str(settings.chroma_dir),
    )


def store_documents(
    documents: Iterable[Document],
    settings: Settings | None = None,
) -> int:
    """Replace Chroma contents with split document chunks and return the count."""

    chunks = split_documents(documents)
    if not chunks:
        raise ValueError("No non-empty document chunks were produced for ingestion.")

    vector_store = get_vector_store(settings)
    existing = vector_store._collection.get(include=[])
    existing_ids = existing.get("ids", [])
    if existing_ids:
        vector_store.delete(ids=existing_ids)

    vector_store.add_documents(
        chunks,
        ids=[str(chunk.metadata["chunk_id"]) for chunk in chunks],
    )
    return len(chunks)


def retrieve_chunks(
    query: str,
    settings: Settings | None = None,
    *,
    k: int = DEFAULT_RETRIEVAL_COUNT,
) -> list[Document]:
    """Retrieve the top matching chunks for a query."""

    cleaned_query = query.strip()
    if not cleaned_query:
        raise ValueError("Query must not be empty.")

    settings = settings or get_settings()
    if not settings.chroma_dir.exists():
        raise VectorStoreNotReadyError(
            "Vector database is missing. Run ingestion first."
        )

    vector_store = get_vector_store(settings)
    if vector_store._collection.count() == 0:
        raise VectorStoreNotReadyError(
            "Vector database is empty. Run ingestion first."
        )

    return vector_store.similarity_search(cleaned_query, k=k)
