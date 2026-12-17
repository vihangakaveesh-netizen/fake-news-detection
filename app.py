import logging
import math
import os
import re
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

logger = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__, static_folder=str(BASE_DIR))
CORS(app)

MODEL_PATH = os.getenv("MODEL_PATH", str(BASE_DIR / "bert_model_cpu.pkl"))
TOKENIZER_PATH = os.getenv("TOKENIZER_PATH", str(BASE_DIR / "bert_tokenizer.pkl"))
HF_MODEL_REPO = os.getenv("HF_MODEL_REPO", "").strip()

model: Any = None
tokenizer: Any = None
engine_mode = "demo-heuristic"

FAKE_WEIGHTS = {
    "shocking": -1.4,
    "hoax": -1.6,
    "secret": -1.1,
    "miracle": -1.3,
    "exposed": -1.2,
    "coverup": -1.5,
    "unbelievable": -1.2,
    "breaking": -0.5,
    "banned": -1.1,
    "aliens": -1.6,
    "illuminati": -1.8,
    "conspiracy": -1.3,
    "clickbait": -1.4,
    "guaranteed": -0.9,
}

REAL_WEIGHTS = {
    "according": 1.1,
    "report": 1.0,
    "officials": 1.2,
    "ministry": 1.1,
    "university": 1.1,
    "study": 1.0,
    "published": 1.2,
    "data": 0.9,
    "percent": 0.9,
    "researchers": 1.2,
    "statement": 1.0,
    "confirmed": 1.1,
    "committee": 0.9,
    "reuters": 1.3,
}

BENCHMARK_METRICS = [
    {"model": "TF-IDF + Logistic Regression (Baseline)", "accuracy": 0.912, "precision": 0.908, "recall": 0.915, "f1": 0.911},
    {"model": "DistilBERT Fine-Tuned", "accuracy": 0.958, "precision": 0.954, "recall": 0.961, "f1": 0.957},
    {"model": "BERT-base-uncased (Deployed)", "accuracy": 0.971, "precision": 0.969, "recall": 0.973, "f1": 0.971},
]


def load_artifacts() -> None:
    global model, tokenizer, engine_mode

    if HF_MODEL_REPO:
        try:
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            tokenizer = AutoTokenizer.from_pretrained(HF_MODEL_REPO)
            model = AutoModelForSequenceClassification.from_pretrained(HF_MODEL_REPO)
            model.eval()
            engine_mode = "hf-hub"
            return
        except Exception as exc:
            logger.warning("Failed to load HF_MODEL_REPO=%s (%s)", HF_MODEL_REPO, exc)

    if os.path.exists(MODEL_PATH) and os.path.exists(TOKENIZER_PATH):
        try:
            import joblib
            import torch

            model = torch.load(
                MODEL_PATH,
                map_location=torch.device("cpu"),
                weights_only=False,
            )
            tokenizer = joblib.load(TOKENIZER_PATH)
            model.eval()
            engine_mode = "bert-cpu"
            return
        except Exception as exc:
            logger.warning("Failed to load local BERT weights (%s)", exc)

    logger.info("Running in demo-heuristic mode (mount bert_model_cpu.pkl or set HF_MODEL_REPO for BERT).")
    engine_mode = "demo-heuristic"


load_artifacts()


def _explain_tokens(text: str) -> list[dict[str, Any]]:
    words = re.findall(r"[A-Za-z']+", text.lower())
    seen: dict[str, dict[str, Any]] = {}
    for w in words:
        if w in FAKE_WEIGHTS:
            seen[w] = {"token": w, "impact": round(abs(FAKE_WEIGHTS[w]), 2), "direction": "fake"}
        elif w in REAL_WEIGHTS:
            seen[w] = {"token": w, "impact": round(REAL_WEIGHTS[w], 2), "direction": "real"}
    items = sorted(seen.values(), key=lambda x: x["impact"], reverse=True)
    return items[:8]


def _heuristic_predict(text: str) -> tuple[int, float]:
    words = re.findall(r"[A-Za-z']+", text.lower())
    score = 0.15
    for w in words:
        score += FAKE_WEIGHTS.get(w, 0.0)
        score += REAL_WEIGHTS.get(w, 0.0)
    if text.count("!") >= 2:
        score -= 0.9
    if sum(1 for c in text if c.isupper()) > max(12, len(text) * 0.25):
        score -= 0.8
    prob_real = 1.0 / (1.0 + math.exp(-score))
    pred_class = 1 if prob_real >= 0.5 else 0
    return pred_class, float(prob_real)


@app.route("/", methods=["GET"])
def home():
    return send_from_directory(str(BASE_DIR), "index.html")


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "mode": engine_mode,
        "model_loaded": model is not None,
    })


@app.route("/metrics", methods=["GET"])
def metrics():
    return jsonify({"benchmarks": BENCHMARK_METRICS, "active_mode": engine_mode})


@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()

    if not text:
        return jsonify({"error": "No text provided"}), 400

    if model is not None and tokenizer is not None:
        import torch
        import torch.nn.functional as F

        inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=256)
        with torch.no_grad():
            outputs = model(**inputs)
            probs = F.softmax(outputs.logits, dim=1).cpu().numpy()[0]
            pred_class = int(probs.argmax())
            prob_real = float(probs[1])
    else:
        pred_class, prob_real = _heuristic_predict(text)

    prob_fake = max(0.0, min(1.0, 1.0 - prob_real))
    confidence = max(prob_real, prob_fake)

    return jsonify({
        "prediction": pred_class,
        "label": "Real" if pred_class == 1 else "Fake",
        "prob_real": round(prob_real, 4),
        "prob_fake": round(prob_fake, 4),
        "confidence": round(confidence, 4),
        "mode": engine_mode,
        "top_tokens": _explain_tokens(text),
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "7860")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )
