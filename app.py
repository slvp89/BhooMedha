"""
Intelligent Crop and Fertilizer Recommendation System Using Explainable AI (XAI)

A unified decision-support platform integrating:
- Soil Anomaly Detection (Isolation Forest)
- Supervised Multi-Class Crop Recommendation (Random Forest Classifier)
- Fertilizer Type Prediction (Random Forest Classifier)
- Fertilizer Quantity Estimation in kg/acre (Random Forest Regressor)
- Explainable AI with SHAP (SHapley Additive exPlanations)
- Agronomic Nutrient Gap Calculation
- Natural vs Chemical Fertilizer Allocation & Carbon Footprint Analysis
- What-If Scenario Simulator
- SQLite History Logging & Report Export
"""

import os
import sys
import tempfile
os.environ["MPLCONFIGDIR"] = tempfile.gettempdir()

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import streamlit as st

# Add base directory to path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.anomaly_detector import SoilAnomalyDetector
from src.crop_recommender import CropRecommender
from src.fertilizer_engine import FertilizerEngine
from src.xai_explainer import AgronomyExplainer
from src.agronomy_rules import AgronomyRulesEngine
from src.report_parser import parse_soil_report_text, extract_text_from_pdf
from src.database import HistoryDatabase

# Page configuration
st.set_page_config(
    page_title="Intelligent Crop & Fertilizer Recommendation System (XAI)",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.1rem;
        font-weight: 700;
        color: #1b5e20;
        margin-bottom: 0.1rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #424242;
        margin-bottom: 1.2rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 8px;
        padding: 12px 16px;
        border-left: 5px solid #2e7d32;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
        margin-bottom: 12px;
    }
    .metric-card-danger {
        background-color: #fff3f3;
        border-radius: 8px;
        padding: 12px 16px;
        border-left: 5px solid #d32f2f;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
        margin-bottom: 12px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 48px;
        font-weight: 600;
        border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

# Cache system components for instant performance
@st.cache_resource
def load_components():
    models_dir = os.path.join(BASE_DIR, "models")
    detector = SoilAnomalyDetector(models_dir)
    crop_rec = CropRecommender(models_dir)
    fert_eng = FertilizerEngine(models_dir)
    explainer = AgronomyExplainer(models_dir)
    rules_eng = AgronomyRulesEngine()
    db = HistoryDatabase()
    return detector, crop_rec, fert_eng, explainer, rules_eng, db

detector, crop_recommender, fert_engine, explainer, rules_engine, db = load_components()

# Sidebar: Project Synopsis & Credits
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/sprout.png", width=64)
    st.markdown("### **Project Synopsis**")
    st.markdown("""
    **Intelligent Crop & Fertilizer Recommendation System**  
    *Using Explainable AI (XAI)*
    """)
    st.markdown("---")
    st.markdown("### 🌍 **SDG Alignment**")
    st.markdown("""
    - **SDG 2:** Zero Hunger (Precision productivity)
    - **SDG 12:** Responsible Production & Consumption
    - **SDG 15:** Life on Land (Soil health preservation)
    """)
    st.markdown("---")
    st.info("System Ready | Models: Random Forest & Isolation Forest | Explainability: SHAP")

# App Header
st.markdown('<div class="main-header">🌾 Intelligent Crop and Fertilizer Recommendation System</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Explainable Machine Learning Decision-Support System for Precision Agriculture & Sustainable Soil Management</div>', unsafe_allow_html=True)

# Main Navigation Tabs
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🌱 Recommendation Studio",
    "🔍 Explainable AI (SHAP)",
    "⚖️ Natural vs Chemical Allocation",
    "🧪 What-If Simulator",
    "📜 History & Export",
    "📘 Project Synopsis & Architecture"
])

