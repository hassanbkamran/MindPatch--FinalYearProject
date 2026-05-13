"""
MindPatch – Model Evaluation & Report Generator
Produces confusion matrix, ROC curves, and SHAP feature-importance plots.
"""

import json
import sys
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    classification_report,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import label_binarize

ROOT = Path(__file__).parent.parent
MODELS_DIR = ROOT / "models"
DATA_PATH = ROOT / "data" / "mindpatch_behavioral_dataset.csv"
REPORTS_DIR = ROOT / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

LABEL_NAMES = ["Normal", "Elevated", "Overload"]
FEATURE_COLS = [
    "typing_rate_wpm", "backspace_ratio", "inter_key_interval_ms",
    "app_switches_per_hour", "ide_focus_ratio", "session_duration_minutes",
    "context_switches_per_hour", "calendar_meetings_today",
    "time_since_break_minutes", "hour_of_day", "day_of_week",
    "scroll_speed_norm", "mouse_velocity_norm", "notification_dismissals",
    "workload_index", "fatigue_score",
]


def evaluate():
    model_path = MODELS_DIR / "mindpatch_model.pkl"
    scaler_path = MODELS_DIR / "mindpatch_scaler.pkl"
    meta_path = MODELS_DIR / "model_meta.json"

    if not model_path.exists():
        print("[Evaluate] No trained model found. Run train.py first.")
        sys.exit(1)

    model = joblib.load(model_path)
    scaler = joblib.load(scaler_path)

    with open(meta_path) as f:
        meta = json.load(f)

    print(f"[Evaluate] Loaded: {meta['engine']}")

    df = pd.read_csv(DATA_PATH)
    from sklearn.model_selection import train_test_split
    X = df[FEATURE_COLS]
    y = df["label"]
    _, X_test, _, y_test = train_test_split(X, y, test_size=0.20,
                                             stratify=y, random_state=42)
    X_test_s = scaler.transform(X_test)
    y_pred = model.predict(X_test_s)
    y_prob = model.predict_proba(X_test_s)

    # ── Classification report ───────────────────────────────────────────── #
    report = classification_report(y_test, y_pred, target_names=LABEL_NAMES, output_dict=True)
    report_df = pd.DataFrame(report).transpose()
    report_df.to_csv(REPORTS_DIR / "classification_report.csv")
    print("\n" + classification_report(y_test, y_pred, target_names=LABEL_NAMES))

    # ── Confusion matrix ────────────────────────────────────────────────── #
    fig, ax = plt.subplots(figsize=(7, 6))
    ConfusionMatrixDisplay.from_predictions(
        y_test, y_pred, display_labels=LABEL_NAMES,
        cmap="Blues", colorbar=False, ax=ax
    )
    ax.set_title("MindPatch – Confusion Matrix", fontsize=14, fontweight="bold")
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "confusion_matrix.png", dpi=150)
    plt.close(fig)

    # ── ROC curves ──────────────────────────────────────────────────────── #
    y_bin = label_binarize(y_test, classes=[0, 1, 2])
    colors = ["#2196F3", "#FF9800", "#F44336"]
    fig, ax = plt.subplots(figsize=(7, 6))
    for i, (label, color) in enumerate(zip(LABEL_NAMES, colors)):
        fpr, tpr, _ = roc_curve(y_bin[:, i], y_prob[:, i])
        auc = roc_auc_score(y_bin[:, i], y_prob[:, i])
        ax.plot(fpr, tpr, color=color, lw=2, label=f"{label} (AUC={auc:.3f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("MindPatch – ROC Curves (One-vs-Rest)", fontsize=14, fontweight="bold")
    ax.legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "roc_curves.png", dpi=150)
    plt.close(fig)

    # ── Feature importance bar chart ────────────────────────────────────── #
    if hasattr(model, "feature_importances_"):
        fi = pd.Series(model.feature_importances_, index=FEATURE_COLS).sort_values(ascending=True)
        fig, ax = plt.subplots(figsize=(8, 7))
        colors_bar = ["#F44336" if v > fi.quantile(0.75) else "#2196F3" for v in fi]
        fi.plot(kind="barh", ax=ax, color=colors_bar)
        ax.set_title("MindPatch – Feature Importances", fontsize=14, fontweight="bold")
        ax.set_xlabel("Importance Score")
        plt.tight_layout()
        fig.savefig(REPORTS_DIR / "feature_importance.png", dpi=150)
        plt.close(fig)

    print(f"[Evaluate] Reports saved → {REPORTS_DIR}")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    evaluate()