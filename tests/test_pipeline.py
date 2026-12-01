"""
Comprehensive End-to-End Test Suite
Tests every core component of the Intelligent Crop & Fertilizer Recommendation System.
"""

import os
import sys
import pytest
import pandas as pd

# Add project root to path
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, base_dir)

from src.anomaly_detector import SoilAnomalyDetector
from src.crop_recommender import CropRecommender
from src.fertilizer_engine import FertilizerEngine
from src.xai_explainer import AgronomyExplainer
from src.agronomy_rules import AgronomyRulesEngine
from src.report_parser import parse_soil_report_text, extract_text_from_pdf
from src.database import HistoryDatabase

@pytest.fixture(scope="session")
def models_dir():
    return os.path.join(base_dir, "models")

@pytest.fixture(scope="session")
def sample_soil():
    return {
        "N": 82.0,
        "P": 50.0,
        "K": 42.0,
        "pH": 6.4,
        "organic_carbon": 0.85,
        "temperature": 24.5,
        "humidity": 82.0,
        "rainfall": 220.0
    }

def test_anomaly_detection_normal(sample_soil, models_dir):
    detector = SoilAnomalyDetector(models_dir)
    res = detector.validate_and_detect(sample_soil)
    assert not res["is_anomalous"], f"Expected normal soil, got flags: {res['flags']}"
    assert res["normality_confidence"] > 50.0

def test_anomaly_detection_outliers(models_dir):
    detector = SoilAnomalyDetector(models_dir)
    
    # 1. Impossible pH
    bad_ph = {"N": 80, "P": 40, "K": 40, "pH": 1.5, "organic_carbon": 0.8, "temperature": 25, "humidity": 80, "rainfall": 200}
    res_ph = detector.validate_and_detect(bad_ph)
    assert res_ph["is_anomalous"]
    assert res_ph["is_hard_anomaly"]
    
    # 2. Extreme Nitrogen Spike
    bad_n = {"N": 890, "P": 40, "K": 40, "pH": 6.5, "organic_carbon": 0.8, "temperature": 25, "humidity": 80, "rainfall": 200}
    res_n = detector.validate_and_detect(bad_n)
    assert res_n["is_anomalous"]

def test_crop_recommender(sample_soil, models_dir):
    recommender = CropRecommender(models_dir)
    res = recommender.predict(sample_soil, top_k=5)
    
    assert res["primary_crop"] == "rice"
    assert res["confidence_percentage"] > 70.0
    assert len(res["top_candidates"]) == 5
    assert res["crop_agronomic_profile"]["fert_preference"] == "Urea"

def test_fertilizer_engine(sample_soil, models_dir):
    engine = FertilizerEngine(models_dir)
    res = engine.predict_fertilizer(sample_soil, "rice")
    
    assert res["recommended_fertilizer"] in ["Urea", "DAP", "28-28-0", "17-17-17"]
    assert 40.0 <= res["recommended_quantity_kg_acre"] <= 180.0
    assert len(res["schedule"]) >= 2
    
    # Check nutrient gap
    gap = res["nutrient_gap"]
    assert "N" in gap["gap"]
    assert "P" in gap["gap"]
    assert "K" in gap["gap"]

def test_agronomy_rules():
    rules = AgronomyRulesEngine()
    alloc = rules.allocate_fertilizer(
        fert_type="Urea",
        total_chemical_kg=100.0,
        organic_percentage=50.0,
        organic_source="Vermicompost"
    )
    
    assert alloc["allocated_chemical_kg"] == 50.0
    assert alloc["allocated_organic_kg"] > 0
    assert alloc["environmental_analysis"]["carbon_reduction_percentage"] > 0
    assert alloc["environmental_analysis"]["soil_carbon_enriched_kg"] > 0

def test_report_parser():
    txt_path = os.path.join(base_dir, "sample_reports", "sample_soil_report_punjab.txt")
    with open(txt_path, "r", encoding="utf-8") as f:
        text = f.read()
    parsed = parse_soil_report_text(text)
    
    assert parsed["success"]
    assert parsed["extracted_parameters"]["N"] == 85.0
    assert parsed["extracted_parameters"]["P"] == 52.0
    assert parsed["extracted_parameters"]["K"] == 42.0
    assert parsed["extracted_parameters"]["pH"] == 6.45

def test_pdf_report_parser():
    pdf_path = os.path.join(base_dir, "sample_reports", "sample_soil_report_punjab.pdf")
    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()
    text = extract_text_from_pdf(pdf_bytes)
    assert len(text) > 50
    parsed = parse_soil_report_text(text)
    assert parsed["success"]
    assert parsed["extracted_parameters"]["N"] == 85.0

def test_xai_explainer(sample_soil, models_dir):
    explainer = AgronomyExplainer(models_dir)
    recommender = CropRecommender(models_dir)
    crop_res = recommender.predict(sample_soil)
    
    # Explain crop
    crop_exp = explainer.explain_crop_prediction(crop_res["input_df"], crop_res["primary_crop"])
    assert len(crop_exp["ranked_features"]) == 8
    assert len(crop_exp["verbal_insights"]) > 0
    assert crop_exp["figure"] is not None

def test_database_logging(sample_soil):
    db_path = os.path.join(base_dir, "data", "test_temp_history.db")
    if os.path.exists(db_path):
        os.remove(db_path)

    db = HistoryDatabase(db_path)
    rec_id = db.insert_record({
        **sample_soil,
        "sample_id": "TEST-01",
        "recommended_crop": "rice",
        "crop_confidence": 98.5,
        "recommended_fertilizer": "Urea",
        "fertilizer_dosage_kg": 95.0,
        "notes": "Automated unit test record"
    })
    assert rec_id == 1
    
    df = db.get_all_records()
    assert len(df) == 1
    assert df.iloc[0]["recommended_crop"] == "rice"
    
    if os.path.exists(db_path):
        os.remove(db_path)


def test_crop_irrigation_planner():
    """Verify ICAR / FAO-56 water supply & irrigation planner covers all 22 crops cleanly."""
    from src.advisory_features import CROP_IRRIGATION_DB, calculate_crop_irrigation_plan

    assert len(CROP_IRRIGATION_DB) == 22
    plan_1ac = calculate_crop_irrigation_plan(
        crop_key="coffee",
        rainfall_mm=220.0,
        temperature_c=24.0,
        humidity_pct=78.0,
        farm_acres=1.0,
        organic_carbon=0.9,
    )
    plan_2ac = calculate_crop_irrigation_plan(
        crop_key="coffee",
        rainfall_mm=220.0,
        temperature_c=24.0,
        humidity_pct=78.0,
        farm_acres=2.0,
        organic_carbon=0.9,
    )
    assert plan_1ac["net_irrigation_mm"] > 0
    assert plan_1ac["liters_per_day"] > 0
    assert plan_1ac["peak_liters_per_day"] >= plan_1ac["liters_per_day"]
    assert plan_1ac["water_saved_pct"] > 0
    assert len(plan_1ac["stage_schedule"]) == 4
    assert all(s["liters_per_day"] > 0 for s in plan_1ac["stage_schedule"])
    assert sum(s["share_pct"] for s in plan_1ac["stage_schedule"]) == 100
    assert abs(plan_2ac["total_liters_season"] - 2 * plan_1ac["total_liters_season"]) <= 2