# Initialize session state for persistence across tabs
if "current_soil" not in st.session_state:
    st.session_state.current_soil = {
        "N": 85.0, "P": 48.0, "K": 40.0, "pH": 6.5,
        "organic_carbon": 0.85, "temperature": 25.0, "humidity": 80.0, "rainfall": 210.0
    }
if "latest_result" not in st.session_state:
    st.session_state.latest_result = None

# =====================================================================
# TAB 1: RECOMMENDATION STUDIO (Core Workflow)
# =====================================================================
with tab1:
    st.markdown("### 1. Soil & Environmental Parameters Input")
    
    input_mode = st.radio(
        "Select Input Method:",
        ["Manual Parametric Entry", "Upload Soil Test Report (PDF/Text)", "Load Curated Regional Presets"],
        horizontal=True
    )
    
    col_input, col_meta = st.columns([2, 1])
    
    if input_mode == "Manual Parametric Entry":
        with col_input:
            c1, c2, c3, c4 = st.columns(4)
            n_val = c1.number_input("Nitrogen (N) [kg/ha]", min_value=0.0, max_value=400.0, value=float(st.session_state.current_soil["N"]), step=1.0)
            p_val = c2.number_input("Phosphorus (P) [kg/ha]", min_value=0.0, max_value=300.0, value=float(st.session_state.current_soil["P"]), step=1.0)
            k_val = c3.number_input("Potassium (K) [kg/ha]", min_value=0.0, max_value=400.0, value=float(st.session_state.current_soil["K"]), step=1.0)
            ph_val = c4.number_input("Soil Reaction (pH)", min_value=1.0, max_value=14.0, value=float(st.session_state.current_soil["pH"]), step=0.1)
            
            c5, c6, c7, c8 = st.columns(4)
            oc_val = c5.number_input("Organic Carbon (%)", min_value=0.0, max_value=10.0, value=float(st.session_state.current_soil["organic_carbon"]), step=0.05)
            temp_val = c6.number_input("Temperature (°C)", min_value=0.0, max_value=60.0, value=float(st.session_state.current_soil["temperature"]), step=0.5)
            hum_val = c7.number_input("Humidity (%)", min_value=5.0, max_value=100.0, value=float(st.session_state.current_soil["humidity"]), step=1.0)
            rain_val = c8.number_input("Rainfall (mm)", min_value=0.0, max_value=3500.0, value=float(st.session_state.current_soil["rainfall"]), step=5.0)
            
            soil_data = {
                "N": n_val, "P": p_val, "K": k_val, "pH": ph_val,
                "organic_carbon": oc_val, "temperature": temp_val, "humidity": hum_val, "rainfall": rain_val
            }
            st.session_state.current_soil = soil_data
            
    elif input_mode == "Upload Soil Test Report (PDF/Text)":
        with col_input:
            uploaded_file = st.file_uploader("Upload Soil Health Card or Lab Test Report (PDF or TXT):", type=["pdf", "txt"])
            if uploaded_file is not None:
                file_bytes = uploaded_file.read()
                if uploaded_file.name.endswith(".pdf"):
                    raw_text = extract_text_from_pdf(file_bytes)
                else:
                    raw_text = file_bytes.decode("utf-8", errors="ignore")
                    
                parsed_res = parse_soil_report_text(raw_text)
                if parsed_res["success"]:
                    st.success("✅ Soil report parsed successfully!")
                    soil_data = parsed_res["extracted_parameters"]
                    st.session_state.current_soil = soil_data
                    st.json(soil_data)
                else:
                    st.warning("Could not extract all core NPK-pH parameters automatically. Please review extracted logs:")
                    st.write(parsed_res["matched_logs"])
                    soil_data = st.session_state.current_soil
            else:
                st.info("Tip: You can use sample reports from `sample_reports/sample_soil_report_punjab.pdf` or `karnataka.pdf`.")
                soil_data = st.session_state.current_soil
                
    else: # Regional Presets
        with col_input:
            preset = st.selectbox(
                "Select a predefined agricultural test case:",
                [
                    "Punjab Alluvial Plain (High Moisture Paddy/Wheat soil)",
                    "Karnataka Chikmagalur Laterite (Plantation Coffee/Maize soil)",
                    "Maharashtra Vertisol (Cotton/Black soil)",
                    "Semi-Arid Rajasthan (Sandy Pulses/Mothbeans soil)",
                    "Extreme Anomalous / Corrupted Sensor Reading (Negative Test)"
                ]
            )
            if "Punjab" in preset:
                soil_data = {"N": 82.0, "P": 50.0, "K": 42.0, "pH": 6.4, "organic_carbon": 0.85, "temperature": 24.5, "humidity": 82.0, "rainfall": 225.0}
            elif "Karnataka" in preset:
                soil_data = {"N": 98.0, "P": 30.0, "K": 32.0, "pH": 6.7, "organic_carbon": 1.25, "temperature": 25.5, "humidity": 60.0, "rainfall": 160.0}
            elif "Maharashtra" in preset:
                soil_data = {"N": 118.0, "P": 46.0, "K": 22.0, "pH": 7.0, "organic_carbon": 0.62, "temperature": 24.5, "humidity": 78.0, "rainfall": 85.0}
            elif "Rajasthan" in preset:
                soil_data = {"N": 22.0, "P": 45.0, "K": 20.0, "pH": 6.9, "organic_carbon": 0.38, "temperature": 28.0, "humidity": 52.0, "rainfall": 50.0}
            else:
                soil_data = {"N": 850.0, "P": 40.0, "K": 40.0, "pH": 13.5, "organic_carbon": 9.5, "temperature": 55.0, "humidity": 80.0, "rainfall": 200.0}
            st.session_state.current_soil = soil_data
            st.dataframe(pd.DataFrame([soil_data]), use_container_width=True)

    with col_meta:
        st.markdown("#### 🔬 Unsupervised Soil Anomaly Check")
        anomaly_check = detector.validate_and_detect(soil_data)
        
        if anomaly_check["is_anomalous"]:
            st.error("🚨 **Anomaly Flagged by Isolation Forest & Agronomic Bounds!**")
            for flag in anomaly_check["flags"]:
                st.write(f"- {flag}")
            st.warning(anomaly_check["advice"])
        else:
            st.success("✅ **Soil Quality Verified**")
            st.write(f"Normality Confidence: **{anomaly_check['normality_confidence']}%**")
            st.write(f"Isolation Forest Score: `{anomaly_check['anomaly_score']}`")
            st.caption("Readings are biologically consistent with agricultural soil standards.")

    st.markdown("---")
    sample_note = st.text_input("Sample Identifier / Field Note (optional):", value="Field-North-Block-A")
    
    if st.button("🚀 Generate Crop & Fertilizer Recommendation", type="primary", use_container_width=True):
        with st.spinner("Processing through supervised classifiers, regressor, and SHAP explainer..."):
            # 1. Predict Crop
            crop_res = crop_recommender.predict(soil_data, top_k=5)
            # 2. Predict Fertilizer
            fert_res = fert_engine.predict_fertilizer(soil_data, crop_res["primary_crop"])
            
            # Save into session state
            st.session_state.latest_result = {
                "soil": soil_data,
                "crop": crop_res,
                "fertilizer": fert_res,
                "anomaly": anomaly_check
            }
            
            # Save into SQLite database
            db.insert_record({
                **soil_data,
                "sample_id": sample_note,
                "is_anomalous": anomaly_check["is_anomalous"],
                "anomaly_score": anomaly_check["anomaly_score"],
                "recommended_crop": crop_res["primary_crop"],
                "crop_confidence": crop_res["confidence_percentage"],
                "recommended_fertilizer": fert_res["recommended_fertilizer"],
                "fertilizer_dosage_kg": fert_res["recommended_quantity_kg_acre"],
                "notes": sample_note
            })

    # Display results if available
    if st.session_state.latest_result is not None:
        res = st.session_state.latest_result
        crop_data = res["crop"]
        fert_data = res["fertilizer"]
        
        st.markdown("### 2. Integrated Decision-Support Results")
        
        col_res1, col_res2, col_res3 = st.columns(3)
        with col_res1:
            st.markdown(f"""
            <div class="metric-card">
                <h4 style="margin:0; color:#1b5e20;">🌱 Recommended Crop</h4>
                <h2 style="margin:4px 0; color:#2e7d32;">{crop_data['primary_crop_display']}</h2>
                <p style="margin:0;">Model Confidence: <b>{crop_data['confidence_percentage']}%</b></p>
            </div>
            """, unsafe_allow_html=True)
            
        with col_res2:
            st.markdown(f"""
            <div class="metric-card">
                <h4 style="margin:0; color:#0d47a1;">🧪 Recommended Fertilizer</h4>
                <h2 style="margin:4px 0; color:#1565c0;">{fert_data['recommended_fertilizer']}</h2>
                <p style="margin:0;">Classifier Confidence: <b>{fert_data['confidence_percentage']}%</b></p>
            </div>
            """, unsafe_allow_html=True)
            
        with col_res3:
            st.markdown(f"""
            <div class="metric-card">
                <h4 style="margin:0; color:#e65100;">⚖️ Recommended Dosage</h4>
                <h2 style="margin:4px 0; color:#ef6c00;">{fert_data['recommended_quantity_kg_acre']} <span style="font-size:1.2rem;">kg / acre</span></h2>
                <p style="margin:0;">Precision Regressor Estimate</p>
            </div>
            """, unsafe_allow_html=True)

        col_left, col_right = st.columns([1, 1])
        
        with col_left:
            st.markdown("#### 🏆 Top Crop Suitability Probabilities")
            cand_df = pd.DataFrame(crop_data["top_candidates"])
            fig_bar, ax_bar = plt.subplots(figsize=(6, 3))
            ax_bar.barh(cand_df["crop_display"][::-1], cand_df["confidence_pct"][::-1], color="#2e7d32")
            ax_bar.set_xlabel("Model Confidence (%)")
            for i, v in enumerate(cand_df["confidence_pct"][::-1]):
                ax_bar.text(v + 1, i, f"{v}%", va="center", fontweight="bold")
            ax_bar.set_xlim(0, 105)
            st.pyplot(fig_bar)
            
        with col_right:
            st.markdown("#### 📊 Soil Nutrient Gap vs Optimal Crop Benchmark")
            gap = fert_data["nutrient_gap"]
            gap_rows = [
                {"Nutrient": "Nitrogen (N)", "Actual (kg/ha)": gap["actual"]["N"], "Target (kg/ha)": gap["target"]["N"], "Deficit Gap": gap["gap"]["N"], "Status": gap["status"]["N"]},
                {"Nutrient": "Phosphorus (P)", "Actual (kg/ha)": gap["actual"]["P"], "Target (kg/ha)": gap["target"]["P"], "Deficit Gap": gap["gap"]["P"], "Status": gap["status"]["P"]},
                {"Nutrient": "Potassium (K)", "Actual (kg/ha)": gap["actual"]["K"], "Target (kg/ha)": gap["target"]["K"], "Deficit Gap": gap["gap"]["K"], "Status": gap["status"]["K"]},
                {"Nutrient": "Organic Carbon (%)", "Actual (%)": gap["actual"]["organic_carbon"], "Target (%)": gap["target"]["organic_carbon"], "Deficit Gap": gap["gap"]["organic_carbon"], "Status": gap["status"]["organic_carbon"]},
                {"Nutrient": "Soil Reaction (pH)", "Actual": gap["actual"]["pH"], "Target": gap["target"]["pH"], "Deficit Gap": gap["gap"]["pH"], "Status": "Optimal" if abs(gap["gap"]["pH"]) < 0.5 else "Adjust"}
            ]
            st.dataframe(pd.DataFrame(gap_rows), use_container_width=True)

        st.markdown("#### 📅 Agronomic Application Schedule (Split Dosing)")
        sched_cols = st.columns(len(fert_data["schedule"]))
        for idx, step in enumerate(fert_data["schedule"]):
            with sched_cols[idx]:
                st.info(f"**{step['stage']}**\n\n📌 **{step['dosage_kg']} kg/acre**\n\n{step['description']}")

