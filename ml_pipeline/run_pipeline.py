#!/usr/bin/env python3
"""
MindPatch – Full ML Pipeline Runner
Usage:  python run_pipeline.py [--skip-eval]
"""

import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))


def main():
    parser = argparse.ArgumentParser(description="MindPatch ML Pipeline")
    parser.add_argument("--skip-eval", action="store_true", help="Skip evaluation plots")
    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("  MindPatch – Full ML Pipeline")
    print("=" * 60 + "\n")

    # Step 1: Generate dataset
    print("STEP 1 – Generating synthetic behavioural dataset…")
    from data_generator import generate_session
    df = generate_session(n_samples_per_class=3000)
    print(f"  ✓ {len(df)} records generated\n")

    # Step 2: Train model
    print("STEP 2 – Training cognitive-load classifier…")
    from train import run
    meta = run()
    print(f"  ✓ Engine: {meta['engine']}")
    print(f"  ✓ F1={meta['f1_weighted']}  Acc={meta['accuracy']}\n")

    # Step 3: Evaluate
    if not args.skip_eval:
        print("STEP 3 – Generating evaluation reports…")
        from evaluate import evaluate
        evaluate()
        print("  ✓ Reports saved to ml_pipeline/reports/\n")

    # Step 4: Quick predict test
    print("STEP 4 – Running prediction smoke test…")
    from predict import predict
    result = predict({
        "typing_rate_wpm": 35, "backspace_ratio": 0.22, "inter_key_interval_ms": 270,
        "app_switches_per_hour": 42, "ide_focus_ratio": 0.30, "session_duration_minutes": 100,
        "context_switches_per_hour": 35, "calendar_meetings_today": 6,
        "time_since_break_minutes": 95, "hour_of_day": 15, "day_of_week": 2,
        "scroll_speed_norm": 0.75, "mouse_velocity_norm": 0.80, "notification_dismissals": 10,
    })
    print(f"  ✓ Prediction: {result['label_name']} (confidence={result['confidence']})")
    print(f"  ✓ Intervention: {result['intervention']}\n")

    print("=" * 60)
    print("  Pipeline complete. Start the ML service:")
    print("  cd ml_service && python app.py")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()