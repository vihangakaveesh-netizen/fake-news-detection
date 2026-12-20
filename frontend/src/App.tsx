import { useCallback, useEffect, useState } from "react";
import { getMetrics } from "./api";
import { AnalyzerTab } from "./components/AnalyzerTab";
import { BatchTab } from "./components/BatchTab";
import { BenchmarksTab } from "./components/BenchmarksTab";
import { UrlTab } from "./components/UrlTab";
import { errorText } from "./format";
import type { MetricsResponse } from "./types";

type TabId = "analyzer" | "url" | "batch" | "benchmarks";

const TABS: ReadonlyArray<{ id: TabId; label: string }> = [
  { id: "analyzer", label: "Article Analyzer" },
  { id: "url", label: "URL Fact-Checker" },
  { id: "batch", label: "Batch CSV" },
  { id: "benchmarks", label: "Benchmarks & Telemetry" },
];

export default function App() {
  const [active, setActive] = useState<TabId>("analyzer");
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [metricsError, setMetricsError] = useState("");
  const [metricsLoading, setMetricsLoading] = useState(false);

  const refreshMetrics = useCallback(async () => {
    setMetricsLoading(true);
    try {
      setMetrics(await getMetrics());
      setMetricsError("");
    } catch (err) {
      setMetricsError(errorText(err));
    } finally {
      setMetricsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshMetrics();
  }, [refreshMetrics]);

  const onScored = useCallback(() => {
    void refreshMetrics();
  }, [refreshMetrics]);

  return (
    <main className="container">
      <header className="card">
        <div className="row">
          <div>
            <h1>Fake News Detection</h1>
            <p className="muted no-margin">NLP credibility scoring with token-level explainability</p>
          </div>
          <div className="badges" aria-live="polite">
            <span className="badge">
              Model tier: {metrics ? metrics.active_mode : metricsError ? "unavailable" : "checking…"}
            </span>
            <span className="badge">p50: {metrics ? `${metrics.telemetry.p50_ms} ms` : "–"}</span>
            <span className="badge">p95: {metrics ? `${metrics.telemetry.p95_ms} ms` : "–"}</span>
          </div>
        </div>
      </header>

      <div className="tabs" role="tablist" aria-label="Analysis tools">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            id={`tab-${tab.id}`}
            type="button"
            role="tab"
            className={`tab ${active === tab.id ? "active" : ""}`}
            aria-selected={active === tab.id}
            aria-controls={`panel-${tab.id}`}
            onClick={() => setActive(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div id="panel-analyzer" role="tabpanel" aria-labelledby="tab-analyzer" hidden={active !== "analyzer"}>
        <AnalyzerTab onScored={onScored} />
      </div>
      <div id="panel-url" role="tabpanel" aria-labelledby="tab-url" hidden={active !== "url"}>
        <UrlTab onScored={onScored} />
      </div>
      <div id="panel-batch" role="tabpanel" aria-labelledby="tab-batch" hidden={active !== "batch"}>
        <BatchTab onScored={onScored} />
      </div>
      <div id="panel-benchmarks" role="tabpanel" aria-labelledby="tab-benchmarks" hidden={active !== "benchmarks"}>
        <BenchmarksTab
          metrics={metrics}
          error={metricsError}
          loading={metricsLoading}
          onRefresh={() => void refreshMetrics()}
        />
      </div>
    </main>
  );
}
