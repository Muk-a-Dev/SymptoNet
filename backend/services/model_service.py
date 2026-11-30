"""
MediLens AI — Inference & Model Service
Safely loads pre-trained scikit-learn models and performs schema-validated inference.
"""

from pathlib import Path
from typing import Dict, Any, Optional
import numpy as np
import pandas as pd
import joblib

from backend.schemas import PredictionRequest, PredictionResponse
from backend.services.data_service import data_service

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class ModelService:
    def __init__(self, root: Path = PROJECT_ROOT):
        self.root = root
        self._loaded_models: Dict[str, Any] = {}

    def _get_model_key(self, track: str, model_id: str) -> str:
        return f"{track}:{model_id}"

    def load_model(self, track: str, model_id: Optional[str] = None):
        comp = data_service.get_models(track)
        
        if not model_id:
            model_id = comp["selected_model_id"]
            
        key = self._get_model_key(track, model_id)
        if key not in self._loaded_models:
            model_file = self.root / "models" / track / f"{model_id}.joblib"
            if not model_file.exists():
                raise FileNotFoundError(f"Model artifact not found at {model_file}")
            self._loaded_models[key] = joblib.load(model_file)
            
        return self._loaded_models[key], model_id

    def predict(self, req: PredictionRequest) -> PredictionResponse:
        track = req.track
        if track not in ["track_a", "track_b"]:
            raise ValueError(f"Invalid track '{track}'. Must be 'track_a' or 'track_b'.")

        pipeline, resolved_model_id = self.load_model(track, req.model_id)
        comp = data_service.get_models(track)
        features = comp["features"]
        model_meta = next((m for m in comp["models"] if m["model_id"] == resolved_model_id), {})
        model_name = model_meta.get("model_name", resolved_model_id)

        # Convert request pydantic model to dict
        req_dict = req.model_dump()

        # Construct single-row DataFrame with strict feature order
        feature_values = {}
        for f in features:
            val = req_dict.get(f)
            if val is None:
                # If diagnostic test in Track B and missing, default to -1 (not performed)
                val = -1
            if not np.isfinite(val):
                raise ValueError(f"Feature '{f}' contains non-finite numeric value: {val}")
            feature_values[f] = [float(val)]

        input_df = pd.DataFrame(feature_values, columns=features)

        # Run inference
        prediction = pipeline.predict(input_df)[0]
        
        proba_dist = {}
        confidence = None

        if hasattr(pipeline, "predict_proba"):
            try:
                probabilities = pipeline.predict_proba(input_df)[0]
                classes = pipeline.classes_ if hasattr(pipeline, "classes_") else comp.get("classes", [])
                
                # If pipeline has named_steps
                if hasattr(pipeline, "named_steps") and "classifier" in pipeline.named_steps:
                    clf = pipeline.named_steps["classifier"]
                    if hasattr(clf, "classes_"):
                        classes = clf.classes_

                for idx, cls_name in enumerate(classes):
                    proba_dist[str(cls_name)] = round(float(probabilities[idx]), 4)

                confidence = round(float(np.max(probabilities)), 4)
            except Exception as e:
                print(f"Prediction probability warning: {e}")

        return PredictionResponse(
            predicted_pattern=str(prediction),
            confidence=confidence,
            probability_distribution=proba_dist,
            track=track,
            model_id=resolved_model_id,
            model_name=model_name,
            feature_count=len(features),
            features_used=features,
            disclaimer=(
                "MediLens AI is an educational research prototype using artificially generated data. "
                "Its outputs are experimental classifications of synthetic patterns, not medical diagnoses. "
                "The dataset, model outputs, and generated relationships have not been clinically validated. "
                "Do not use this application for medical decisions."
            )
        )


model_service = ModelService()
