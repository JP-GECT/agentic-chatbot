import { FormEvent, useState } from "react";
import type { SourceChunk } from "../types";
import { SourceList } from "./SourceList";

const suggestedQuestions = [
  "What was Apple’s net sales in 2023?",
  "What was Apple’s net income?",
  "What was Apple’s operating income?",
  "What are the main risk factors?",
  "Who audited the financial statements?",
];

type ChatPanelProps = {
  answer: string | null;
  error: string | null;
  isLoading: boolean;
  sources: SourceChunk[];
  onAsk: (question: string) => void;
};

export function ChatPanel({
  answer,
  error,
  isLoading,
  sources,
  onAsk,
}: ChatPanelProps) {
  const [question, setQuestion] = useState("");

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || isLoading) {
      return;
    }
    onAsk(trimmed);
  }

  function useSuggestion(suggestion: string) {
    setQuestion(suggestion);
    onAsk(suggestion);
  }

  return (
    <section className="panel panel--chat">
      <div className="panel__header">
        <div>
          <p className="eyebrow">Grounded Q&A</p>
          <h2>Ask the Financial Statement</h2>
        </div>
      </div>

      <form className="chat-form" onSubmit={submit}>
        <label htmlFor="question">Question</label>
        <textarea
          id="question"
          placeholder="Ask about net sales, income, risks, auditors..."
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          rows={4}
        />
        <button className="button button--wide" disabled={!question.trim() || isLoading}>
          {isLoading ? "Generating..." : "Ask"}
        </button>
      </form>

      <div className="suggestions" aria-label="Suggested questions">
        {suggestedQuestions.map((suggestion) => (
          <button
            className="suggestion"
            disabled={isLoading}
            key={suggestion}
            onClick={() => useSuggestion(suggestion)}
            type="button"
          >
            {suggestion}
          </button>
        ))}
      </div>

      {error ? <p className="notice notice--error">{error}</p> : null}
      {answer ? (
        <div className="answer">
          <p className="eyebrow">Latest answer</p>
          <p>{answer}</p>
        </div>
      ) : null}

      <div className="sources-section">
        <div className="section-title">
          <h3>Sources</h3>
          <span>{sources.length} chunks</span>
        </div>
        <SourceList sources={sources} />
      </div>
    </section>
  );
}
