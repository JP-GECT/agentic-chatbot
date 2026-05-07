from json import JSONDecodeError
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from pydantic import ValidationError

from app.config import get_settings
from app.graphs.document_graph import (
    DocumentGraphError,
    run_chat_graph,
    run_ingestion_graph,
)
from app.schemas import (
    ChatRequest,
    ChatResponse,
    FinancialDetails,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    PdfFile,
    PdfFileListResponse,
    PdfLoadResponse,
    PdfUploadResponse,
    RootResponse,
    SourceChunk,
    VectorIngestResponse,
    VectorSearchResponse,
)
from app.services.pdf_loader import (
    UPLOADS_DIR,
    list_uploaded_pdfs,
    load_pdf_documents,
    sanitize_pdf_filename,
    uploaded_pdf_path,
)
from app.services.vector_store import (
    DEFAULT_RETRIEVAL_COUNT,
    VectorStoreNotReadyError,
    retrieve_chunks,
    store_documents,
)

router = APIRouter()
INGEST_FIRST_MESSAGE = "Vector database is missing or empty. Run POST /ingest first."


def _caused_by(exc: BaseException, expected_type: type[BaseException]) -> bool:
    current: BaseException | None = exc
    while current is not None:
        if isinstance(current, expected_type):
            return True
        current = current.__cause__ or current.__context__
    return False


def _graph_error_response(exc: DocumentGraphError) -> HTTPException:
    if _caused_by(exc, VectorStoreNotReadyError):
        return HTTPException(status_code=409, detail=INGEST_FIRST_MESSAGE)
    if _caused_by(exc, FileNotFoundError):
        return HTTPException(status_code=404, detail=str(exc.__cause__ or exc))
    return HTTPException(status_code=500, detail=str(exc))


def _read_details_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail="Details summary is missing. Run POST /ingest first.",
        )

    try:
        return FinancialDetails.model_validate_json(
            path.read_text(encoding="utf-8")
        ).model_dump()
    except (OSError, JSONDecodeError, ValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Saved details summary is invalid or unreadable: {exc}",
        ) from exc


def _pdf_file_from_path(path: Path) -> PdfFile:
    stat = path.stat()
    matching_files = [
        pdf_file
        for pdf_file in list_uploaded_pdfs()
        if pdf_file["filename"] == path.name
    ]
    if matching_files:
        return PdfFile.model_validate(matching_files[0])
    return PdfFile(
        filename=path.name,
        size_bytes=stat.st_size,
        modified_at="",
    )


@router.get("/", response_model=RootResponse)
def root() -> RootResponse:
    return RootResponse(
        message="Simple Multi-Agent RAG Backend",
        status="running",
    )


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest | None = None) -> IngestResponse:
    try:
        filename = request.filename if request else None
        return run_ingestion_graph(filename=filename)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except DocumentGraphError as exc:
        raise _graph_error_response(exc) from exc


@router.get("/details", response_model=FinancialDetails)
def get_details() -> FinancialDetails:
    settings = get_settings()
    return FinancialDetails.model_validate(_read_details_file(settings.details_json_path))


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        return run_chat_graph(request.question)
    except DocumentGraphError as exc:
        raise _graph_error_response(exc) from exc


@router.get("/pdf/files", response_model=PdfFileListResponse)
def get_pdf_files() -> PdfFileListResponse:
    return PdfFileListResponse(
        files=[PdfFile.model_validate(file) for file in list_uploaded_pdfs()]
    )


@router.post("/pdf/upload", response_model=PdfUploadResponse)
async def upload_pdf(file: UploadFile = File(...)) -> PdfUploadResponse:
    try:
        try:
            safe_name = sanitize_pdf_filename(file.filename or "")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        target_path = UPLOADS_DIR / safe_name
        already_exists = target_path.exists()

        if not already_exists:
            contents = await file.read()
            if not contents:
                raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")
            target_path.write_bytes(contents)
    finally:
        await file.close()

    try:
        stored_path = uploaded_pdf_path(safe_name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return PdfUploadResponse(
        status="ok",
        file=_pdf_file_from_path(stored_path),
        already_exists=already_exists,
    )


@router.get("/pdf/load", response_model=PdfLoadResponse)
def load_pdf() -> PdfLoadResponse:
    documents = load_pdf_documents()
    first_document = documents[0]

    return PdfLoadResponse(
        status="ok",
        page_count=len(documents),
        non_empty_pages=sum(1 for document in documents if document.page_content),
        source=str(first_document.metadata["source"]),
        file_path=str(first_document.metadata["file_path"]),
    )


@router.post("/vector/ingest", response_model=VectorIngestResponse)
def ingest_vector_store() -> VectorIngestResponse:
    documents = load_pdf_documents()
    chunk_count = store_documents(documents)

    return VectorIngestResponse(status="ok", chunk_count=chunk_count)


@router.get("/vector/search", response_model=VectorSearchResponse)
def search_vector_store(
    query: str = Query(..., min_length=1),
    k: int = Query(default=DEFAULT_RETRIEVAL_COUNT, ge=1, le=20),
) -> VectorSearchResponse:
    try:
        chunks = retrieve_chunks(query, k=k)
    except VectorStoreNotReadyError as exc:
        raise HTTPException(status_code=409, detail=INGEST_FIRST_MESSAGE) from exc

    return VectorSearchResponse(
        query=query,
        chunks=[
            SourceChunk(
                content=chunk.page_content,
                page=chunk.metadata.get("page"),
                source=chunk.metadata.get("source"),
            )
            for chunk in chunks
        ],
    )
