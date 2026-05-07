export type HealthResponse = {
  status: string;
};

export type SourceChunk = {
  content: string;
  page: number | null;
  source: string | null;
};

export type FinancialDetails = {
  company_name: string | null;
  fiscal_year: string | null;
  net_sales: string | null;
  net_income: string | null;
  operating_income: string | null;
  auditor: string | null;
  source_pages: number[];
};

export type PdfFile = {
  filename: string;
  size_bytes: number;
  modified_at: string;
};

export type PdfFileListResponse = {
  files: PdfFile[];
};

export type PdfUploadResponse = {
  status: string;
  file: PdfFile;
  already_exists: boolean;
};

export type IngestResponse = {
  status: string;
  chunk_count: number;
  details: FinancialDetails | null;
};

export type ChatResponse = {
  answer: string;
  sources: SourceChunk[];
};

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}
