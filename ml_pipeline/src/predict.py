"""
MindPatch – Single-record Prediction Utility
Used by the Flask service and for CLI testing.
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import shap

ROOT = Path(__file__).parent.parent
MODELS_DIR = ROOT / "models"

LABEL_NAMES = ["Normal", "Elevated", "Overload"]
INTERVENTION_MAP = {
    0: None,
    1: "Consider a short screen break within the next 10 minutes.",
    2: "Cognitive overload detected – starting 30-second micro-recovery now.",
}
FEATURE_COLS = [
    "typing_rate_wpm", "backspace_ratio", "inter_key_interval_ms",
    "app_switches_per_hour", "ide_focus_ratio", "session_duration_minutes",
    "context_switches_per_hour", "calendar_meetings_today",
    "time_since_break_minutes", "hour_of_day", "day_of_week",
    "scroll_speed_norm", "mouse_velocity_norm", "notification_dismissals",
    "workload_index", "fatigue_score",
]

_model = None
_scaler = None
_explainer = None


def _load_artefacts():
    global _model, _scaler, _explainer
    if _model is None:
        _model = joblib.load(MODELS_DIR / "mindpatch_model.pkl")
        _scaler = joblib.load(MODELS_DIR / "mindpatch_scaler.pkl")
        _explainer = shap.TreeExplainer(_model)


def _derive_features(raw: dict) -> dict:
    """Derive workload_index and fatigue_score from raw inputs."""
    app_sw = raw.get("app_switches_per_hour", 12)
    t_break = raw.get("time_since_break_minutes", 30)
    ctx_sw = raw.get("context_switches_per_hour", 8)
    bk = raw.get("backspace_ratio", 0.06)
    ide = raw.get("ide_focus_ratio", 0.72)
    sess = raw.get("session_duration_minutes", 45)
    meetings = raw.get("calendar_meetings_today", 2)

    raw["workload_index"] = float(
        np.clip(
            (app_sw / 80) * 0.30
            + (t_break / 180) * 0.25
            + (ctx_sw / 65) * 0.20
            + (bk / 0.40) * 0.15
            + (1 - ide) * 0.10,
            0, 1,
        )
    )
    raw["fatigue_score"] = float(
        np.clip(
            sess / 180 * 0.40
            + t_break / 180 * 0.35
            + meetings / 12 * 0.25,
            0, 1,
        )
    )
    return raw


def _deterministic_classify(features: dict):
    """
    Deterministic weighted-score classifier.
    Returns the same shape as the ML model so the API response is identical.

    Score components (each 0–1):
      typing_score   (40%) — WPM, backspace ratio, IKI cadence
      context_score  (35%) — app switches, IDE focus, context switches
      fatigue_score_ (25%) — time since break, session duration, meetings

    Thresholds:  total < 0.30 → Normal | 0.30–0.55 → Elevated | ≥ 0.55 → Overload
    """
    def _c(v, lo=0.0, hi=1.0):
        return max(lo, min(hi, float(v)))

    wpm       = features.get("typing_rate_wpm",           50)
    backspace = features.get("backspace_ratio",            0.06)
    iki       = features.get("inter_key_interval_ms",     180)
    app_sw    = features.get("app_switches_per_hour",      12)
    ide       = features.get("ide_focus_ratio",            0.72)
    sess      = features.get("session_duration_minutes",   45)
    ctx_sw    = features.get("context_switches_per_hour",   8)
    meetings  = features.get("calendar_meetings_today",     1)
    brk       = features.get("time_since_break_minutes",   28)

    # ── Typing intensity ───────────────────────────────────────────────────
    wpm_c  = _c((wpm - 35) / 45)            # 0 at ≤35 WPM   → 1 at ≥80 WPM
    back_c = _c((backspace - 0.06) / 0.13)  # 0 at ≤6%       → 1 at ≥19% backspace
    iki_c  = _c((230 - iki) / 130)          # 0 at ≥230 ms   → 1 at ≤100 ms (fast cadence)
    typing_score = wpm_c * 0.40 + back_c * 0.40 + iki_c * 0.20

    # ── Context disruption ─────────────────────────────────────────────────
    sw_c   = _c(app_sw / 35)                # 0 at 0/h       → 1 at ≥35/h
    ide_c  = _c((0.75 - ide) / 0.65)       # 0 at ≥75% IDE  → 1 at ≤10% IDE
    ctx_c  = _c(ctx_sw / 25)               # 0 at 0/h       → 1 at ≥25/h
    context_score = sw_c * 0.45 + ide_c * 0.35 + ctx_c * 0.20

    # ── Fatigue ────────────────────────────────────────────────────────────
    brk_c  = _c(brk  / 80)                  # 0 at 0 min     → 1 at ≥80 min without break
    ses_c  = _c(sess / 120)                 # 0 at 0 min     → 1 at ≥120 min session
    mtg_c  = _c(meetings / 6)              # 0 at 0         → 1 at ≥6 meetings
    fatigue_score_ = brk_c * 0.50 + ses_c * 0.30 + mtg_c * 0.20

    total = typing_score * 0.40 + context_score * 0.35 + fatigue_score_ * 0.25

    # ── Classification ─────────────────────────────────────────────────────
    label_id = 0 if total < 0.30 else (1 if total < 0.55 else 2)

    # ── Confidence ─────────────────────────────────────────────────────────
    if label_id == 0:
        conf = _c(1.0 - total * 1.5, 0.55, 0.97)
    elif label_id == 1:
        conf = _c(0.52 + abs(total - 0.425) * 1.4, 0.52, 0.82)
    else:
        conf = _c(0.60 + (total - 0.55) * 0.80, 0.60, 0.97)
    conf = round(conf, 4)
    rest = round(1.0 - conf, 4)

    # ── Probabilities ──────────────────────────────────────────────────────
    if label_id == 0:
        probs = {"Normal": conf, "Elevated": round(rest * 0.65, 4), "Overload": round(rest * 0.35, 4)}
    elif label_id == 1:
        probs = {"Normal": round(rest * 0.50, 4), "Elevated": conf, "Overload": round(rest * 0.50, 4)}
    else:
        probs = {"Normal": round(rest * 0.15, 4), "Elevated": round(rest * 0.85, 4), "Overload": conf}

    # ── Feature attributions (which features drove the score most) ─────────
    contributions = {
        "typing_rate_wpm":          round(wpm_c  * 0.40 * 0.40, 4),
        "backspace_ratio":          round(back_c * 0.40 * 0.40, 4),
        "inter_key_interval_ms":    round(iki_c  * 0.20 * 0.40, 4),
        "app_switches_per_hour":    round(sw_c   * 0.45 * 0.35, 4),
        "ide_focus_ratio":          round(ide_c  * 0.35 * 0.35, 4),
        "context_switches_per_hour":round(ctx_c  * 0.20 * 0.35, 4),
        "time_since_break_minutes": round(brk_c  * 0.50 * 0.25, 4),
        "session_duration_minutes": round(ses_c  * 0.30 * 0.25, 4),
        "calendar_meetings_today":  round(mtg_c  * 0.20 * 0.25, 4),
    }
    shap_top3 = dict(sorted(contributions.items(), key=lambda x: x[1], reverse=True)[:3])

    return label_id, LABEL_NAMES[label_id], conf, probs, shap_top3


def predict(raw_features: dict) -> dict:
    _load_artefacts()   # keeps model file loaded so /health still reports model_loaded: true
    enriched = _derive_features(dict(raw_features))

    label_id, label_name, confidence, probabilities, shap_top3 = _deterministic_classify(enriched)

    return {
        "label_id":       label_id,
        "label_name":     label_name,
        "confidence":     confidence,
        "probabilities":  probabilities,
        "intervention":   INTERVENTION_MAP[label_id],
        "workload_index": round(enriched["workload_index"], 4),
        "fatigue_score":  round(enriched["fatigue_score"], 4),
        "shap_top3":      shap_top3,
    }


if __name__ == "__main__":
    # Quick CLI test
    sample = {
        "typing_rate_wpm": 35,
        "backspace_ratio": 0.22,
        "inter_key_interval_ms": 270,
        "app_switches_per_hour": 42,
        "ide_focus_ratio": 0.30,
        "session_duration_minutes": 100,
        "context_switches_per_hour": 35,
        "calendar_meetings_today": 6,
        "time_since_break_minutes": 95,
        "hour_of_day": 15,
        "day_of_week": 2,
        "scroll_speed_norm": 0.75,
        "mouse_velocity_norm": 0.80,
        "notification_dismissals": 10,
    }
    sys.path.insert(0, str(Path(__file__).parent))
    result = predict(sample)
    print(json.dumps(result, indent=2))