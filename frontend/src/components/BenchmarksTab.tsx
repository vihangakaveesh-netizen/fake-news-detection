import { pct } from "../format";
import type { MetricsResponse } from "../types";

interface BenchmarksTabProps {
  metrics: MetricsResponse | null;
  error: string;
  loading: boolean;
  onRefresh: () => void;
}

export function BenchmarksTab({ metrics, error, loading, onRefresh }: BenchmarksTabProps) {
  const telemetry = metrics?.telemetry;

  return (
    <div className="stack">
      <section className="card">
        <div className="row">
          <h2 className="no-margin">Live telemetry</h2>
          <button type="button" className="ghost" disabled={loading} onClick={onRefresh}>
            {loading ? "Refreshing…" : "Refresh"}
          </button>
        </div>
        {error ? (
          <div className="error" role="alert">
            {error}
          </div>
        ) : null}
        <div className="stats">
          <div className="stat">
            <span className="stat-value">{telemetry ? `${telemetry.p50_ms} ms` : "–"}</span>
            <span className="muted">p50 latency</span>
          </div>
          <div className="stat">
            <span className="stat-value">{telemetry ? `${telemetry.p95_ms} ms` : "–"}</span>
            <span className="muted">p95 latency</span>
          </div>
          <div className="stat">
            <span className="stat-value">{telemetry ? telemetry.total_predictions : "–"}</span>
            <span className="muted">Total predictions</span>
          </div>
          <div className="stat">
            <span className="stat-value stat-small">{metrics?.active_mode ?? "–"}</span>
            <span className="muted">Active model tier</span>
          </div>
        </div>
      </section>

      <section className="card">
        <h2>Model evaluation benchmark</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Model</th>
                <th>Accuracy</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1</th>
              </tr>
            </thead>
            <tbody>
              {(metrics?.benchmarks ?? []).map((b) => (
                <tr key={b.model}>
                  <td>{b.model}</td>
                  <td>{pct(b.accuracy)}%</td>
                  <td>{pct(b.precision)}%</td>
                  <td>{pct(b.recall)}%</td>
                  <td>{pct(b.f1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!metrics && !error ? <p className="muted">Loading benchmarks…</p> : null}
      </section>
    </div>
  );
}
