import type { ImportResponse } from "./lib/types";

export async function importCsv(file: File): Promise<ImportResponse> {
  const form = new FormData();
  form.append("file", file);

  const res = await fetch("/api/import/csv", {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`Import failed (${res.status}): ${text}`);
  }

  return (await res.json()) as ImportResponse;
}

