"""
MediLens AI ? Standalone Evaluation Utility
Summarizes model benchmark metrics across Track A and Track B.
"""

import json
from pathlib import Path

def main():
    root = Path(__file__).resolve().parent.parent
    for track in ["track_a", "track_b"]:
        p = root / "reports" / "metrics" / f"{track}_comparison.json"
        if not p.exists():
            print(f"[!] {track} metrics not found at {p}")
            continue
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        print("=" * 65)
        print(f"BENCHMARK RESULTS: {track.upper()} ({data['feature_count']} features)")
        print(f"Selected Winner: {data['selected_model_name']}")
        print("=" * 65)
        for m in data["models"]:
            sel = "[SELECTED]" if m.get("is_selected") else "          "
            print(f"{sel} {m['model_name']:<24} | Test Acc: {m['accuracy']*100:.2f}% | Macro-F1: {m['macro_f1']*100:.2f}% | CV-F1: {m['cv_f1_macro_mean']*100:.2f}% | Latency: {m['inference_latency_ms']:.2f}ms")

if __name__ == "__main__":
    main()