# =====================================================================
# TAB 2: EXPLAINABLE AI (SHAP XAI HUB)
# =====================================================================
with tab2:
    st.markdown("### 🔍 Explainable AI (SHAP) Insights")
    st.markdown("""
    Black-box predictions in agriculture can risk farmer livelihoods. **SHAP (SHapley Additive exPlanations)** 
    grounds the model's decisions into game-theoretic feature attributions, revealing *why* a specific crop and fertilizer dosage were prescribed.
    """)
    
    if st.session_state.latest_result is None:
        st.info("💡 Run a recommendation in the **Recommendation Studio** tab first to inspect SHAP explanations.")
    else:
        res = st.session_state.latest_result
        current_crop = res["crop"]["primary_crop"]
        
        st.markdown(f"#### 1. Why did the AI recommend **{current_crop.capitalize()}**?")
        with st.spinner("Generating SHAP TreeExplainer attributions..."):
            crop_exp = explainer.explain_crop_prediction(res["crop"]["input_df"], current_crop)
            
            c_plot, c_text = st.columns([1.2, 1])
            with c_plot:
                st.pyplot(crop_exp["figure"])
            with c_text:
                st.markdown("##### 📝 Natural Language Agronomic Explanations")
                for insight in crop_exp["verbal_insights"]:
                    st.write(insight)
                st.caption("Green bars indicate soil/environmental factors pushing the model towards this crop. Red bars indicate limiting factors.")
                
        st.markdown("---")
        st.markdown(f"#### 2. What influenced the Fertilizer Dosage ({res['fertilizer']['recommended_quantity_kg_acre']} kg/acre)?")
        with st.spinner("Explaining fertilizer regression dosage..."):
            fert_exp = explainer.explain_fertilizer_quantity(
                res["fertilizer"]["X_reg"],
                res["fertilizer"]["recommended_quantity_kg_acre"]
            )
            
            f_plot, f_text = st.columns([1.2, 1])
            with f_plot:
                st.pyplot(fert_exp["figure"])
            with f_text:
                st.markdown("##### 📝 Dosage Drivers")
                for item in fert_exp["verbal_insights"]:
                    st.write(f"- {item}")
                st.caption("Blue bars show parameters increasing the fertilizer dose (e.g. soil nutrient deficit); Orange bars show parameters mitigating the dose.")

