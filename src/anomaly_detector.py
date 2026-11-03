"""
Soil Anomaly Detector & Validator
Combines unsupervised Isolation Forest with Agronomic Domain Constraints
to flag suspicious, corrupted, or biologically implausible soil readings.
"""

import os
import joblib
import numpy as np
import pandas as pd

# Agronomic physical boundaries for biological soils
AGRONOMIC_BOUNDS = {
    "N": {"min": 0.0, "max": 250.0, "unit": "kg/ha", "name": "Nitrogen"},
    "P": {"min": 0.0, "max": 200.0, "unit": "kg/ha", "name": "Phosphorus"},
    "K": {"min": 0.0, "max": 300.0, "unit": "kg/ha", "name": "Potassium"},
    "pH": {"min": 3.8, "max": 9.5, "unit": "pH scale", "name": "Soil pH"},
    "organic_carbon": {"min": 0.05, "max": 3.5, "unit": "%", "name": "Organic Carbon"},
    "temperature": {"min": 4.0, "max": 50.0, "unit": "°C", "name": "Temperature"},
    "humidity": {"min": 10.0, "max": 100.0, "unit": "%", "name": "Relative Humidity"},
    "rainfall": {"min": 0.0, "max": 3500.0, "unit": "mm", "name": "Annual Rainfall"}
}

class SoilAnomalyDetector:
    def __init__(self, models_dir=None):
        if models_dir is None:
            models_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
        self.models_dir = models_dir
        self.iso_model_path = os.path.join(models_dir, "anomaly_isolation_forest.joblib")
        self.iso_model = None
        self._load_model()

    def _load_model(self):
        if os.path.exists(self.iso_model_path):
            self.iso_model = joblib.load(self.iso_model_path)
        else:
            self.iso_model = None

    def validate_and_detect(self, soil_features: dict) -> dict:
        """
        Validates soil inputs against:
        1. Agronomic physical boundary rules (Hard bounds)
        2. Isolation Forest multivariate anomaly detection (Soft bounds)
        
        soil_features: dict with keys: N, P, K, pH, organic_carbon, temperature, humidity, rainfall
        """
        flags = []
        is_hard_anomaly = False

        # 1. Check Hard Physical Bounds
        for param, bounds in AGRONOMIC_BOUNDS.items():
            if param in soil_features:
                val = float(soil_features[param])
                if val < bounds["min"]:
                    flags.append(f"{bounds['name']} ({val} {bounds['unit']}) is below minimum plausible limit ({bounds['min']})")
                    is_hard_anomaly = True
                elif val > bounds["max"]:
                    flags.append(f"{bounds['name']} ({val} {bounds['unit']}) is above maximum plausible limit ({bounds['max']})")
                    is_hard_anomaly = True

        # Feature vector for ML (DataFrame with feature names to match training)
        ordered_keys = ["N", "P", "K", "pH", "organic_carbon", "temperature", "humidity", "rainfall"]
        df_input = pd.DataFrame([{k: float(soil_features[k]) for k in ordered_keys}])

        iso_score = 0.0
        is_iso_anomaly = False

        if self.iso_model is not None:
            raw_pred = self.iso_model.predict(df_input)[0]
            iso_score = float(self.iso_model.decision_function(df_input)[0])
            if raw_pred == -1 or iso_score < -0.05:
                is_iso_anomaly = True
                if not flags:
                    flags.append(f"Unusual multivariate parameter combination detected (Isolation Score: {iso_score:.3f})")

        is_anomalous = is_hard_anomaly or is_iso_anomaly

        normality_percentage = float(np.clip((iso_score + 0.15) / 0.35 * 100, 0, 100))
        if is_hard_anomaly:
            normality_percentage = min(normality_percentage, 15.0)

        advice = ""
        if is_anomalous:
            advice = ("⚠️ Soil data flagged as suspicious or anomalous! Check for sensor calibration error, "
                      "decimal typos, or extreme weather outliers before relying on fertilizer dosage.")
        else:
            advice = "✅ Soil and environmental readings are within standard agronomic ranges."

        return {
            "is_anomalous": is_anomalous,
            "anomaly_score": round(iso_score, 4),
            "normality_confidence": round(normality_percentage, 1),
            "flags": flags,
            "advice": advice,
            "is_hard_anomaly": is_hard_anomaly,
            "is_iso_anomaly": is_iso_anomaly
        }
