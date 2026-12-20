import { useState } from "react";
import type { FormEvent } from "react";
import { predictUrl } from "../api";
import { errorText } from "../format";
import type { UrlPredictResult } from "../types";
import { ResultCard } from "./ResultCard";

interface UrlTabProps {
  onScored: () => void;
}

export function UrlTab({ onScored }: UrlTabProps) {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<UrlPredictResult | null>(null);

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const clean = url.trim();
    if (!clean) {
      setError("Enter an article URL first.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      setResult(await predictUrl(clean));
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
      onScored();
    }
  }

  return (
    <div className="stack">
      <section className="card stack">
        <h2 className="no-margin">URL fact-checker</h2>
        <form className="stack" onSubmit={(e) => void onSubmit(e)}>
          <label htmlFor="urlInput">
            <strong>Public article URL</strong>
          </label>
          <div className="url-row">
            <input
              id="urlInput"
              type="url"
              inputMode="url"
              autoComplete="off"
              value={url}
              placeholder="https://example.com/news/article"
              onChange={(e) => setUrl(e.target.value)}
            />
            <button type="submit" disabled={busy}>
              {busy ? "Fetching…" : "Fetch & analyze"}
            </button>
          </div>
        </form>
        <p className="muted no-margin">
          SSRF protection: only public http(s) pages are fetched. Private, loopback and link-local addresses are blocked,
          connections are pinned to the validated IP and redirects are re-validated.
        </p>
        <div className="error" role="alert">
          {error}
        </div>
      </section>

      {result ? (
        <>
          <section className="card">
            <h2>Extracted excerpt</h2>
            <p className="excerpt">{result.excerpt}</p>
          </section>
          <ResultCard
            result={result}
            analyzedText={result.excerpt}
            sourceUrl={result.source_url}
            extractedChars={result.extracted_chars}
          />
        </>
      ) : null}
    </div>
  );
}
