import React from "react";
import UploadPanel from "./components/UploadPanel";
import Dashboard from "./components/Dashboard";
import { importCsv } from "./api";
import type { ImportResponse } from "./lib/types";

export default function App() {
  const [data, setData] = React.useState<ImportResponse | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const doImport = async (file: File) => {
    setLoading(true);
    setError(null);
    try {
      const res = await importCsv(file);
      setData(res);
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <div className="header">
        <div className="title">
          <h1>MTG Collector Analytics</h1>
          <p>Scryfall-enriched collection insights, filters, and charts.</p>
        </div>
        <div className="muted" style={{ fontSize: 12 }}>
          Backend: <code>/api</code>
        </div>
      </div>

      {!data ? (
        <UploadPanel onImport={doImport} isLoading={loading} error={error} />
      ) : (
        <Dashboard data={data} onClear={() => setData(null)} />
      )}
    </div>
  );
}

