"""Agent responsible for loading the PDF and storing retrieval chunks."""

from langchain_core.documents import Document

from app.config import Settings
from app.schemas import IngestResponse
from app.services.pdf_loader import load_pdf_documents
from app.services.vector_store import store_documents


def load_and_store_documents(
    settings: Settings | None = None,
    *,
    force_download: bool = False,
    filename: str | None = None,
) -> tuple[list[Document], int]:
    """Load the selected or configured PDF, store chunks, and return documents."""

    documents = load_pdf_documents(
        settings,
        force_download=force_download,
        filename=filename,
    )
    chunk_count = store_documents(documents, settings)
    return documents, chunk_count


def run_ingestion_agent(
    settings: Settings | None = None,
    *,
    force_download: bool = False,
    filename: str | None = None,
) -> IngestResponse:
    """Load a PDF, embed its chunks, and return the chunk count."""

    _, chunk_count = load_and_store_documents(
        settings,
        force_download=force_download,
        filename=filename,
    )

    return IngestResponse(
        status="ok",
        chunk_count=chunk_count,
        details=None,
    )
