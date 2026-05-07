import { useCallback, useEffect, useState } from "react";
import {
  askQuestion,
  getDetails,
  getHealth,
  getPdfFiles,
  runIngestion,
  uploadPdf,
} from "./api/client";
import { ChatPanel } from "./components/ChatPanel";
import { DetailsPanel } from "./components/DetailsPanel";
import { HealthBadge } from "./components/HealthBadge";
import { IngestPanel } from "./components/IngestPanel";
import {
  ApiError,
  type FinancialDetails,
  type PdfFile,
  type SourceChunk,
} from "./types";

type HealthState = "checking" | "online" | "offline";

function App() {
  const [health, setHealth] = useState<HealthState>("checking");
  const [healthMessage, setHealthMessage] = useState<string | undefined>();
  const [details, setDetails] = useState<FinancialDetails | null>(null);
  const [detailsError, setDetailsError] = useState<string | null>(null);
  const [isDetailsLoading, setIsDetailsLoading] = useState(true);
  const [chunkCount, setChunkCount] = useState<number | null>(null);
  const [ingestError, setIngestError] = useState<string | null>(null);
  const [isIngesting, setIsIngesting] = useState(false);
  const [pdfFiles, setPdfFiles] = useState<PdfFile[]>([]);
  const [selectedFilename, setSelectedFilename] = useState<string | null>(null);
  const [isFilesLoading, setIsFilesLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadMessage, setUploadMessage] = useState<string | null>(null);
  const [answer, setAnswer] = useState<string | null>(null);
  const [sources, setSources] = useState<SourceChunk[]>([]);
  const [chatError, setChatError] = useState<string | null>(null);
  const [isChatLoading, setIsChatLoading] = useState(false);

  const loadDetails = useCallback(async () => {
    setIsDetailsLoading(true);
    setDetailsError(null);
    try {
      setDetails(await getDetails());
    } catch (error) {
      setDetails(null);
      setDetailsError(readError(error));
    } finally {
      setIsDetailsLoading(false);
    }
  }, []);

  const loadPdfFiles = useCallback(async () => {
    setIsFilesLoading(true);
    try {
      const response = await getPdfFiles();
      setPdfFiles(response.files);
      setSelectedFilename((current) => {
        if (current && response.files.some((file) => file.filename === current)) {
          return current;
        }
        return response.files[0]?.filename ?? null;
      });
    } catch (error) {
      setUploadError(readError(error));
    } finally {
      setIsFilesLoading(false);
    }
  }, []);

  useEffect(() => {
    async function boot() {
      try {
        const response = await getHealth();
        setHealth(response.status === "ok" ? "online" : "offline");
        setHealthMessage(undefined);
      } catch (error) {
        setHealth("offline");
        setHealthMessage(readError(error));
      }

      await loadDetails();
      await loadPdfFiles();
    }

    void boot();
  }, [loadDetails, loadPdfFiles]);

  async function handleIngest() {
    setIsIngesting(true);
    setIngestError(null);
    try {
      const response = await runIngestion(selectedFilename);
      setChunkCount(response.chunk_count);
      setDetails(response.details);
      await loadDetails();
    } catch (error) {
      setIngestError(readError(error));
    } finally {
      setIsIngesting(false);
    }
  }

  async function handleUpload(file: File) {
    setIsUploading(true);
    setUploadError(null);
    setUploadMessage(null);
    try {
      const response = await uploadPdf(file);
      await loadPdfFiles();
      setSelectedFilename(response.file.filename);
      setUploadMessage(
        response.already_exists
          ? `${response.file.filename} is already stored, so the existing file was selected.`
          : `${response.file.filename} was uploaded and selected.`,
      );
    } catch (error) {
      setUploadError(readError(error));
    } finally {
      setIsUploading(false);
    }
  }

  async function handleAsk(question: string) {
    setIsChatLoading(true);
    setChatError(null);
    try {
      const response = await askQuestion(question);
      setAnswer(response.answer);
      setSources(response.sources);
    } catch (error) {
      setAnswer(null);
      setSources([]);
      setChatError(readError(error));
    } finally {
      setIsChatLoading(false);
    }
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Multi-Agent RAG</p>
          <h1>Financial Statement Dashboard</h1>
        </div>
        <HealthBadge status={health} message={healthMessage} />
      </header>

      <div className="dashboard-grid">
        <aside className="sidebar">
          <IngestPanel
            chunkCount={chunkCount}
            error={ingestError}
            files={pdfFiles}
            isFilesLoading={isFilesLoading}
            isLoading={isIngesting}
            isUploading={isUploading}
            onIngest={handleIngest}
            onSelectFile={setSelectedFilename}
            onUpload={handleUpload}
            selectedFilename={selectedFilename}
            uploadError={uploadError}
            uploadMessage={uploadMessage}
          />
          <DetailsPanel
            details={details}
            error={detailsError}
            isLoading={isDetailsLoading}
          />
        </aside>

        <ChatPanel
          answer={answer}
          error={chatError}
          isLoading={isChatLoading}
          onAsk={handleAsk}
          sources={sources}
        />
      </div>
    </main>
  );
}

function readError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 404 && error.message.includes("Details summary")) {
      return "Details summary is missing. Run ingestion first.";
    }
    return error.message;
  }

  if (error instanceof Error) {
    return error.message;
  }

  return "Something went wrong.";
}

export default App;