# =====================================================================
# TAB 3: NATURAL VS CHEMICAL ALLOCATION & ESG IMPACT
# =====================================================================
with tab3:
    st.markdown("### ⚖️ Integrated Plant Nutrition System (IPNS) & Carbon Impact")
    st.markdown("""
    Over-reliance on synthetic fertilizers causes soil salinization, nitrogen leaching, and greenhouse gas emissions.
    This module uses rule-based agronomic guidelines to substitute synthetic chemical fertilizers with natural organic amendments.
    """)
    
    if st.session_state.latest_result is None:
        base_fert = "Urea"
        base_qty = 95.0
    else:
        base_fert = st.session_state.latest_result["fertilizer"]["recommended_fertilizer"]
        base_qty = st.session_state.latest_result["fertilizer"]["recommended_quantity_kg_acre"]
        
    c_alloc1, c_alloc2 = st.columns([1, 1])
    with c_alloc1:
        org_pct = st.slider("Organic Amendment Share (%)", min_value=0, max_value=100, value=50, step=10,
                            help="0% = 100% Chemical (Conventional), 50% = Integrated (Recommended), 100% = Certified Organic")
        org_source = st.selectbox("Preferred Organic Source:", ["Vermicompost", "Farmyard Manure (FYM)", "Neem Cake"])
        
    alloc_result = rules_engine.allocate_fertilizer(
        fert_type=base_fert,
        total_chemical_kg=base_qty,
        organic_percentage=float(org_pct),
        organic_source=org_source
    )
    
    with c_alloc2:
        st.markdown("#### 📦 Prescribed Allocation Plan")
        st.write(f"**Strategy:** {alloc_result['strategy']}")
        st.markdown(f"- 🧪 **Supplementary Chemical Fertilizer ({base_fert}):** `{alloc_result['allocated_chemical_kg']} kg / acre`")
        st.markdown(f"- 🪱 **Natural Organic Amendment ({org_source}):** `{alloc_result['allocated_organic_kg']} kg / acre`")
        st.markdown(f"- 🍂 **Soil Organic Carbon Enriched:** `{alloc_result['environmental_analysis']['soil_carbon_enriched_kg']} kg / acre`")

    st.markdown("---")
    st.markdown("#### 💰 Economic & 🌿 Carbon Footprint Comparison")
    
    m1, m2, m3, m4 = st.columns(4)
    econ = alloc_result["economic_analysis"]
    env = alloc_result["environmental_analysis"]
    
    m1.metric("100% Chemical Baseline Cost", f"₹ {econ['chemical_baseline_cost_inr']}")
    m2.metric("Integrated Plan Total Cost", f"₹ {econ['total_integrated_cost_inr']}", delta=f"₹ {econ['cost_difference_inr']} diff")
    m3.metric("Baseline Carbon Footprint", f"{env['chemical_baseline_carbon_kg_co2e']} kg CO₂e")
    m4.metric("Carbon Emissions Saved", f"{env['carbon_saved_kg_co2e']} kg CO₂e", delta=f"-{env['carbon_reduction_percentage']}% CO₂e")

    # Comparative charts
    c_fig1, c_fig2 = st.columns(2)
    with c_fig1:
        fig_cost, ax_cost = plt.subplots(figsize=(5, 3))
        ax_cost.bar(["100% Chemical", "Integrated Plan"], [econ["chemical_baseline_cost_inr"], econ["total_integrated_cost_inr"]], color=["#7f8c8d", "#27ae60"])
        ax_cost.set_ylabel("Total Input Cost (₹ / acre)")
        ax_cost.set_title("Economic Comparison per Acre")
        for i, v in enumerate([econ["chemical_baseline_cost_inr"], econ["total_integrated_cost_inr"]]):
            ax_cost.text(i, v + 20, f"₹{v}", ha="center", fontweight="bold")
        st.pyplot(fig_cost)
        
    with c_fig2:
        fig_co2, ax_co2 = plt.subplots(figsize=(5, 3))
        ax_co2.bar(["100% Chemical", "Integrated Plan"], [env["chemical_baseline_carbon_kg_co2e"], env["integrated_carbon_kg_co2e"]], color=["#c0392b", "#2980b9"])
        ax_co2.set_ylabel("Carbon Footprint (kg CO₂e / acre)")
        ax_co2.set_title("GHG Emissions Comparison")
        for i, v in enumerate([env["chemical_baseline_carbon_kg_co2e"], env["integrated_carbon_kg_co2e"]]):
            ax_co2.text(i, v + 5, f"{v} kg", ha="center", fontweight="bold")
        st.pyplot(fig_co2)

    st.markdown("#### 🎯 Sustainable Development Goal (SDG) Impact")
    sdg = alloc_result["sdg_impact"]
    st.info(f"🌾 **SDG 2 (Zero Hunger):** {sdg['sdg_2']}")
    st.success(f"♻️ **SDG 12 (Responsible Consumption):** {sdg['sdg_12']}")
    st.warning(f"🌍 **SDG 15 (Life on Land):** {sdg['sdg_15']}")

