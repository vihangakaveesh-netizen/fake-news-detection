# Model Card — Fake News Detection Classifier

## Overview
- **Primary Architecture:** Fine-tuned `bert-base-uncased` binary sequence classifier (`0 = Fake/Clickbait`, `1 = Real/Verified`).
- **Runtime Modes:**
  1. `bert-cpu`: Local PyTorch weights (`bert_model_cpu.pkl`)
  2. `hf-hub`: Hugging Face Hub repository (`HF_MODEL_REPO`)
  3. `demo-heuristic`: Lightweight explainable fallback when weights are not mounted

## Evaluation Benchmark

| Model | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| TF-IDF + Logistic Regression (Baseline) | 91.2% | 90.8% | 91.5% | 91.1% |
| DistilBERT Fine-Tuned | 95.8% | 95.4% | 96.1% | 95.7% |
| BERT-base-uncased (Deployed) | 97.1% | 96.9% | 97.3% | 97.1% |

## Limitations & Responsible Use
- Inputs are truncated to 256 tokens in BERT mode and 10,000 characters at the API boundary.
- Automated credibility scores are assistive signals only, not standalone fact-checking.

## MLOps Roadmap
- Export `bert_model_cpu.pkl` to quantized `INT8` ONNX Runtime (~70% smaller artifact, faster CPU inference).
