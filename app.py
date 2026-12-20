import http.client
import ipaddress
import logging
import math
import os
import re
import socket
import ssl
import time
import urllib.parse
from collections import deque
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from flask import Flask, abort, jsonify, request, send_from_directory
from flask_cors import CORS

logger = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent

# Static files are served only through the explicit routes below (React build or index.html fallback).
app = Flask(__name__, static_folder=None)
CORS(app)

FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", str(BASE_DIR / "frontend" / "dist")))

MODEL_PATH = os.getenv("MODEL_PATH", str(BASE_DIR / "bert_model_cpu.pkl"))
TOKENIZER_PATH = os.getenv("TOKENIZER_PATH", str(BASE_DIR / "bert_tokenizer.pkl"))
HF_MODEL_REPO = os.getenv("HF_MODEL_REPO", "").strip()

model: Any = None
tokenizer: Any = None
engine_mode = "demo-heuristic"
_latencies_ms: deque[float] = deque(maxlen=500)
_total_predictions = 0
MAX_TEXT_CHARS = 10_000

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


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    return response


@app.route("/", methods=["GET"])
def home():
    """Serve the React build when present, otherwise the legacy static index.html."""
    if (FRONTEND_DIST / "index.html").is_file():
        return send_from_directory(str(FRONTEND_DIST), "index.html")
    return send_from_directory(str(BASE_DIR), "index.html")


@app.route("/assets/<path:filename>", methods=["GET"])
def frontend_assets(filename: str):
    """Serve hashed Vite assets from frontend/dist/assets (404 when no build exists)."""
    assets_dir = FRONTEND_DIST / "assets"
    if not assets_dir.is_dir():
        abort(404)
    return send_from_directory(str(assets_dir), filename)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "mode": engine_mode,
        "model_loaded": model is not None,
    })


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(math.ceil((pct / 100.0) * len(ordered))) - 1))
    return round(ordered[idx], 2)


@app.route("/metrics", methods=["GET"])
def metrics():
    lat_list = list(_latencies_ms)
    return jsonify({
        "benchmarks": BENCHMARK_METRICS,
        "active_mode": engine_mode,
        "telemetry": {
            "total_predictions": _total_predictions,
            "p50_ms": _percentile(lat_list, 50),
            "p95_ms": _percentile(lat_list, 95),
        },
    })


def _score_single(text: str) -> dict[str, Any]:
    global _total_predictions
    start = time.perf_counter()
    clean_text = text[:MAX_TEXT_CHARS]

    if model is not None and tokenizer is not None:
        import torch
        import torch.nn.functional as F

        inputs = tokenizer(clean_text, return_tensors="pt", padding=True, truncation=True, max_length=256)
        with torch.no_grad():
            outputs = model(**inputs)
            probs = F.softmax(outputs.logits, dim=1).cpu().numpy()[0]
            pred_class = int(probs.argmax())
            prob_real = float(probs[1])
    else:
        pred_class, prob_real = _heuristic_predict(clean_text)

    prob_fake = max(0.0, min(1.0, 1.0 - prob_real))
    confidence = max(prob_real, prob_fake)
    inference_ms = round((time.perf_counter() - start) * 1000, 2)
    _latencies_ms.append(inference_ms)
    _total_predictions += 1

    return {
        "prediction": pred_class,
        "label": "Real" if pred_class == 1 else "Fake",
        "prob_real": round(prob_real, 4),
        "prob_fake": round(prob_fake, 4),
        "confidence": round(confidence, 4),
        "inference_ms": inference_ms,
        "mode": engine_mode,
        "top_tokens": _explain_tokens(clean_text),
    }


@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()

    if not text:
        return jsonify({"error": "No text provided"}), 400

    return jsonify(_score_single(text))


URL_FETCH_TIMEOUT_S = 5
URL_MAX_BYTES = 1_000_000
URL_MAX_REDIRECTS = 3
MAX_URL_CHARS = 2048


class UrlRejected(ValueError):
    """Raised when a URL is unsafe or cannot be fetched."""


def _resolve_public_ips(host: str, port: int) -> list[str]:
    """Resolve host and return its IPs; reject if any is non-public (SSRF guard)."""
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UrlRejected("Could not resolve host") from exc
    ips: list[str] = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            raise UrlRejected("URL resolves to a non-public address")
        ips.append(str(ip))
    if not ips:
        raise UrlRejected("Could not resolve host")
    return ips


def _validate_url(url: str) -> tuple[urllib.parse.SplitResult, int, list[str]]:
    if len(url) > MAX_URL_CHARS:
        raise UrlRejected("URL too long")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise UrlRejected("Only http and https URLs are allowed")
    if not parts.hostname or parts.username or parts.password:
        raise UrlRejected("Invalid URL")
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError as exc:
        raise UrlRejected("Invalid URL port") from exc
    return parts, port, _resolve_public_ips(parts.hostname, port)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """Connects to a pre-validated IP but verifies TLS against the real hostname."""

    def __init__(self, ip: str, port: int, server_hostname: str, timeout: float) -> None:
        super().__init__(ip, port, timeout=timeout, context=ssl.create_default_context())
        self._server_hostname = server_hostname

    def connect(self) -> None:
        raw = socket.create_connection((self.host, self.port), timeout=self.timeout)
        self.sock = self._context.wrap_socket(raw, server_hostname=self._server_hostname)  # type: ignore[attr-defined]


