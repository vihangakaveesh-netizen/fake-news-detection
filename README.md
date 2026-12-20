---
title: Fake News Detection
emoji: 📰
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Fake News Detection Web Application

**Paste an article, a URL or a CSV batch and get a fake/real credibility score with the tokens that drove it, served from one Docker container on Hugging Face Spaces.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-gunicorn-000000?logo=flask&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-CPU-EE4C2C?logo=pytorch&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Transformers-BERT-FFD21E?logo=huggingface&logoColor=black)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-HF_Spaces-2496ED?logo=docker&logoColor=white)

> **Live Demo:** Deploying Soon (Hugging Face Docker Space, port `7860`). A sleeping Space may take about 30 seconds to start.

## Quick Evaluation (no login)

| Tab | 1-click action | What you see |
|---|---|---|
| **Article Analyzer** | Sample buttons: *Credible news*, *Sensational / clickbait*, *Ambiguous claim* | Label, real/fake probabilities, confidence, top influential tokens |
| **URL Fact-Checker** | Paste a public article URL | Text extracted from `<p>` tags, then scored |
| **Batch CSV** | Upload a `.csv` (up to 50 rows, 1 MB) or paste lines | Per-row results, real/fake charts, downloadable results CSV |
| **Benchmarks & Telemetry** | Opens automatically | Baseline vs. DistilBERT vs. BERT metrics, live p50/p95 latency |

The header shows the active **model tier** (`hf-hub`, `bert-cpu` or `demo-heuristic`).

## Architecture

```mermaid
flowchart LR
    subgraph Space["Hugging Face Docker Space :7860 (single container)"]
        SPA["React 19 + TS SPA<br/>frontend/dist (built in stage 1)"]
        API["Flask + gunicorn<br/>app.py"]
        subgraph Loader["3-tier model loader"]
            T1["1. hf-hub<br/>HF_MODEL_REPO"]
            T2["2. bert-cpu<br/>bert_model_cpu.pkl"]
            T3["3. demo-heuristic<br/>weighted keyword fallback"]
        end
    end
    HUB[("Hugging Face Hub")]
    WEB["Public article URL"]
    User["Browser"] -->|"GET /"| SPA
    SPA -->|"/predict, /predict/url,<br/>/predict/batch, /metrics"| API
    API --> T1
    T1 -.->|load fails| T2
    T2 -.->|weights missing| T3
    T1 --> HUB
    API -->|"SSRF-guarded fetch<br/>(public IPs only, pinned)"| WEB
```

## Key Engineering Decisions & Trade-offs

- **3-tier model loader so the demo never breaks.** The app tries `HF_MODEL_REPO`, then local BERT weights, then a keyword heuristic. The BERT weight files are not committed to Git, so a fresh Space with no weights still runs. Honest note: in `demo-heuristic` mode the scores come from a hand-weighted word list, not BERT, and the UI shows the active tier so nobody mistakes one for the other.
- **Benchmark numbers are static.** The `/metrics` benchmark table (BERT F1 0.971, DistilBERT 0.957, TF-IDF baseline 0.911) is recorded from offline evaluation and documented in [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md); it is not recomputed at runtime. Latency telemetry (p50/p95 over the last 500 predictions) is live.
- **Explainability is approximate.** Top tokens come from the same credibility/clickbait lexicon in every mode, not from BERT attention. It is a readable signal, not a faithful explanation of the transformer.
- **One container serves SPA and API.** A multi-stage Dockerfile builds the React app with Node 20, then copies `dist/` into the Python 3.11 image running as a non-root user. No CORS setup or second host is needed. The legacy `index.html` is served if no build exists.
- **URL fetching is locked down.** `/predict/url` allows only http/https, resolves the host and rejects non-public IPs, pins the connection to the validated IP (blocking DNS rebinding), re-validates each of up to 3 redirects, and caps the body at 1 MB.

## Local Quick Start

```bash
docker compose up --build        # http://localhost:7860 (mounts local weights if present)
# Frontend dev server with hot reload (proxies API calls to :7860):
cd frontend && npm install && npm run dev
```

## API & Observability Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | `status`, active `mode`, `model_loaded` (Docker `HEALTHCHECK` uses it) |
| `GET /metrics` | Benchmarks, active mode, total predictions, p50/p95 latency (JSON) |
| `POST /predict` | `{"text": "..."}` (truncated to 10,000 chars, 256 tokens in BERT mode) |
| `POST /predict/url` | `{"url": "https://..."}` |
| `POST /predict/batch` | `{"texts": [...]}`, max 50 items |

## Tests

```bash
python -m unittest discover -s tests -v
cd frontend && npm run build
```

## Free Deployment (Hugging Face Spaces)

1. Create a **Docker Space** (`CPU basic`, free).
2. Push this repository. The YAML frontmatter at the top of this file sets `sdk: docker` and `app_port: 7860`.
3. Optionally set `HF_MODEL_REPO` in Space variables to load hosted fine-tuned BERT weights.
