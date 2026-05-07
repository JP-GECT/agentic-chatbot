"""PDF download and page extraction helpers."""

import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

from langchain_core.documents import Document
from pypdf import PdfReader

from app.config import BACKEND_DIR, Settings, get_settings


DATA_DIR = BACKEND_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DEFAULT_PDF_NAME = "financial_statement.pdf"


def sanitize_pdf_filename(filename: str) -> str:
    """Return a safe PDF filename for storage under the uploads directory."""

    name = Path(filename).name.strip()
    name = re.sub(r"[^A-Za-z0-9._ -]+", "_", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    if not name:
        raise ValueError("PDF filename is missing.")
    if not name.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported.")
    return name


def uploaded_pdf_path(filename: str) -> Path:
    """Return the existing uploaded PDF path for a stored filename."""

    safe_name = sanitize_pdf_filename(filename)
    path = (UPLOADS_DIR / safe_name).resolve()
    uploads_root = UPLOADS_DIR.resolve()
    if uploads_root not in path.parents:
        raise ValueError("Invalid PDF filename.")
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Uploaded PDF not found: {safe_name}")
    return path


def list_uploaded_pdfs() -> list[dict[str, str | int]]:
    """Return uploaded PDF metadata sorted by newest file first."""

    if not UPLOADS_DIR.exists():
        return []

    files: list[dict[str, str | int]] = []
    for path in UPLOADS_DIR.iterdir():
        if not path.is_file() or path.suffix.lower() != ".pdf":
            continue
        stat = path.stat()
        files.append(
            {
                "filename": path.name,
                "size_bytes": stat.st_size,
                "modified_at": datetime.fromtimestamp(
                    stat.st_mtime,
                    tz=UTC,
                ).isoformat(),
            }
        )
    return sorted(files, key=lambda file: str(file["modified_at"]), reverse=True)


def _filename_from_url(pdf_url: str) -> str:
    """Return a safe local filename for the configured PDF URL."""

    parsed = urlparse(pdf_url)
    name = Path(unquote(parsed.path)).name
    if not name or not name.lower().endswith(".pdf"):
        return DEFAULT_PDF_NAME
    return name


def download_pdf(
    settings: Settings | None = None,
    *,
    force_download: bool = False,
) -> Path:
    """Download the configured PDF into ``backend/data`` and return its path."""

    settings = settings or get_settings()
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    pdf_path = DATA_DIR / _filename_from_url(settings.pdf_url)
    if pdf_path.exists() and pdf_path.stat().st_size > 0 and not force_download:
        return pdf_path

    request = Request(
        settings.pdf_url,
        headers={"User-Agent": "agentic-system-backend/0.1"},
    )

    temp_path = pdf_path.with_suffix(f"{pdf_path.suffix}.download")
    with urlopen(request, timeout=60) as response:
        content_type = response.headers.get("Content-Type", "")
        if "pdf" not in content_type.lower() and not settings.pdf_url.lower().endswith(
            ".pdf"
        ):
            raise ValueError(
                f"PDF_URL did not return a PDF-like response: {content_type or 'unknown'}"
            )
        temp_path.write_bytes(response.read())

    if temp_path.stat().st_size == 0:
        temp_path.unlink(missing_ok=True)
        raise ValueError("Downloaded PDF is empty.")

    temp_path.replace(pdf_path)
    return pdf_path


def _documents_from_pdf_path(
    pdf_path: Path,
    *,
    source: str,
    filename: str,
) -> list[Document]:
    reader = PdfReader(str(pdf_path))

    documents: list[Document] = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        documents.append(
            Document(
                page_content=text.strip(),
                metadata={
                    "page": index,
                    "source": source,
                    "file_path": str(pdf_path),
                    "filename": filename,
                },
            )
        )

    if not any(document.page_content for document in documents):
        raise ValueError(f"No extractable text found in PDF: {pdf_path}")

    return documents


def load_pdf_documents(
    settings: Settings | None = None,
    *,
    force_download: bool = False,
    filename: str | None = None,
) -> list[Document]:
    """Extract a stored PDF, or download and extract the configured PDF."""

    settings = settings or get_settings()
    if filename:
        pdf_path = uploaded_pdf_path(filename)
        return _documents_from_pdf_path(
            pdf_path,
            source=pdf_path.name,
            filename=pdf_path.name,
        )

    pdf_path = download_pdf(settings, force_download=force_download)
    return _documents_from_pdf_path(
        pdf_path,
        source=settings.pdf_url,
        filename=pdf_path.name,
    )
