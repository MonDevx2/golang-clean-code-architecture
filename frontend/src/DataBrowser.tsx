import { useEffect, useState } from "react";

import { ApiError, type DataList, getData } from "./api";
import { formatDate } from "./format";

const ENTITIES = [
  { slug: "users", label: "Users" },
  { slug: "user-tokens", label: "Sessions" },
  { slug: "user-permissions", label: "Permissions" },
];
const PAGE_SIZE = 10;

export function DataBrowser({ onSessionEnded }: { onSessionEnded: (notice: string) => void }) {
  const [query, setQuery] = useState({ slug: ENTITIES[0].slug, page: 1 });
  const [result, setResult] = useState<DataList | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    setError(null);
    getData(query.slug, query.page, PAGE_SIZE)
      .then((data) => {
        if (!stale) setResult(data);
      })
      .catch((reason: Error) => {
        if (stale) return;
        if (reason instanceof ApiError && reason.status === 401) onSessionEnded(reason.message);
        else setError(reason.message);
      });
    return () => {
      stale = true;
    };
  }, [query, onSessionEnded]);

  function open(slug: string) {
    setResult(null);
    setQuery({ slug, page: 1 });
  }

  return (
    <section>
      <h2>Data</h2>
      <nav aria-label="Entities">
        {ENTITIES.map(({ slug, label }) => (
          <button
            key={slug}
            className="tab"
            aria-current={slug === query.slug ? "page" : undefined}
            onClick={() => open(slug)}
          >
            {label}
          </button>
        ))}
      </nav>
      {error ? (
        <div className="empty">
          <p role="alert">{error}</p>
          <button onClick={() => setQuery({ ...query })}>Try again</button>
        </div>
      ) : !result ? (
        <p className="empty">Loading…</p>
      ) : result.total_data === 0 ? (
        <p className="empty">No records yet.</p>
      ) : (
        <>
          <Table result={result} />
          <footer>
            <span>
              Page {result.page} of {result.total_page} · {result.total_data} records
            </span>
            <button
              className="secondary"
              disabled={query.page <= 1}
              onClick={() => setQuery({ ...query, page: query.page - 1 })}
            >
              Previous
            </button>
            <button
              className="secondary"
              disabled={query.page >= result.total_page}
              onClick={() => setQuery({ ...query, page: query.page + 1 })}
            >
              Next
            </button>
          </footer>
        </>
      )}
    </section>
  );
}

// Columns come from the schema the API sends, so new entities need no code here.
function Table({ result }: { result: DataList }) {
  const { fields } = result.data_schema;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {fields.map(({ name }) => (
              <th key={name}>{name.replaceAll("_", " ")}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {result.data.map((row) => (
            <tr key={String(row.id)}>
              {fields.map(({ name, type }) => (
                <td key={name}>
                  {type === "datetime" ? formatDate(String(row[name])) : String(row[name] ?? "")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
