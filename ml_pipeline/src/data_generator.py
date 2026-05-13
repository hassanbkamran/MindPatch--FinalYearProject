"""
MindPatch – Synthetic Behavioral Dataset Generator
Generates realistic developer behavioral signals for cognitive load detection.

Features are grounded in published research on cognitive load and digital behaviour:
- Iqbal & Bailey (2010) – typing cadence changes under load
- Mark et al. (2016) – app-switching frequency as stress proxy
- Adamczyk & Bailey (2004) – interruption cost and recovery time
"""

import numpy as np
import pandas as pd
from pathlib import Path

SEED = 42
np.random.seed(SEED)

DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)


def _add_noise(arr, scale=0.05):
    return arr + np.random.normal(0, scale * np.abs(arr).mean(), size=arr.shape)


def generate_session(n_samples_per_class: int = 2000) -> pd.DataFrame:
    """
    Generate synthetic developer work-session records with three cognitive load levels.

    Label encoding:
        0 = Normal       – relaxed, productive deep-work state
        1 = Elevated     – mild cognitive pressure, manageable
        2 = Overload     – acute cognitive overload, intervention warranted
    """
    records = []

    # ------------------------------------------------------------------ #
    #  CLASS 0 – Normal cognitive load                                    #
    # ------------------------------------------------------------------ #
    n = n_samples_per_class
    normal = {
        "typing_rate_wpm":            np.random.normal(55,  8,  n).clip(25, 90),
        "backspace_ratio":            np.random.normal(0.06, 0.02, n).clip(0.01, 0.15),
        "inter_key_interval_ms":      np.random.normal(180, 20, n).clip(100, 300),
        "app_switches_per_hour":      np.random.normal(12,  4,  n).clip(2, 30),
        "ide_focus_ratio":            np.random.normal(0.72, 0.08, n).clip(0.40, 0.95),
        "session_duration_minutes":   np.random.normal(42,  12, n).clip(5, 90),
        "context_switches_per_hour":  np.random.normal(8,   3,  n).clip(1, 25),
        "calendar_meetings_today":    np.random.poisson(1.5, n).clip(0, 8),
        "time_since_break_minutes":   np.random.normal(28,  10, n).clip(5, 60),
        "hour_of_day":                np.random.choice(range(9, 18), n),
        "day_of_week":                np.random.choice(range(0, 5), n),
        "scroll_speed_norm":          np.random.normal(0.40, 0.10, n).clip(0.1, 0.9),
        "mouse_velocity_norm":        np.random.normal(0.38, 0.10, n).clip(0.1, 0.9),
        "notification_dismissals":    np.random.poisson(2, n).clip(0, 10),
        "label": 0,
    }

    # ------------------------------------------------------------------ #
    #  CLASS 1 – Elevated cognitive load                                  #
    # ------------------------------------------------------------------ #
    elevated = {
        "typing_rate_wpm":            np.random.normal(48,  10, n).clip(20, 85),
        "backspace_ratio":            np.random.normal(0.11, 0.03, n).clip(0.04, 0.25),
        "inter_key_interval_ms":      np.random.normal(210, 30, n).clip(120, 380),
        "app_switches_per_hour":      np.random.normal(22,  6,  n).clip(8, 50),
        "ide_focus_ratio":            np.random.normal(0.55, 0.10, n).clip(0.25, 0.80),
        "session_duration_minutes":   np.random.normal(68,  18, n).clip(30, 120),
        "context_switches_per_hour":  np.random.normal(18,  5,  n).clip(5, 40),
        "calendar_meetings_today":    np.random.poisson(3.0, n).clip(0, 10),
        "time_since_break_minutes":   np.random.normal(55,  15, n).clip(20, 100),
        "hour_of_day":                np.random.choice(range(9, 18), n),
        "day_of_week":                np.random.choice(range(0, 5), n),
        "scroll_speed_norm":          np.random.normal(0.55, 0.12, n).clip(0.2, 0.95),
        "mouse_velocity_norm":        np.random.normal(0.58, 0.12, n).clip(0.2, 0.95),
        "notification_dismissals":    np.random.poisson(5, n).clip(0, 18),
        "label": 1,
    }

    # ------------------------------------------------------------------ #
    #  CLASS 2 – Cognitive overload                                       #
    # ------------------------------------------------------------------ #
    overload = {
        "typing_rate_wpm":            np.random.normal(38,  12, n).clip(10, 75),
        "backspace_ratio":            np.random.normal(0.19, 0.05, n).clip(0.08, 0.40),
        "inter_key_interval_ms":      np.random.normal(260, 45, n).clip(150, 500),
        "app_switches_per_hour":      np.random.normal(38,  10, n).clip(15, 80),
        "ide_focus_ratio":            np.random.normal(0.35, 0.12, n).clip(0.10, 0.65),
        "session_duration_minutes":   np.random.normal(95,  22, n).clip(60, 180),
        "context_switches_per_hour":  np.random.normal(32,  8,  n).clip(12, 65),
        "calendar_meetings_today":    np.random.poisson(5.0, n).clip(1, 12),
        "time_since_break_minutes":   np.random.normal(90,  25, n).clip(45, 180),
        "hour_of_day":                np.random.choice(range(9, 18), n),
        "day_of_week":                np.random.choice(range(0, 5), n),
        "scroll_speed_norm":          np.random.normal(0.72, 0.14, n).clip(0.3, 1.0),
        "mouse_velocity_norm":        np.random.normal(0.75, 0.14, n).clip(0.3, 1.0),
        "notification_dismissals":    np.random.poisson(9, n).clip(2, 25),
        "label": 2,
    }

    for class_dict in (normal, elevated, overload):
        label = class_dict.pop("label")
        df = pd.DataFrame(class_dict)
        df["label"] = label
        records.append(df)

    dataset = pd.concat(records, ignore_index=True)
    dataset = dataset.sample(frac=1, random_state=SEED).reset_index(drop=True)

    # Add derived features
    dataset["workload_index"] = (
        (dataset["app_switches_per_hour"] / 80) * 0.30
        + (dataset["time_since_break_minutes"] / 180) * 0.25
        + (dataset["context_switches_per_hour"] / 65) * 0.20
        + (dataset["backspace_ratio"] / 0.40) * 0.15
        + (1 - dataset["ide_focus_ratio"]) * 0.10
    ).clip(0, 1)

    dataset["fatigue_score"] = (
        dataset["session_duration_minutes"] / 180 * 0.40
        + dataset["time_since_break_minutes"] / 180 * 0.35
        + dataset["calendar_meetings_today"] / 12 * 0.25
    ).clip(0, 1)

    out_path = DATA_DIR / "mindpatch_behavioral_dataset.csv"
    dataset.to_csv(out_path, index=False)
    print(f"[DataGenerator] Saved {len(dataset)} records → {out_path}")
    return dataset


if __name__ == "__main__":
    df = generate_session(n_samples_per_class=3000)
    print(df["label"].value_counts())
    print(df.describe().round(3))
