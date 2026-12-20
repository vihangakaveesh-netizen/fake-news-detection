export type TokenDirection = "real" | "fake";

export interface TopToken {
  token: string;
  impact: number;
  direction: TokenDirection;
}

export interface PredictResult {
  prediction: number;
  label: "Real" | "Fake";
  prob_real: number;
  prob_fake: number;
  confidence: number;
  inference_ms: number;
  mode: string;
  top_tokens: TopToken[];
}

export interface UrlPredictResult extends PredictResult {
  source_url: string;
  extracted_chars: number;
  excerpt: string;
}

export interface BatchItem extends PredictResult {
  text: string;
}

export interface BatchSummary {
  total: number;
  real_count: number;
  fake_count: number;
  avg_confidence: number;
  total_ms: number;
}

export interface BatchResponse {
  results: BatchItem[];
  summary: BatchSummary;
  mode: string;
}

export interface Benchmark {
  model: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
}

export interface Telemetry {
  total_predictions: number;
  p50_ms: number;
  p95_ms: number;
}

export interface MetricsResponse {
  benchmarks: Benchmark[];
  active_mode: string;
  telemetry: Telemetry;
}
