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

Explainable NLP credibility classifier built with **PyTorch / Hugging Face Transformers** and **Flask**, packaged for **Hugging Face Spaces (Docker SDK, 16 GB RAM Free CPU)**.

## Features

- **BERT CPU Inference + Hub Support:** Loads `bert_model_cpu.pkl` locally or any Hugging Face model via `HF_MODEL_REPO`, with an automatic explainable fallback mode when weights are not mounted.
- **Token-Level Explainability:** Highlights influential credibility vs. clickbait/hoax signal tokens alongside probability scores.
- **Model Evaluation Benchmark (`/metrics`):** Compares TF-IDF + Logistic Regression baseline against fine-tuned DistilBERT and BERT.
- **Interactive UI (`GET /`):** Includes 1-click Real and Fake news sample loaders.

## Quick Start (Docker)

```bash
docker compose up --build
```

Open `http://localhost:7860`.

## Free Deployment (Hugging Face Spaces)

1. Create a new **Docker Space** on Hugging Face (`CPU basic - 16 GB RAM`, free).
2. Connect/push this repository (the YAML frontmatter above configures `sdk: docker` and `app_port: 7860` automatically).
3. Optionally set `HF_MODEL_REPO` in Space Variables to load hosted fine-tuned BERT weights.
