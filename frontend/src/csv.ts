import type { BatchItem } from "./types";

const TEXT_COLUMN_NAMES = ["text", "headline", "claim", "title", "article", "content"];

/** Minimal RFC 4180 style parser: handles quoted fields, escaped quotes and CRLF. */
export function parseCsv(input: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let inQuotes = false;

  for (let i = 0; i < input.length; i++) {
    const ch = input[i];
    if (inQuotes) {
      if (ch === '"') {
        if (input[i + 1] === '"') {
          field += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else {
        field += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && input[i + 1] === "\n") i++;
      row.push(field);
      field = "";
      rows.push(row);
      row = [];
    } else {
      field += ch;
    }
  }
  if (field !== "" || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  return rows.filter((r) => r.some((cell) => cell.trim() !== ""));
}

/** Extracts one claim per row. Uses a named text column when a header row exists, else column 0. */
export function extractClaims(csv: string): string[] {
  const rows = parseCsv(csv);
  if (rows.length === 0) return [];

  const header = rows[0].map((cell) => cell.trim().toLowerCase());
  const namedIndex = header.findIndex((cell) => TEXT_COLUMN_NAMES.includes(cell));
  const column = namedIndex >= 0 ? namedIndex : 0;
  const body = namedIndex >= 0 ? rows.slice(1) : rows;

  return body
    .map((r) => (r[column] ?? "").replace(/\s+/g, " ").trim())
    .filter((cell) => cell !== "");
}

/** Neutralizes spreadsheet formula injection and quotes the value. */
function csvCell(value: unknown): string {
  let s = String(value ?? "");
  if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return `"${s.replace(/"/g, '""')}"`;
}

export function batchResultsToCsv(results: BatchItem[]): string {
  const header = "text,label,prob_real,confidence,inference_ms";
  const rows = results.map((r) =>
    [csvCell(r.text), csvCell(r.label), r.prob_real, r.confidence, r.inference_ms].join(","),
  );
  return [header, ...rows].join("\n");
}

export function downloadTextFile(filename: string, content: string, mime = "text/csv"): void {
  const blob = new Blob([content], { type: `${mime};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