# =====================================================================
# TAB 4: WHAT-IF SCENARIO SIMULATOR
# =====================================================================
with tab4:
    st.markdown("### 🧪 Interactive What-If Scenario Simulator")
    st.markdown("""
    Explore how changes in climate (e.g. monsoon rainfall), soil degradation (loss of nitrogen/carbon), 
    or regenerative interventions (applying biochar/compost to raise pH and organic matter) alter recommendations.
    """)
    
    base_soil = st.session_state.current_soil.copy()
    
    st.markdown("#### Adjust What-If Parameters:")
    sim_c1, sim_c2, sim_c3, sim_c4 = st.columns(4)
    w_n = sim_c1.slider("What-If Nitrogen (kg/ha)", 10.0, 200.0, float(base_soil["N"]), 5.0)
    w_p = sim_c2.slider("What-If Phosphorus (kg/ha)", 5.0, 150.0, float(base_soil["P"]), 5.0)
    w_k = sim_c3.slider("What-If Potassium (kg/ha)", 5.0, 200.0, float(base_soil["K"]), 5.0)
    w_ph = sim_c4.slider("What-If Soil pH", 4.5, 9.0, float(base_soil["pH"]), 0.1)
    
    sim_c5, sim_c6, sim_c7, sim_c8 = st.columns(4)
    w_oc = sim_c5.slider("What-If Organic Carbon (%)", 0.2, 2.5, float(base_soil["organic_carbon"]), 0.05)
    w_temp = sim_c6.slider("What-If Temperature (°C)", 10.0, 42.0, float(base_soil["temperature"]), 0.5)
    w_hum = sim_c7.slider("What-If Humidity (%)", 15.0, 99.0, float(base_soil["humidity"]), 1.0)
    w_rain = sim_c8.slider("What-If Rainfall (mm)", 20.0, 1500.0, float(base_soil["rainfall"]), 10.0)
    
    whatif_soil = {
        "N": w_n, "P": w_p, "K": w_k, "pH": w_ph,
        "organic_carbon": w_oc, "temperature": w_temp, "humidity": w_hum, "rainfall": w_rain
    }
    
    # Run predictions on both
    orig_crop = crop_recommender.predict(base_soil)
    orig_fert = fert_engine.predict_fertilizer(base_soil, orig_crop["primary_crop"])
    
    sim_crop = crop_recommender.predict(whatif_soil)
    sim_fert = fert_engine.predict_fertilizer(whatif_soil, sim_crop["primary_crop"])
    
    st.markdown("---")
    st.markdown("#### 🔄 Dynamic Comparison: Base Soil vs What-If Scenario")
    
    comp_c1, comp_c2 = st.columns(2)
    with comp_c1:
        st.markdown("##### 📌 Base Scenario")
        st.write(f"- **Recommended Crop:** `{orig_crop['primary_crop_display']}` ({orig_crop['confidence_percentage']}%)")
        st.write(f"- **Recommended Fertilizer:** `{orig_fert['recommended_fertilizer']}`")
        st.write(f"- **Required Dosage:** `{orig_fert['recommended_quantity_kg_acre']} kg/acre`")
        
    with comp_c2:
        st.markdown("##### ⚡ Simulated What-If Scenario")
        is_changed = sim_crop['primary_crop'] != orig_crop['primary_crop']
        badge = "🔄 Crop Shifted!" if is_changed else "🌱 Crop Maintained"
        st.write(f"- **Recommended Crop:** `{sim_crop['primary_crop_display']}` ({sim_crop['confidence_percentage']}%) **{badge}**")
        st.write(f"- **Recommended Fertilizer:** `{sim_fert['recommended_fertilizer']}`")
        qty_diff = round(sim_fert['recommended_quantity_kg_acre'] - orig_fert['recommended_quantity_kg_acre'], 1)
        st.write(f"- **Required Dosage:** `{sim_fert['recommended_quantity_kg_acre']} kg/acre` (Shift: `{qty_diff:+} kg/acre`)")

