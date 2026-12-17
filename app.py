# Import necessary libraries
import logging
import os
import joblib
import torch
import torch.nn.functional as F
from flask import Flask, request, jsonify
from flask_cors import CORS

logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
CORS(app)

MODEL_PATH = os.getenv("MODEL_PATH", "bert_model_cpu.pkl")
TOKENIZER_PATH = os.getenv("TOKENIZER_PATH", "bert_tokenizer.pkl")

model = None
tokenizer = None


def load_artifacts():
    global model, tokenizer
    if os.path.exists(MODEL_PATH) and os.path.exists(TOKENIZER_PATH):
        model = torch.load(
            MODEL_PATH,
            map_location=torch.device("cpu"),
            weights_only=False,  # allow full object unpickling
        )
        tokenizer = joblib.load(TOKENIZER_PATH)
        model.eval()
    else:
        logger.warning(
            "Model artifacts not found (%s, %s). /predict will return 503 until weights are provided.",
            MODEL_PATH,
            TOKENIZER_PATH,
        )


load_artifacts()


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "model_loaded": model is not None})


# Define prediction route
@app.route('/predict', methods=['POST'])
def predict():
    if model is None or tokenizer is None:
        return jsonify({
            'error': 'Model weights are not loaded on this instance. Provide bert_model_cpu.pkl and bert_tokenizer.pkl.'
        }), 503

    data = request.get_json() or {}
    text = data.get('text', '')

    if not text:
        return jsonify({'error': 'No text provided'}), 400

    # Tokenize input text
    inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=256)

    # Get predictions
    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        probs = F.softmax(logits, dim=1).cpu().numpy()[0]  # probabilities for both classes
        pred_class = int(probs.argmax())  # 0 or 1

    # Return prediction and probability
    return jsonify({
        'prediction': pred_class,
        'prob_real': float(probs[1])  # probability of being "real" (class 1)
    })


# Run the Flask app
if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=int(os.getenv('PORT', '5000')),
        debug=os.getenv('FLASK_DEBUG', 'false').lower() == 'true',
    )
