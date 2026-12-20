import { useState } from "react";
import type { ChangeEvent } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { predictBatch } from "../api";
import { batchResultsToCsv, downloadTextFile, extractClaims } from "../csv";
import { errorText, pct } from "../format";
import type { BatchResponse } from "../types";

const MAX_BATCH = 50;
const MAX_FILE_BYTES = 1_000_000;
const REAL_COLOR = "#16a34a";
const FAKE_COLOR = "#dc2626";

interface BatchTabProps {
  onScored: () => void;
}

export function BatchTab({ onScored }: BatchTabProps) {
  const [raw, setRaw] = useState("");
  const [fileName, setFileName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [data, setData] = useState<BatchResponse | null>(null);

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setError("");
    setNotice("");
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setError("Please choose a .csv file.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError("CSV file is too large (limit 1 MB).");
      return;
    }
    try {
      const claims = extractClaims(await file.text());
      if (claims.length === 0) {
        setError("No claims found in the CSV file.");
        return;
      }
      setRaw(claims.join("\n"));
      setFileName(file.name);
      setNotice(`Loaded ${claims.length} claim${claims.length === 1 ? "" : "s"} from ${file.name}.`);
    } catch (err) {
      setError(errorText(err));
    }
  }

  async function run() {
    const lines = raw
      .split(/\r?\n/)
      .map((s) => s.trim())
      .filter(Boolean);
    if (lines.length === 0) {
      setError("Enter at least one claim or upload a CSV file.");
      return;
    }
    const texts = lines.slice(0, MAX_BATCH);
    setBusy(true);
    setError("");
    setNotice(lines.length > MAX_BATCH ? `Only the first ${MAX_BATCH} of ${lines.length} claims were analyzed.` : "");
    try {
      setData(await predictBatch(texts));
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
      onScored();
    }
  }

  const pieData = data
    ? [
        { name: "Real", value: data.summary.real_count },
        { name: "Fake", value: data.summary.fake_count },
      ]
    : [];
  const barData = data
    ? data.results.map((r, i) => ({
        name: `#${i + 1}`,
        realPct: Number(pct(r.prob_real)),
        isReal: r.prediction === 1,
      }))
    : [];

  return (
    <div className="stack">
      <section className="card stack">
        <h2 className="no-margin">Batch analysis &amp; CSV export</h2>
        <p className="muted no-margin">
          Upload a .csv (uses a text / headline / claim column, otherwise the first column) or paste one claim per line.
          Up to {MAX_BATCH} items.
        </p>
        <div className="actions">
          <label className="file-btn">
            Upload CSV
            <input type="file" accept=".csv,text/csv" onChange={(e) => void onFile(e)} />
          </label>
          {fileName ? <span className="muted">{fileName}</span> : null}
        </div>
        <label htmlFor="batchText" className="muted">
          Claims (one per line)
        </label>
        <textarea
          id="batchText"
          className="short"
          value={raw}
          placeholder={"Central Bank report confirmed 2.4% inflation drop\nSHOCKING HOAX EXPOSED!! Secret miracle cure!!"}
          onChange={(e) => setRaw(e.target.value)}
        />
        <div className="actions">
          <button type="button" disabled={busy} onClick={() => void run()}>
            {busy ? "Analyzing…" : "Run batch analysis"}
          </button>
          {data ? (
            <button
              type="button"
              className="ghost"
              onClick={() => downloadTextFile("fake-news-batch-results.csv", batchResultsToCsv(data.results))}
            >
              Download scored CSV
            </button>
          ) : null}
        </div>
        {notice ? <div className="muted">{notice}</div> : null}
        <div className="error" role="alert">
          {error}
        </div>
      </section>

      {data ? (
        <>
          <section className="card" aria-live="polite">
            <h2>Summary</h2>
            <div className="stats">
              <div className="stat">
                <span className="stat-value">{data.summary.total}</span>
                <span className="muted">Scored</span>
              </div>
              <div className="stat">
                <span className="stat-value text-real">{data.summary.real_count}</span>
                <span className="muted">Real</span>
              </div>
              <div className="stat">
                <span className="stat-value text-fake">{data.summary.fake_count}</span>
                <span className="muted">Fake</span>
              </div>
              <div className="stat">
                <span className="stat-value">{pct(data.summary.avg_confidence)}%</span>
                <span className="muted">Avg confidence</span>
              </div>
              <div className="stat">
                <span className="stat-value">{data.summary.total_ms} ms</span>
                <span className="muted">Total time</span>
              </div>
            </div>
          </section>

          <section className="card">
            <h2>Charts</h2>
            <div className="charts">
              <div className="chart">
                <ResponsiveContainer width="100%" height={240}>
                  <PieChart>
                    <Pie data={pieData} dataKey="value" nameKey="name" outerRadius={85} label>
                      <Cell fill={REAL_COLOR} />
                      <Cell fill={FAKE_COLOR} />
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="chart">
                <ResponsiveContainer width="100%" height={240}>
                  <BarChart data={barData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis domain={[0, 100]} unit="%" />
                    <Tooltip />
                    <Bar dataKey="realPct" name="Real probability (%)">
                      {barData.map((d) => (
                        <Cell key={d.name} fill={d.isReal ? REAL_COLOR : FAKE_COLOR} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </section>

          <section className="card">
            <h2>Results</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Claim</th>
                    <th>Label</th>
                    <th>Confidence</th>
                    <th>Latency</th>
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((r, i) => (
                    <tr key={i}>
                      <td>{i + 1}</td>
                      <td>{r.text}</td>
                      <td className={r.prediction === 1 ? "text-real" : "text-fake"}>{r.label}</td>
                      <td>{pct(r.confidence)}%</td>
                      <td>{r.inference_ms} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}
