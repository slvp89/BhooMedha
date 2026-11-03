"""
Model Training Pipeline for Intelligent Crop & Fertilizer Recommendation System
Trains:
1. Isolation Forest for Soil Anomaly Detection
2. Random Forest Classifier for Crop Recommendation
3. Random Forest Classifier for Fertilizer Type Recommendation
4. Random Forest Regressor for Fertilizer Dosage (kg/acre) Estimation
Saves all models, label encoders, and evaluation metrics.
"""

import json
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, classification_report, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

def train_all_models(base_dir):
    data_dir = os.path.join(base_dir, "data")
    models_dir = os.path.join(base_dir, "models")
    os.makedirs(models_dir, exist_ok=True)
    
    crop_csv = os.path.join(data_dir, "crop_recommendation.csv")
    fert_csv = os.path.join(data_dir, "fertilizer_data.csv")
    
    print("Loading datasets...")
    crop_df = pd.read_csv(crop_csv)
    fert_df = pd.read_csv(fert_csv)
    
    feature_cols = ["N", "P", "K", "pH", "organic_carbon", "temperature", "humidity", "rainfall"]
    
    metrics_summary = {}
    
    # -------------------------------------------------------------
    # 1. Anomaly Detection (Isolation Forest)
    # -------------------------------------------------------------
    print("\n--- Training Isolation Forest for Soil Anomaly Detection ---")
    iso_features = crop_df[feature_cols].copy()
    # Contamination set to 0.02 (2% theoretical noise in training data)
    iso_forest = IsolationForest(n_estimators=150, contamination=0.02, random_state=42)
    iso_forest.fit(iso_features)
    
    joblib.dump(iso_forest, os.path.join(models_dir, "anomaly_isolation_forest.joblib"))
    print("Isolation Forest trained and saved.")
    
    metrics_summary["isolation_forest"] = {
        "n_estimators": 150,
        "contamination": 0.02,
        "features": feature_cols,
        "training_samples": len(iso_features)
    }
    
    # -------------------------------------------------------------
    # 2. Crop Recommendation Model (Random Forest Classifier)
    # -------------------------------------------------------------
    print("\n--- Training Crop Recommendation Model ---")
    X_crop = crop_df[feature_cols]
    y_crop = crop_df["crop"]
    
    crop_encoder = LabelEncoder()
    y_crop_encoded = crop_encoder.fit_transform(y_crop)
    
    X_crop_train, X_crop_test, y_crop_train, y_crop_test = train_test_split(
        X_crop, y_crop_encoded, test_size=0.2, random_state=42, stratify=y_crop_encoded
    )
    
    crop_rf = RandomForestClassifier(n_estimators=120, max_depth=16, random_state=42, n_jobs=-1)
    crop_rf.fit(X_crop_train, y_crop_train)
    
    crop_preds = crop_rf.predict(X_crop_test)
    crop_acc = accuracy_score(y_crop_test, crop_preds)
    print(f"Crop Recommendation Accuracy: {crop_acc * 100:.2f}%")
    
    joblib.dump(crop_rf, os.path.join(models_dir, "crop_rf_model.joblib"))
    
    metrics_summary["crop_classifier"] = {
        "accuracy": round(float(crop_acc), 4),
        "classes": list(crop_encoder.classes_),
        "num_classes": len(crop_encoder.classes_),
        "test_size": len(y_crop_test),
        "feature_importances": dict(zip(feature_cols, [round(float(v), 4) for v in crop_rf.feature_importances_]))
    }
    
    # -------------------------------------------------------------
    # 3. Fertilizer Type Classifier (Random Forest Classifier)
    # -------------------------------------------------------------
    print("\n--- Training Fertilizer Classification Model ---")
    fert_encoder = LabelEncoder()
    y_fert_encoded = fert_encoder.fit_transform(fert_df["fertilizer"])
    
    # Map crop string to the already fitted crop_encoder
    fert_crop_encoded = crop_encoder.transform(fert_df["crop"])
    
    X_fert_cls = fert_df[feature_cols].copy()
    X_fert_cls["crop_encoded"] = fert_crop_encoded
    fert_cls_features = feature_cols + ["crop_encoded"]
    
    X_fcls_train, X_fcls_test, y_fcls_train, y_fcls_test = train_test_split(
        X_fert_cls, y_fert_encoded, test_size=0.2, random_state=42, stratify=y_fert_encoded
    )
    
    fert_rf_cls = RandomForestClassifier(n_estimators=120, max_depth=14, random_state=42, n_jobs=-1)
    fert_rf_cls.fit(X_fcls_train, y_fcls_train)
    
    fcls_preds = fert_rf_cls.predict(X_fcls_test)
    fcls_acc = accuracy_score(y_fcls_test, fcls_preds)
    print(f"Fertilizer Classifier Accuracy: {fcls_acc * 100:.2f}%")
    
    joblib.dump(fert_rf_cls, os.path.join(models_dir, "fertilizer_cls_model.joblib"))
    
    metrics_summary["fertilizer_classifier"] = {
        "accuracy": round(float(fcls_acc), 4),
        "classes": list(fert_encoder.classes_),
        "num_classes": len(fert_encoder.classes_),
        "test_size": len(y_fcls_test),
        "feature_importances": dict(zip(fert_cls_features, [round(float(v), 4) for v in fert_rf_cls.feature_importances_]))
    }
    
    # -------------------------------------------------------------
    # 4. Fertilizer Dosage Regressor (Random Forest Regressor)
    # -------------------------------------------------------------
    print("\n--- Training Fertilizer Dosage Regressor (kg/acre) ---")
    X_fert_reg = fert_df[feature_cols].copy()
    X_fert_reg["crop_encoded"] = fert_crop_encoded
    X_fert_reg["fertilizer_encoded"] = y_fert_encoded
    y_fert_reg = fert_df["quantity_kg_per_acre"]
    fert_reg_features = feature_cols + ["crop_encoded", "fertilizer_encoded"]
    
    X_freg_train, X_freg_test, y_freg_train, y_freg_test = train_test_split(
        X_fert_reg, y_fert_reg, test_size=0.2, random_state=42
    )
    
    fert_rf_reg = RandomForestRegressor(n_estimators=150, max_depth=14, random_state=42, n_jobs=-1)
    fert_rf_reg.fit(X_freg_train, y_freg_train)
    
    freg_preds = fert_rf_reg.predict(X_freg_test)
    mae = mean_absolute_error(y_freg_test, freg_preds)
    rmse = np.sqrt(mean_squared_error(y_freg_test, freg_preds))
    r2 = r2_score(y_freg_test, freg_preds)
    
    print(f"Fertilizer Regressor MAE: {mae:.2f} kg/acre | RMSE: {rmse:.2f} kg/acre | R²: {r2:.4f}")
    
    joblib.dump(fert_rf_reg, os.path.join(models_dir, "fertilizer_reg_model.joblib"))
    
    metrics_summary["fertilizer_regressor"] = {
        "mae": round(float(mae), 3),
        "rmse": round(float(rmse), 3),
        "r2_score": round(float(r2), 4),
        "test_size": len(y_freg_test),
        "feature_importances": dict(zip(fert_reg_features, [round(float(v), 4) for v in fert_rf_reg.feature_importances_]))
    }
    
    # Save encoders
    encoders = {
        "crop_encoder": crop_encoder,
        "fert_encoder": fert_encoder,
        "feature_cols": feature_cols,
        "fert_cls_features": fert_cls_features,
        "fert_reg_features": fert_reg_features
    }
    joblib.dump(encoders, os.path.join(models_dir, "label_encoders.joblib"))
    
    # Save metrics JSON
    with open(os.path.join(models_dir, "model_metrics.json"), "w") as f:
        json.dump(metrics_summary, f, indent=2)
        
    print("\nAll models and encoders saved successfully!")

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    train_all_models(current_dir)

