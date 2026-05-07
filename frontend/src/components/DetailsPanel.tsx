import type { FinancialDetails } from "../types";

type DetailsPanelProps = {
  details: FinancialDetails | null;
  error: string | null;
  isLoading: boolean;
};

const rows: Array<[keyof FinancialDetails, string]> = [
  ["company_name", "Company"],
  ["fiscal_year", "Fiscal year"],
  ["net_sales", "Net sales"],
  ["net_income", "Net income"],
  ["operating_income", "Operating income"],
  ["auditor", "Auditor"],
];

export function DetailsPanel({ details, error, isLoading }: DetailsPanelProps) {
  return (
    <section className="panel">
      <div className="panel__header">
        <div>
          <p className="eyebrow">Extracted JSON</p>
          <h2>Financial Summary</h2>
        </div>
      </div>

      {isLoading ? <p className="notice">Loading summary...</p> : null}
      {!isLoading && error ? <p className="notice notice--warning">{error}</p> : null}

      {!isLoading && details ? (
        <dl className="details-list">
          {rows.map(([key, label]) => (
            <div className="details-list__row" key={key}>
              <dt>{label}</dt>
              <dd>{formatValue(details[key])}</dd>
            </div>
          ))}
          <div className="details-list__row">
            <dt>Source pages</dt>
            <dd>
              {details.source_pages.length
                ? details.source_pages.join(", ")
                : "Not found"}
            </dd>
          </div>
        </dl>
      ) : null}
    </section>
  );
}

function formatValue(value: FinancialDetails[keyof FinancialDetails]) {
  if (Array.isArray(value)) {
    return value.length ? value.join(", ") : "Not found";
  }
  return value || "Not found";
}
