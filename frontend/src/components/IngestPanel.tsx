import type { ChangeEvent } from "react";
import type { PdfFile } from "../types";

type IngestPanelProps = {
  chunkCount: number | null;
  error: string | null;
  files: PdfFile[];
  isFilesLoading: boolean;
  isLoading: boolean;
  isUploading: boolean;
  selectedFilename: string | null;
  uploadError: string | null;
  uploadMessage: string | null;
  onIngest: () => void;
  onSelectFile: (filename: string) => void;
  onUpload: (file: File) => void;
};

export function IngestPanel({
  chunkCount,
  error,
  files,
  isFilesLoading,
  isLoading,
  isUploading,
  selectedFilename,
  uploadError,
  uploadMessage,
  onIngest,
  onSelectFile,
  onUpload,
}: IngestPanelProps) {
  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) {
      onUpload(file);
    }
  }

  return (
    <section className="panel">
      <div className="panel__header">
        <div>
          <p className="eyebrow">Document Pipeline</p>
          <h2>Documents</h2>
        </div>
        <button className="button" disabled={isLoading} onClick={onIngest}>
          {isLoading ? "Running..." : "Run Ingestion"}
        </button>
      </div>

      <label className="upload-control">
        <span>{isUploading ? "Uploading..." : "Attach PDF"}</span>
        <input
          accept="application/pdf,.pdf"
          disabled={isUploading}
          onChange={handleFileChange}
          type="file"
        />
      </label>

      {uploadError ? <p className="notice notice--error">{uploadError}</p> : null}
      {uploadMessage ? <p className="notice">{uploadMessage}</p> : null}

      <div className="document-list" aria-label="Uploaded PDF files">
        <div className="section-title">
          <h3>Uploaded files</h3>
          <span>{isFilesLoading ? "Loading" : `${files.length} files`}</span>
        </div>

        {files.length ? (
          files.map((file) => (
            <button
              className={
                file.filename === selectedFilename
                  ? "document-row document-row--selected"
                  : "document-row"
              }
              key={file.filename}
              onClick={() => onSelectFile(file.filename)}
              type="button"
            >
              <span className="document-row__name">{file.filename}</span>
              <span className="document-row__meta">
                {formatBytes(file.size_bytes)}
              </span>
            </button>
          ))
        ) : (
          <div className="sources-empty">
            Uploaded PDFs will appear here. Without a selection, ingestion uses
            the configured PDF URL.
          </div>
        )}
      </div>

      <div className="metric">
        <span className="metric__label">Stored chunks</span>
        <strong>{chunkCount ?? "Not run"}</strong>
      </div>

      {selectedFilename ? (
        <p className="selected-file">Selected: {selectedFilename}</p>
      ) : null}

      {error ? <p className="notice notice--error">{error}</p> : null}
      {!error && chunkCount === null ? (
        <p className="notice">
          Run ingestion to load the selected PDF, store vector chunks, and
          extract the summary.
        </p>
      ) : null}
    </section>
  );
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
