"""API schemas."""

from pydantic import BaseModel, ConfigDict, Field


class RootResponse(BaseModel):
    message: str
    status: str


class HealthResponse(BaseModel):
    status: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)


class IngestRequest(BaseModel):
    filename: str | None = Field(default=None, min_length=1)


class SourceChunk(BaseModel):
    content: str
    page: int | None = None
    source: str | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk] = Field(default_factory=list)


class FinancialDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company_name: str | None = None
    fiscal_year: str | None = None
    net_sales: str | None = None
    net_income: str | None = None
    operating_income: str | None = None
    auditor: str | None = None
    source_pages: list[int] = Field(default_factory=list)


class IngestResponse(BaseModel):
    status: str
    chunk_count: int
    details: FinancialDetails | None = None


class PdfLoadResponse(BaseModel):
    status: str
    page_count: int
    non_empty_pages: int
    source: str
    file_path: str


class PdfFile(BaseModel):
    filename: str
    size_bytes: int
    modified_at: str


class PdfFileListResponse(BaseModel):
    files: list[PdfFile] = Field(default_factory=list)


class PdfUploadResponse(BaseModel):
    status: str
    file: PdfFile
    already_exists: bool


class VectorIngestResponse(BaseModel):
    status: str
    chunk_count: int


class VectorSearchResponse(BaseModel):
    query: str
    chunks: list[SourceChunk] = Field(default_factory=list)