# =====================================================================
# TAB 5: HISTORY & EXPORT
# =====================================================================
with tab5:
    st.markdown("### 📜 Recommendation History & Report Export")
    st.markdown("All queries and recommendations are recorded in the local SQLite database.")
    
    history_df = db.get_all_records()
    if history_df.empty:
        st.info("No saved records yet. Perform a recommendation in Tab 1 to populate history.")
    else:
        st.dataframe(history_df, use_container_width=True)
        
        c_exp1, c_exp2 = st.columns(2)
        with c_exp1:
            csv_data = history_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 Download History as CSV",
                data=csv_data,
                file_name="crop_fertilizer_recommendation_history.csv",
                mime="text/csv"
            )
        with c_exp2:
            if st.button("🗑️ Clear All Historical Records"):
                db.clear_records()
                st.success("History database cleared.")
                st.rerun()

# =====================================================================
# TAB 6: PROJECT SYNOPSIS & ARCHITECTURE
# =====================================================================
with tab6:
    st.markdown("### 📘 Academic Project Details & Model Architecture")
    st.markdown("""
    **Project Title:** INTELLIGENT CROP AND FERTILIZER RECOMMENDATION SYSTEM  
    """)
    
    st.markdown("#### 1. Machine Learning System Architecture")
    st.markdown("""
    ```
    ┌───────────────────────┐       ┌────────────────────────┐
    │  Soil Test Readings   │  ──>  │  Isolation Forest      │ ──> [Flag Anomaly / Check Hard Bounds]
    │  (Manual / PDF OCR)   │       │  Anomaly Detector      │
    └───────────────────────┘       └────────────────────────┘
                │
                ▼
    ┌───────────────────────┐
    │ Crop Recommendation   │ ──> Multi-class Random Forest (98.86% Accuracy, 22 Crops)
    │ Model                 │ ──> SHAP TreeExplainer Local Attribution
    └───────────────────────┘
                │
                ▼
    ┌───────────────────────┐
    │ Fertilizer Classifier │ ──> Random Forest Classifier (90.72% Accuracy, 10 Formulations)
    │ & Regressor           │ ──> Random Forest Regressor (MAE: 3.57 kg/acre, R²: 0.963)
    └───────────────────────┘
                │
                ▼
    ┌───────────────────────┐
    │ Agronomic Rules       │ ──> Nutrient Gap Analysis (ΔN, ΔP, ΔK, ΔOC, ΔpH)
    │ & Sustainability Hub  │ ──> Natural vs Chemical Allocation (INM / IPNS)
    │                       │ ──> Carbon Footprint (kg CO2e) & Cost Savings (₹)
    └───────────────────────┘
    ```
    """)
    
    # Load and display model metrics
    metrics_path = os.path.join(BASE_DIR, "models", "model_metrics.json")
    if os.path.exists(metrics_path):
        with open(metrics_path, "r") as f:
            metrics_data = f.read()
        st.markdown("#### 2. Trained Model Evaluation Metrics")
        st.json(metrics_data)
        
    st.markdown("#### 3. SDG Alignment Summary")
    st.markdown("""
    - **SDG 2 (Zero Hunger):** Guides smallholder farmers to select optimal crops and balanced nutrition to prevent crop failure and maximize yield stability.
    - **SDG 12 (Responsible Consumption & Production):** Replaces excessive synthetic fertilizer dosage with balanced organic amendments, mitigating chemical runoff into water bodies.
    - **SDG 15 (Life on Land):** Rebuilds soil organic carbon, protects beneficial microbial fauna, and stops soil acidification.
    """)

