import { pct } from "../format";
import type { PredictResult } from "../types";
import { Gauge } from "./Gauge";
import { HighlightedText } from "./HighlightedText";

interface ResultCardProps {
  result: PredictResult;
  analyzedText: string;
  sourceUrl?: string;
  extractedChars?: number;
}

export function ResultCard({ result, analyzedText, sourceUrl, extractedChars }: ResultCardProps) {
  const isReal = result.prediction === 1;

  return (
    <section className="card" aria-live="polite">
      <div className="row">
        <h2 className="no-margin">{isReal ? "Likely real news" : "Likely fake / clickbait"}</h2>
        <span className="badge">{pct(result.confidence)}% confidence</span>
      </div>

      <Gauge probReal={result.prob_real} probFake={result.prob_fake} />

      <p className="muted">
        Latency: {result.inference_ms} ms · Mode: {result.mode}
      </p>
      {sourceUrl ? (
        <p className="muted">
          Source: {sourceUrl}
          {extractedChars !== undefined ? ` · ${extractedChars} characters extracted` : ""}
        </p>
      ) : null}

      <strong>Top influential tokens</strong>
      <HighlightedText text={analyzedText} tokens={result.top_tokens} />
      <div className="tokens">
        {result.top_tokens.length > 0 ? (
          result.top_tokens.map((t) => (
            <span key={t.token} className={`token ${t.direction}`}>
              {t.token} · {t.direction} ({t.impact})
            </span>
          ))
        ) : (
          <span className="muted">No strong lexicon trigger tokens detected.</span>
        )}
      </div>
    </section>
  );
}
