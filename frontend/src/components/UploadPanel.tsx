import React from "react";

type Props = {
  onImport: (file: File) => Promise<void>;
  isLoading: boolean;
  error?: string | null;
};

export default function UploadPanel({ onImport, isLoading, error }: Props) {
  const [file, setFile] = React.useState<File | null>(null);

  return (
    <div className="panel">
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        <div>
          <div style={{ fontWeight: 650, marginBottom: 6 }}>Import collection CSV</div>
          <div className="muted" style={{ fontSize: 13 }}>
            Required columns: <b>Card Name</b>, <b>Quantity</b>. Optional: <b>Set Code</b>, <b>Collector Number</b>.
          </div>
        </div>

        <input
          className="input"
          type="file"
          accept=".csv,text/csv"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />

        <div className="row">
          <button
            className="btn primary"
            disabled={!file || isLoading}
            onClick={async () => {
              if (!file) return;
              await onImport(file);
            }}
          >
            {isLoading ? "Importing…" : "Import"}
          </button>
          <div className="muted" style={{ fontSize: 12 }}>
            Tip: try `mtg-collector/examples/sample_collection.csv`
          </div>
        </div>

        {error ? <div className="error">{error}</div> : null}
      </div>
    </div>
  );
}

