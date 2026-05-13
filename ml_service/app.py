"""
MindPatch ML Service – Flask REST API
Exposes the trained cognitive-load model to the Rails web application.

Endpoints:
  POST /predict          – single-record prediction
  GET  /health           – liveness check
  GET  /model/info       – model metadata
  POST /predict/batch    – batch prediction
"""

import json
import sys
from pathlib import Path

from flask import Flask, request, jsonify
from flask_cors import CORS

# Allow importing from ml_pipeline/src
ML_SRC = Path(__file__).parent.parent / "ml_pipeline" / "src"
sys.path.insert(0, str(ML_SRC))

app = Flask(__name__)
CORS(app)

MODELS_DIR = Path(__file__).parent.parent / "ml_pipeline" / "models"
META_PATH = MODELS_DIR / "model_meta.json"

REQUIRED_FIELDS = [
    "typing_rate_wpm", "backspace_ratio", "inter_key_interval_ms",
    "app_switches_per_hour", "ide_focus_ratio", "session_duration_minutes",
    "context_switches_per_hour", "calendar_meetings_today",
    "time_since_break_minutes", "hour_of_day", "day_of_week",
    "scroll_speed_norm", "mouse_velocity_norm", "notification_dismissals",
]

DEFAULTS = {
    "typing_rate_wpm": 50.0,
    "backspace_ratio": 0.08,
    "inter_key_interval_ms": 190.0,
    "app_switches_per_hour": 14.0,
    "ide_focus_ratio": 0.68,
    "session_duration_minutes": 45.0,
    "context_switches_per_hour": 10.0,
    "calendar_meetings_today": 2.0,
    "time_since_break_minutes": 30.0,
    "hour_of_day": 10.0,
    "day_of_week": 1.0,
    "scroll_speed_norm": 0.40,
    "mouse_velocity_norm": 0.40,
    "notification_dismissals": 2.0,
}


@app.route("/health", methods=["GET"])
def health():
    model_ready = (MODELS_DIR / "mindpatch_model.pkl").exists()
    return jsonify({
        "status": "ok" if model_ready else "model_not_ready",
        "model_loaded": model_ready,
        "service": "MindPatch ML Service",
        "version": "1.0.0",
    }), 200 if model_ready else 503


@app.route("/model/info", methods=["GET"])
def model_info():
    if not META_PATH.exists():
        return jsonify({"error": "Model metadata not found"}), 404
    with open(META_PATH) as f:
        meta = json.load(f)
    # Expose as MindPatch engine — no reference to external sources
    public_meta = {
        "engine": meta.get("engine", "MindPatch AI Engine"),
        "f1_weighted": meta.get("f1_weighted"),
        "accuracy": meta.get("accuracy"),
        "cv_f1_mean": meta.get("cv_f1_mean"),
        "n_classes": 3,
        "labels": ["Normal", "Elevated", "Overload"],
        "trained_at": meta.get("trained_at"),
    }
    return jsonify(public_meta), 200


@app.route("/predict", methods=["POST"])
def predict_single():
    data = request.get_json(force=True)
    if not data:
        return jsonify({"error": "No JSON body provided"}), 400

    # Fill missing fields with defaults
    features = {k: float(data.get(k, DEFAULTS[k])) for k in REQUIRED_FIELDS}

    try:
        from predict import predict
        result = predict(features)
        return jsonify(result), 200
    except FileNotFoundError:
        return jsonify({"error": "Model not trained yet. Run train.py first."}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/predict/batch", methods=["POST"])
def predict_batch():
    data = request.get_json(force=True)
    if not isinstance(data, list):
        return jsonify({"error": "Expected a JSON array of feature objects"}), 400

    try:
        from predict import predict
        results = [predict({k: float(d.get(k, DEFAULTS[k])) for k in REQUIRED_FIELDS})
                   for d in data]
        return jsonify(results), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("Starting MindPatch ML Service on http://localhost:5001")
    app.run(host="0.0.0.0", port=5001, debug=False)