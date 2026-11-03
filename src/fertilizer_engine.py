"""
Fertilizer Recommendation Engine
1. Predicts optimal fertilizer type (Random Forest Classifier)
2. Predicts recommended fertilizer dosage in kg/acre (Random Forest Regressor)
3. Computes agronomic nutrient gap (Current Soil vs Crop Target Requirements)
4. Outlines application schedule (Basal vs Top Dressing splits)
"""

import os
import json
import joblib
import numpy as np
import pandas as pd

class FertilizerEngine:
    def __init__(self, models_dir=None):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if models_dir is None:
            models_dir = os.path.join(base_dir, "models")
            
        self.cls_model = joblib.load(os.path.join(models_dir, "fertilizer_cls_model.joblib"))
        self.reg_model = joblib.load(os.path.join(models_dir, "fertilizer_reg_model.joblib"))
        
        encoders_data = joblib.load(os.path.join(models_dir, "label_encoders.joblib"))
        self.crop_encoder = encoders_data["crop_encoder"]
        self.fert_encoder = encoders_data["fert_encoder"]
        self.feature_cols = encoders_data["feature_cols"]
        
        benchmarks_path = os.path.join(base_dir, "data", "agronomy_benchmarks.json")
        with open(benchmarks_path, "r") as f:
            bench = json.load(f)
            self.crop_specs = bench["crop_specs"]
            self.fert_specs = bench["chemical_fertilizers"]
            self.organic_specs = bench["organic_fertilizers"]

    def calculate_nutrient_gap(self, soil_features: dict, crop: str) -> dict:
        """
        Calculates difference between actual soil test levels and crop's benchmark demand.
        Deficit (gap > 0): Crop needs more than available in soil.
        Surplus (gap < 0): Soil has excess.
        """
        crop_clean = crop.lower().strip()
        spec = self.crop_specs.get(crop_clean, {
            "n_mean": 75, "p_mean": 45, "k_mean": 40, "ph_mean": 6.5, "oc_mean": 0.75
        })
        
        n_actual = float(soil_features.get("N", 0))
        p_actual = float(soil_features.get("P", 0))
        k_actual = float(soil_features.get("K", 0))
        ph_actual = float(soil_features.get("pH", 6.5))
        oc_actual = float(soil_features.get("organic_carbon", 0.6))
        
        gap_n = spec["n_mean"] - n_actual
        gap_p = spec["p_mean"] - p_actual
        gap_k = spec["k_mean"] - k_actual
        gap_oc = spec["oc_mean"] - oc_actual
        gap_ph = spec["ph_mean"] - ph_actual
        
        status_n = "Deficit" if gap_n > 5 else ("Surplus" if gap_n < -10 else "Optimal")
        status_p = "Deficit" if gap_p > 5 else ("Surplus" if gap_p < -8 else "Optimal")
        status_k = "Deficit" if gap_k > 5 else ("Surplus" if gap_k < -8 else "Optimal")
        status_oc = "Deficit" if gap_oc > 0.1 else ("Surplus" if gap_oc < -0.2 else "Optimal")
        
        return {
            "crop": crop_clean,
            "actual": {"N": n_actual, "P": p_actual, "K": k_actual, "pH": ph_actual, "organic_carbon": oc_actual},
            "target": {
                "N": spec["n_mean"],
                "P": spec["p_mean"],
                "K": spec["k_mean"],
                "pH": spec["ph_mean"],
                "organic_carbon": spec["oc_mean"]
            },
            "gap": {
                "N": round(gap_n, 1),
                "P": round(gap_p, 1),
                "K": round(gap_k, 1),
                "pH": round(gap_ph, 2),
                "organic_carbon": round(gap_oc, 2)
            },
            "status": {
                "N": status_n,
                "P": status_p,
                "K": status_k,
                "organic_carbon": status_oc
            }
        }

    def predict_fertilizer(self, soil_features: dict, crop: str) -> dict:
        """
        Predicts:
        1. Fertilizer type (Classification)
        2. Required quantity in kg/acre (Regression)
        3. Application schedule and nutrient composition
        """
        crop_clean = crop.lower().strip()
        # Encode crop
        try:
            crop_encoded = self.crop_encoder.transform([crop_clean])[0]
        except Exception:
            # Fallback to closest known class
            crop_encoded = 0
            
        row_dict = {col: float(soil_features[col]) for col in self.feature_cols}
        row_dict["crop_encoded"] = crop_encoded
        
        X_cls = pd.DataFrame([row_dict])
        
        # 1. Classification
        probs = self.cls_model.predict_proba(X_cls)[0]
        best_idx = np.argmax(probs)
        fert_type = self.fert_encoder.inverse_transform([best_idx])[0]
        confidence = float(probs[best_idx])
        
        # Top 3 fertilizers
        top_3_indices = np.argsort(probs)[::-1][:3]
        alternatives = []
        for idx in top_3_indices:
            name = self.fert_encoder.inverse_transform([idx])[0]
            alternatives.append({
                "fertilizer": name,
                "probability": round(float(probs[idx]) * 100, 1)
            })
            
        # 2. Regression
        fert_encoded = best_idx
        X_reg = X_cls.copy()
        X_reg["fertilizer_encoded"] = fert_encoded
        predicted_quantity = float(self.reg_model.predict(X_reg)[0])
        predicted_quantity = max(20.0, round(predicted_quantity, 1))
        
        # Fertilizer metadata
        fert_info = self.fert_specs.get(fert_type, {"N": 20, "P": 20, "K": 20, "price_per_kg": 25.0, "carbon_factor": 2.5})
        
        # Application schedule
        schedule = self._generate_application_schedule(crop_clean, fert_type, predicted_quantity)
        
        nutrient_gap = self.calculate_nutrient_gap(soil_features, crop_clean)
        
        return {
            "recommended_fertilizer": fert_type,
            "confidence_percentage": round(confidence * 100, 1),
            "alternatives": alternatives,
            "recommended_quantity_kg_acre": predicted_quantity,
            "fertilizer_spec": fert_info,
            "schedule": schedule,
            "nutrient_gap": nutrient_gap,
            "X_cls": X_cls,
            "X_reg": X_reg
        }

    def _generate_application_schedule(self, crop: str, fert_type: str, qty_kg: float) -> list:
        """Agronomic split application schedule."""
        if fert_type in ["Urea", "Ammonium Sulphate"]:
            # Nitrogen is applied in 2-3 split doses to prevent leaching
            split1 = round(qty_kg * 0.4, 1)
            split2 = round(qty_kg * 0.3, 1)
            split3 = round(qty_kg * 0.3, 1)
            return [
                {"stage": "Basal (At Sowing / Transplanting)", "dosage_kg": split1, "description": "Apply 40% dose during final land preparation."},
                {"stage": "Vegetative Growth (20-30 days)", "dosage_kg": split2, "description": "Top-dress 30% dose after first weeding/irrigation."},
                {"stage": "Panicle / Flowering (45-60 days)", "dosage_kg": split3, "description": "Apply remaining 30% before reproductive phase."}
            ]
        elif fert_type in ["DAP", "SSP", "14-35-14"]:
            # Phosphorus has low soil mobility; best applied as basal dose
            split1 = round(qty_kg * 0.75, 1)
            split2 = round(qty_kg * 0.25, 1)
            return [
                {"stage": "Basal (Soil Incorporation)", "dosage_kg": split1, "description": "Apply 75% deep into root zone at sowing."},
                {"stage": "Early Vegetative (30 days)", "dosage_kg": split2, "description": "Side-dress remaining 25% along crop rows."}
            ]
        else:
            # Complex NPK formulations
            split1 = round(qty_kg * 0.5, 1)
            split2 = round(qty_kg * 0.5, 1)
            return [
                {"stage": "Basal (Land Preparation)", "dosage_kg": split1, "description": "Incorporate 50% uniformly prior to seeding."},
                {"stage": "Tillering / Active Branching", "dosage_kg": split2, "description": "Apply 50% with light irrigation."}
            ]

