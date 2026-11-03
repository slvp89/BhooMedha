"""
Crop Recommendation Engine
Multi-class classification using Random Forest Classifier to recommend the best suited crop
along with top candidate probabilities and agronomic growth profiles.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd

class CropRecommender:
    def __init__(self, models_dir=None):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if models_dir is None:
            models_dir = os.path.join(base_dir, "models")
        self.models_dir = models_dir
        
        self.model = joblib.load(os.path.join(models_dir, "crop_rf_model.joblib"))
        encoders_data = joblib.load(os.path.join(models_dir, "label_encoders.joblib"))
        self.encoder = encoders_data["crop_encoder"]
        self.feature_cols = encoders_data["feature_cols"]
        
        benchmarks_path = os.path.join(base_dir, "data", "agronomy_benchmarks.json")
        if os.path.exists(benchmarks_path):
            with open(benchmarks_path, "r") as f:
                self.benchmarks = json.load(f)["crop_specs"]
        else:
            self.benchmarks = {}

    def predict(self, soil_features: dict, top_k: int = 5) -> dict:
        """
        soil_features: dict with keys N, P, K, pH, organic_carbon, temperature, humidity, rainfall
        """
        X = pd.DataFrame([{col: float(soil_features[col]) for col in self.feature_cols}])
        
        probs = self.model.predict_proba(X)[0]
        top_indices = np.argsort(probs)[::-1][:top_k]
        
        primary_class_idx = top_indices[0]
        primary_crop = self.encoder.inverse_transform([primary_class_idx])[0]
        primary_confidence = float(probs[primary_class_idx])
        
        top_candidates = []
        for idx in top_indices:
            crop_name = self.encoder.inverse_transform([idx])[0]
            top_candidates.append({
                "crop": crop_name,
                "crop_display": crop_name.capitalize(),
                "confidence_pct": round(float(probs[idx]) * 100, 2),
                "is_primary": idx == primary_class_idx
            })
            
        crop_spec = self.benchmarks.get(primary_crop, {})
        
        return {
            "primary_crop": primary_crop,
            "primary_crop_display": primary_crop.capitalize(),
            "confidence_percentage": round(primary_confidence * 100, 2),
            "top_candidates": top_candidates,
            "crop_agronomic_profile": crop_spec,
            "input_df": X
        }

