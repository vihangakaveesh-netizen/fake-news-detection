import type { BatchResponse, MetricsResponse, PredictResult, UrlPredictResult } from "./types";

// Empty by default so every request uses a relative path (same origin as the Flask server).
const API_BASE: string = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");

function errorMessage(data: unknown, status: number): string {
  if (typeof data === "object" && data !== null && "error" in data) {
    const value = (data as { error: unknown }).error;
    if (typeof value === "string" && value) return value;
  }
  return `Request failed (${status})`;
}

async function handle<T>(res: Response): Promise<T> {
  const data: unknown = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(errorMessage(data, res.status));
  return data as T;
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return handle<T>(res);
}

export async function getMetrics(): Promise<MetricsResponse> {
  const res = await fetch(`${API_BASE}/metrics`);
  return handle<MetricsResponse>(res);
}

export function predictText(text: string): Promise<PredictResult> {
  return postJson<PredictResult>("/predict", { text });
}

export function predictUrl(url: string): Promise<UrlPredictResult> {
  return postJson<UrlPredictResult>("/predict/url", { url });
}

export function predictBatch(texts: string[]): Promise<BatchResponse> {
  return postJson<BatchResponse>("/predict/batch", { texts });
}
