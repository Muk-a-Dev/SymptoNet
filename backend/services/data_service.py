"""
MediLens AI — Data & Artifacts Service
Loads and serves dataset metrics, quality reports, feature definitions, and model evaluation artifacts.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class DataService:
    def __init__(self, root: Path = PROJECT_ROOT):
        self.root = root
        self.data_dir = self.root / "data"
        self.reports_dir = self.root / "reports"
        self._feature_dict = None
        self._dataset_quality = None

    def get_feature_dict(self) -> Dict[str, Any]:
        if self._feature_dict is None:
            path = self.data_dir / "feature_dictionary.json"
            if not path.exists():
                raise FileNotFoundError(f"Feature dictionary not found at {path}")
            with open(path, "r", encoding="utf-8") as f:
                self._feature_dict = json.load(f)
        return self._feature_dict

    def get_features(self, track: Optional[str] = None) -> List[Dict[str, Any]]:
        f_dict = self.get_feature_dict()
        feats_meta = f_dict["features"]
        
        if track == "track_a":
            allowed = set(f_dict.get("track_a_features", []))
        elif track == "track_b":
            allowed = set(f_dict.get("track_b_features", []))
        else:
            allowed = set(feats_meta.keys())

        result = []
        for name, meta in feats_meta.items():
            if name in allowed:
                item = {"name": name, **meta}
                result.append(item)
        return result

    def get_dataset_quality(self) -> Dict[str, Any]:
        path = self.reports_dir / "dataset_quality.json"
        if not path.exists():
            raise FileNotFoundError(f"Dataset quality report not found at {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_class_distribution(self) -> List[Dict[str, Any]]:
        path = self.reports_dir / "class_distribution.csv"
        if not path.exists():
            raise FileNotFoundError(f"Class distribution not found at {path}")
        df = pd.read_csv(path)
        return df.to_dict(orient="records")

    def get_models(self, track: str = "track_a") -> Dict[str, Any]:
        path = self.reports_dir / "metrics" / f"{track}_comparison.json"
        if not path.exists():
            raise FileNotFoundError(f"Model comparison report not found for {track}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_evaluation(self, track: str = "track_a", model_id: Optional[str] = None) -> Dict[str, Any]:
        comp = self.get_models(track)
        models = comp.get("models", [])
        
        if model_id:
            for m in models:
                if m["model_id"] == model_id:
                    return {"track": track, "model": m, "classes": m["classes"]}
            raise ValueError(f"Model {model_id} not found in track {track}")
        
        # Return selected model by default
        selected = next((m for m in models if m.get("is_selected")), models[0] if models else {})
        return {"track": track, "model": selected, "classes": selected.get("classes", [])}

    def get_feature_importance(self, track: str = "track_a") -> Dict[str, Any]:
        path = self.reports_dir / "evaluation" / f"feature_importance_{track}.json"
        if not path.exists():
            raise FileNotFoundError(f"Feature importance report not found for {track}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_error_analysis(self, track: str = "track_a") -> Dict[str, Any]:
        path = self.reports_dir / "evaluation" / f"error_analysis_{track}.json"
        if not path.exists():
            raise FileNotFoundError(f"Error analysis report not found for {track}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_experiment_comparison(self) -> Dict[str, Any]:
        path = self.reports_dir / "metrics" / "experiment_comparison.json"
        if not path.exists():
            raise FileNotFoundError(f"Experiment comparison not found at {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_overview(self) -> Dict[str, Any]:
        quality = self.get_dataset_quality()
        comp_a = self.get_models("track_a")
        comp_b = self.get_models("track_b")
        
        best_a = next((m for m in comp_a["models"] if m.get("is_selected")), {})
        best_b = next((m for m in comp_b["models"] if m.get("is_selected")), {})

        return {
            "app_name": "MediLens AI",
            "version": "1.0.0",
            "status": "operational",
            "dataset_records": quality["total_records"],
            "total_features": quality["total_features"],
            "num_classes": quality["num_classes"],
            "classes": quality["classes"],
            "experiment_tracks": ["track_a", "track_b"],
            "track_a_selected_model": best_a.get("model_name", "Unknown"),
            "track_b_selected_model": best_b.get("model_name", "Unknown"),
            "track_a_macro_f1": best_a.get("macro_f1", 0.0),
            "track_b_macro_f1": best_b.get("macro_f1", 0.0),
            "track_a_accuracy": best_a.get("accuracy", 0.0),
            "track_b_accuracy": best_b.get("accuracy", 0.0),
            "track_a_roc_auc": best_a.get("roc_auc_macro_ovr"),
            "track_b_roc_auc": best_b.get("roc_auc_macro_ovr"),
            "track_a_balanced_acc": best_a.get("balanced_accuracy"),
            "track_b_balanced_acc": best_b.get("balanced_accuracy"),
            "disclaimer": (
                "MediLens AI is an educational research prototype using artificially generated data. "
                "Its outputs are experimental classifications of synthetic patterns, not medical diagnoses. "
                "The dataset, model outputs, and generated relationships have not been clinically validated. "
                "Do not use this application for medical decisions."
            )
        }


data_service = DataService()
