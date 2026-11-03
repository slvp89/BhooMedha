"""
Explainable AI (XAI) Module using SHAP (SHapley Additive exPlanations)
Provides transparent, interpretable explanations for:
1. Crop Recommendation (Multi-class Random Forest TreeExplainer)
2. Fertilizer Dosage Regression (TreeExplainer on dosage predictions)
Generates interactive SHAP values, feature importance charts, and natural language explanations.
"""

import os
import tempfile
# Ensure matplotlib cache directory is writable in sandbox
os.environ["MPLCONFIGDIR"] = tempfile.gettempdir()

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

class AgronomyExplainer:
    def __init__(self, models_dir=None):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if models_dir is None:
            models_dir = os.path.join(base_dir, "models")
            
        self.crop_model = joblib.load(os.path.join(models_dir, "crop_rf_model.joblib"))
        self.fert_reg_model = joblib.load(os.path.join(models_dir, "fertilizer_reg_model.joblib"))
        
        encoders_data = joblib.load(os.path.join(models_dir, "label_encoders.joblib"))
        self.crop_encoder = encoders_data["crop_encoder"]
        self.fert_encoder = encoders_data["fert_encoder"]
        self.feature_cols = encoders_data["feature_cols"]
        self.fert_reg_features = encoders_data["fert_reg_features"]
        
        # Initialize SHAP TreeExplainers
        print("Initializing SHAP TreeExplainers...")
        self.crop_explainer = shap.TreeExplainer(self.crop_model)
        self.fert_reg_explainer = shap.TreeExplainer(self.fert_reg_model)
        print("TreeExplainers ready.")

    def explain_crop_prediction(self, X_input: pd.DataFrame, predicted_crop_name: str) -> dict:
        """
        Calculates local SHAP values for the specified input instance and predicted crop.
        Returns feature contributions, verbal explanations, and a matplotlib figure.
        """
        # Ensure correct column ordering
        X_df = X_input[self.feature_cols].copy()
        crop_idx = list(self.crop_encoder.classes_).index(predicted_crop_name.lower())
        
        # Calculate SHAP values
        shap_values = self.crop_explainer.shap_values(X_df)
        
        # Format can be list of arrays (one per class) or 3D array (n_samples, n_features, n_classes)
        if isinstance(shap_values, list):
            class_shap = shap_values[crop_idx][0]
        elif hasattr(shap_values, "shape") and len(shap_values.shape) == 3:
            class_shap = shap_values[0, :, crop_idx]
        else:
            class_shap = shap_values[0]
            
        feature_names = self.feature_cols
        values_dict = {f: float(val) for f, val in zip(feature_names, class_shap)}
        
        # Sort by absolute impact
        sorted_impact = sorted(values_dict.items(), key=lambda x: abs(x[1]), reverse=True)
        
        # Generate verbal summary
        verbal_insights = self._generate_crop_verbal_summary(sorted_impact, X_df.iloc[0], predicted_crop_name)
        
        # Plot SHAP contribution bar chart
        fig, ax = plt.subplots(figsize=(8, 4.5), dpi=120)
        y_pos = np.arange(len(sorted_impact))
        labels = [item[0] for item in sorted_impact[::-1]]
        scores = [item[1] for item in sorted_impact[::-1]]
        colors = ["#2ecc71" if s >= 0 else "#e74c3c" for s in scores]
        
        bars = ax.barh(y_pos, scores, color=colors, edgecolor="black", alpha=0.85)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=10, fontweight="bold")
        ax.axvline(0, color="gray", linestyle="--", linewidth=1.2)
        ax.set_xlabel("SHAP Impact on Recommendation Score (Positive = Favors Crop)", fontsize=10)
        ax.set_title(f"SHAP Feature Importance for {predicted_crop_name.capitalize()}", fontsize=12, fontweight="bold")
        
        # Annotate values
        for bar in bars:
            width = bar.get_width()
            align = "left" if width >= 0 else "right"
            offset = 0.005 if width >= 0 else -0.005
            ax.text(width + offset, bar.get_y() + bar.get_height() / 2, f"{width:+.2f}",
                    va="center", ha=align, fontsize=9, fontweight="bold", color="#333333")
            
        plt.tight_layout()
        
        return {
            "crop": predicted_crop_name,
            "feature_contributions": values_dict,
            "ranked_features": sorted_impact,
            "verbal_insights": verbal_insights,
            "figure": fig
        }

    def explain_fertilizer_quantity(self, X_reg: pd.DataFrame, predicted_qty: float) -> dict:
        """
        Calculates local SHAP values for the fertilizer dosage regressor.
        Explains why the model estimated a specific quantity (kg/acre).
        """
        X_df = X_reg[self.fert_reg_features].copy()
        shap_values = self.fert_reg_explainer.shap_values(X_df)
        
        if hasattr(shap_values, "shape") and len(shap_values.shape) > 1:
            local_shap = shap_values[0]
        else:
            local_shap = shap_values
            
        feature_names = self.fert_reg_features
        values_dict = {f: float(val) for f, val in zip(feature_names, local_shap)}
        sorted_impact = sorted(values_dict.items(), key=lambda x: abs(x[1]), reverse=True)
        
        # Plot
        fig, ax = plt.subplots(figsize=(8, 4.5), dpi=120)
        y_pos = np.arange(len(sorted_impact))
        labels = [item[0] for item in sorted_impact[::-1]]
        scores = [item[1] for item in sorted_impact[::-1]]
        colors = ["#3498db" if s >= 0 else "#f39c12" for s in scores]
        
        bars = ax.barh(y_pos, scores, color=colors, edgecolor="black", alpha=0.85)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=10, fontweight="bold")
        ax.axvline(0, color="gray", linestyle="--", linewidth=1.2)
        ax.set_xlabel("SHAP Impact on Dosage (kg/acre) (Positive = Increases Dose)", fontsize=10)
        ax.set_title(f"SHAP Explanations for Fertilizer Dosage ({predicted_qty} kg/acre)", fontsize=12, fontweight="bold")
        
        for bar in bars:
            width = bar.get_width()
            align = "left" if width >= 0 else "right"
            offset = 0.2 if width >= 0 else -0.2
            ax.text(width + offset, bar.get_y() + bar.get_height() / 2, f"{width:+.1f}",
                    va="center", ha=align, fontsize=9, fontweight="bold")
            
        plt.tight_layout()
        
        verbal = []
        for feature, val in sorted_impact[:3]:
            direction = "increased" if val > 0 else "reduced"
            verbal.append(f"**{feature}** {direction} the required dosage by {abs(val):.1f} kg/acre.")
            
        return {
            "feature_contributions": values_dict,
            "ranked_features": sorted_impact,
            "verbal_insights": verbal,
            "figure": fig
        }

    def _generate_crop_verbal_summary(self, sorted_impact: list, input_series: pd.Series, crop_name: str) -> list:
        insights = []
        positive_features = [item for item in sorted_impact if item[1] > 0]
        negative_features = [item for item in sorted_impact if item[1] < 0]
        
        if positive_features:
            top_pos = positive_features[0]
            val = input_series[top_pos[0]]
            insights.append(
                f"🌱 **Primary Driver:** Your soil/climate's **{top_pos[0]}** level ({val}) was the strongest factor "
                f"favouring **{crop_name.capitalize()}** (+{top_pos[1]:.2f} SHAP score contribution)."
            )
        if len(positive_features) > 1:
            second_pos = positive_features[1]
            val2 = input_series[second_pos[0]]
            insights.append(
                f"📈 **Supporting Factor:** **{second_pos[0]}** ({val2}) also positively supported "
                f"the agronomic suitability (+{second_pos[1]:.2f} SHAP)."
            )
        if negative_features:
            top_neg = negative_features[0]
            val_neg = input_series[top_neg[0]]
            insights.append(
                f"⚠️ **Limiting Factor:** **{top_neg[0]}** ({val_neg}) was slightly suboptimal for "
                f"ideal growth, exerting a drag ({top_neg[1]:.2f} SHAP), but overall conditions remained overwhelmingly favorable."
            )
            
        return insights

