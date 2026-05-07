import type {
  ChatResponse,
  FinancialDetails,
  HealthResponse,
  IngestResponse,
  PdfFileListResponse,
  PdfUploadResponse,
} from "../types";
import { ApiError } from "../types";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ||
  "http://localhost:8000";

async function parseError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") {
      return body.detail;
    }
    return JSON.stringify(body.detail ?? body);
  } catch {
    return response.statusText || "Request failed";
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  let response: Response;

  try {
    const headers =
      options.body instanceof FormData
        ? options.headers
        : {
            "Content-Type": "application/json",
            ...options.headers,
          };

    response = await fetch(`${API_BASE_URL}${path}`, {
      headers,
      ...options,
    });
  } catch {
    throw new ApiError("Backend is offline or unreachable.", 0);
  }

  if (!response.ok) {
    throw new ApiError(await parseError(response), response.status);
  }

  return response.json() as Promise<T>;
}

export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/health");
}

export function runIngestion(filename?: string | null): Promise<IngestResponse> {
  return request<IngestResponse>("/ingest", {
    method: "POST",
    body: JSON.stringify({ filename: filename || null }),
  });
}

export function getDetails(): Promise<FinancialDetails> {
  return request<FinancialDetails>("/details");
}

export function askQuestion(question: string): Promise<ChatResponse> {
  return request<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify({ question }),
  });
}

export function getPdfFiles(): Promise<PdfFileListResponse> {
  return request<PdfFileListResponse>("/pdf/files");
}

export function uploadPdf(file: File): Promise<PdfUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return request<PdfUploadResponse>("/pdf/upload", {
    method: "POST",
    body: formData,
  });
}
