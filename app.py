# Import necessary libraries
import joblib
import torch
import torch.nn.functional as F
from flask import Flask, request, jsonify
from flask_cors import CORS

# Create Flask app
app = Flask(__name__)
CORS(app)

# Load model and tokenizer
# Load model from file
model = torch.load(
    'bert_model_cpu.pkl',
    map_location=torch.device('cpu'),
    weights_only=False  # allow full object unpickling
)

# Load tokenizer
tokenizer = joblib.load('bert_tokenizer.pkl')

# Set model to evaluation mode
model.eval()

# Define prediction route
@app.route('/predict', methods=['POST'])
def predict():
    data = request.get_json()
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

# Run the Flask app on port 5000
if __name__ == '__main__':
    app.run(debug=True)
