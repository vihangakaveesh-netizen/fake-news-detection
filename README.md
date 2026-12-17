# Fake News Detection Web Application

A small web app that classifies a news article as real or fake with a fine-tuned BERT model. A Flask API serves the model, and a single-page HTML form calls it.

## How it works

1. You paste article text into `index.html` and press **Predict**.
2. The page sends `POST http://127.0.0.1:5000/predict` with `{ "text": "..." }`.
3. `app.py` tokenizes the text (max 256 tokens), runs the BERT classifier on the CPU, and applies softmax.
4. The API returns the predicted class and the probability that the article is real. The page shows "Real" or "Fake" with the confidence.

### API

`POST /predict`

Request:

```json
{ "text": "Article text to classify" }
```

Response:

```json
{ "prediction": 1, "prob_real": 0.93 }
```

`prediction` is `1` for real and `0` for fake. An empty `text` returns HTTP 400 with `{ "error": "No text provided" }`.

## Model file (required, not in this repository)

`bert_model_cpu.pkl` is about 418 MB, which is above GitHub's 100 MB file limit, so it is **not committed**. Put it in the project root next to `app.py` before starting the server. `bert_tokenizer.pkl` is included.

If you have to rebuild the model, fine-tune a BERT sequence classifier on a fake-news dataset (two labels, 0 = fake and 1 = real), save the whole model object with `torch.save`, and name the file `bert_model_cpu.pkl`.

## Setup

Prerequisites: Python 3.9 or later.

```bash
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py                  # API on http://127.0.0.1:5000
```

Then open `index.html` in a browser.

## Security notes

- `app.py` loads the model with `torch.load(..., weights_only=False)` and the tokenizer with `joblib.load`. Both use pickle, which can run arbitrary code when loading. Only load files you created or trust.
- The server runs with `debug=True`. Turn it off before exposing the API on a network.
- CORS is open to all origins.

## Limitations

- The classifier only learns patterns from its training data. It is not a fact-checker, and its result is a hint, not a verdict.
- Input is truncated to 256 tokens.
