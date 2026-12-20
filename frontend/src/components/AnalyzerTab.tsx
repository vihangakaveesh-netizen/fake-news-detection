import { useState } from "react";
import { predictText } from "../api";
import { errorText } from "../format";
import type { PredictResult } from "../types";
import { ResultCard } from "./ResultCard";

const PRESETS: ReadonlyArray<{ kind: string; text: string }> = [
  {
    kind: "Credible news",
    text: "According to a report published by the Central Bank and university researchers, inflation declined by 2.4 percent in the third quarter based on official Ministry of Finance data.",
  },
  {
    kind: "Sensational / clickbait",
    text: "SHOCKING HOAX EXPOSED!! Secret miracle cure banned by officials, unbelievable conspiracy confirmed by anonymous aliens!!",
  },
  {
    kind: "Ambiguous claim",
    text: "Breaking: new study says a popular daily habit may change how people sleep, experts say more data is needed.",
  },
];

interface AnalyzerTabProps {
  onScored: () => void;
}

export function AnalyzerTab({ onScored }: AnalyzerTabProps) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<PredictResult | null>(null);
  const [analyzed, setAnalyzed] = useState("");

  async function analyze(input: string) {
    const clean = input.trim();
    if (!clean) {
      setError("Enter some text or pick a sample first.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      setResult(await predictText(clean));
      setAnalyzed(clean);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
      onScored();
    }
  }

  return (
    <div className="stack">
      <section className="card">
        <h2>Try a sample headline</h2>
        <div className="presets">
          {PRESETS.map((p) => (
            <button
              key={p.kind}
              type="button"
              className="ghost preset"
              disabled={busy}
              onClick={() => {
                setText(p.text);
                void analyze(p.text);
              }}
            >
              <small>{p.kind}</small>
              {p.text}
            </button>
          ))}
        </div>
      </section>

      <section className="card stack">
        <label htmlFor="newsText">
          <strong>Article or headline text</strong>
        </label>
        <textarea
          id="newsText"
          maxLength={10000}
          value={text}
          placeholder="Paste a news headline or article body here…"
          onChange={(e) => setText(e.target.value)}
        />
        <div className="actions">
          <button type="button" disabled={busy} onClick={() => void analyze(text)}>
            {busy ? "Analyzing…" : "Analyze credibility"}
          </button>
        </div>
        <div className="error" role="alert">
          {error}
        </div>
      </section>

      {result ? <ResultCard result={result} analyzedText={analyzed} /> : null}
    </div>
  );
}
