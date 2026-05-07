import type { SourceChunk } from "../types";

type SourceListProps = {
  sources: SourceChunk[];
};

export function SourceList({ sources }: SourceListProps) {
  if (!sources.length) {
    return (
      <div className="sources-empty">
        Sources will appear here after a grounded answer is generated.
      </div>
    );
  }

  return (
    <div className="source-list">
      {sources.map((source, index) => (
        <article className="source-card" key={`${source.page ?? "x"}-${index}`}>
          <div className="source-card__meta">
            <span>Page {source.page ?? "unknown"}</span>
            {source.source ? <span>{source.source}</span> : null}
          </div>
          <p>{source.content}</p>
        </article>
      ))}
    </div>
  );
}