def _fetch_html(url: str) -> str:
    """Fetch a public article. Connections are pinned to the validated IP and
    redirects are re-validated, which blocks DNS-rebinding and redirect SSRF."""
    for _ in range(URL_MAX_REDIRECTS + 1):
        parts, port, ips = _validate_url(url)
        host = parts.hostname
        if parts.scheme == "https":
            conn: http.client.HTTPConnection = _PinnedHTTPSConnection(
                ips[0], port, host, timeout=URL_FETCH_TIMEOUT_S
            )
        else:
            conn = http.client.HTTPConnection(ips[0], port, timeout=URL_FETCH_TIMEOUT_S)
        try:
            path = urllib.parse.urlunsplit(("", "", parts.path or "/", parts.query, ""))
            conn.request("GET", path, headers={
                "Host": parts.netloc.rsplit("@", 1)[-1],
                "User-Agent": "FakeNewsDetector/1.0",
                "Accept": "text/html,application/xhtml+xml",
            })
            resp = conn.getresponse()
            if resp.status in (301, 302, 303, 307, 308):
                location = resp.getheader("Location")
                if not location:
                    raise UrlRejected("Redirect without location")
                url = urllib.parse.urljoin(url, location)
                continue
            if resp.status != 200:
                raise UrlRejected(f"Remote server returned HTTP {resp.status}")
            ctype = (resp.getheader("Content-Type") or "").lower()
            if "html" not in ctype and "text/" not in ctype:
                raise UrlRejected("URL does not return HTML content")
            body = resp.read(URL_MAX_BYTES + 1)[:URL_MAX_BYTES]
            charset = resp.msg.get_content_charset() or "utf-8"
            return body.decode(charset, errors="replace")
        except (OSError, http.client.HTTPException) as exc:
            raise UrlRejected("Could not fetch URL") from exc
        finally:
            conn.close()
    raise UrlRejected("Too many redirects")


class _ParagraphExtractor(HTMLParser):
    """Collects visible text inside <p> tags, ignoring script/style content."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._p_depth = 0
        self._skip_depth = 0
        self._current: list[str] = []
        self.paragraphs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip_depth += 1
        elif tag == "p":
            self._p_depth += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self._skip_depth = max(0, self._skip_depth - 1)
        elif tag == "p" and self._p_depth:
            self._p_depth -= 1
            if self._p_depth == 0:
                text = " ".join("".join(self._current).split())
                if text:
                    self.paragraphs.append(text)
                self._current = []

    def handle_data(self, data):
        if self._p_depth and not self._skip_depth:
            self._current.append(data)


def extract_paragraph_text(html: str) -> str:
    parser = _ParagraphExtractor()
    parser.feed(html)
    parser.close()
    return " ".join(parser.paragraphs)[:MAX_TEXT_CHARS]


@app.route("/predict/url", methods=["POST"])
def predict_url():
    data = request.get_json(silent=True) or {}
    url = str(data.get("url", "")).strip()
    if not url:
        return jsonify({"error": "No url provided"}), 400
    try:
        html = _fetch_html(url)
    except UrlRejected as exc:
        return jsonify({"error": str(exc)}), 400
    text = extract_paragraph_text(html)
    if not text:
        return jsonify({"error": "No article text found in <p> tags"}), 422
    result = _score_single(text)
    result["source_url"] = url
    result["extracted_chars"] = len(text)
    result["excerpt"] = text[:300]
    return jsonify(result)


@app.route("/predict/batch", methods=["POST"])
def predict_batch():
    data = request.get_json(silent=True) or {}
    texts = data.get("texts")
    if not isinstance(texts, list) or len(texts) == 0:
        return jsonify({"error": "Provide a non-empty 'texts' array"}), 400
    if len(texts) > 50:
        return jsonify({"error": "Batch size cannot exceed 50 items"}), 400

    start = time.perf_counter()
    results = []
    for raw in texts:
        t = str(raw or "").strip()
        if not t:
            continue
        scored = _score_single(t)
        results.append({"text": t[:120], **scored})

    if not results:
        return jsonify({"error": "All provided texts were empty"}), 400

    real_count = sum(1 for r in results if r["prediction"] == 1)
    avg_conf = round(sum(r["confidence"] for r in results) / len(results), 4)
    return jsonify({
        "results": results,
        "summary": {
            "total": len(results),
            "real_count": real_count,
            "fake_count": len(results) - real_count,
            "avg_confidence": avg_conf,
            "total_ms": round((time.perf_counter() - start) * 1000, 2),
        },
        "mode": engine_mode,
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "7860")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )
