# 🌾 BhūMedhā (भूमेधा) — Intelligence Rooted in Nature.

### AI-Powered Crop & Fertilizer Recommendation System Using Explainable AI (XAI)

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-AgriTech%20Platform-1b5e20)](https://streamlit.io)

> **Bhū (भू):** Earth, land, or soil  •  **Medhā (मेधा):** Intelligence, wisdom, or intellect  
> **Welcome to BhūMedhā** — where agricultural wisdom meets artificial intelligence. Discover smarter crop and fertilizer recommendations through intelligent soil analysis and machine learning.

**Domain:** Agricultural Artificial Intelligence & Precision Farming  
**Institution:** RNS Institute of Technology, Dept. of MCA, Bengaluru  

---

## 📌 Executive Summary
Agriculture demands timely, accurate, and localized decisions regarding crop selection and fertilizer management. Most existing agricultural ML tools act as opaque "black boxes" designed for a single isolated task (crop selection *or* fertilizer type), offering no transparency into *why* a particular decision was reached, failing to flag erroneous sensor readings, and ignoring the environmental carbon footprint of excess chemical applications.

This system provides a unified, explainable decision-support workflow integrating:
1. **Unsupervised Soil Anomaly Detection (Isolation Forest)** to catch erroneous/outlier readings.
2. **Supervised Multi-Class Crop Recommendation (Random Forest Classifier)** across 22 crops with **98.86% accuracy**.
3. **Fertilizer Classification (Random Forest Classifier)** across 10 formulations with **90.72% accuracy**.
4. **Fertilizer Dosage Regression (Random Forest Regressor)** estimating exact required application in kg/acre ($R^2 = 0.963$, $\text{MAE} = 3.57\text{ kg/acre}$).
5. **Explainable AI (SHAP)** delivering local game-theoretic feature attribution and verbal plain-English explanations.
6. **Agronomic Nutrient Gap Analysis** comparing current soil metrics ($N, P, K, pH, OC$) against benchmark crop requirements.
7. **Natural vs Chemical Allocation (INM / IPNS)** with cost (₹/acre) and carbon footprint ($\text{kg } CO_2e/\text{acre}$) comparisons.
8. **Interactive What-If Scenario Simulator** for climate and soil amendment forecasting.
9. **Soil Report Parser (Extended Feature)** supporting PDF and text test cards with automated regex parsing.
10. **SQLite History Logging** for auditing and historical report downloads.

---

## 🏗️ System Architecture

```
                                  [ User Input ]
                   ┌─────────────────────┴─────────────────────┐
                   │                                           │
         [ Manual Soil & Climate ]                  [ Soil Test Report PDF/TXT ]
         (N, P, K, pH, OC, Temp, Hum, Rain)                     │ (pypdf + regex)
                   │                                           ▼
                   └──────────────────► [ Preprocessing ] ◄────┘
                                               │
                                               ▼
                              ┌────────────────────────────────┐
                              │     Isolation Forest           │ ──► [ Anomaly / Outlier Alert ]
                              │  (Unsupervised Soil Anomaly)   │
                              └────────────────────────────────┘
                                               │
                                               ▼
                              ┌────────────────────────────────┐
                              │ Random Forest Crop Classifier  │ ──► [ 22 Crop Classes, 98.86% Acc ]
                              └────────────────────────────────┘
                                               │
                                               ▼
                              ┌────────────────────────────────┐
                              │  Fertilizer Type & Dosage      │ ──► [ Classifier: 90.72% Acc ]
                              │  (RF Classifier + Regressor)   │ ──► [ Regressor: MAE 3.57 kg/acre ]
                              └────────────────────────────────┘
                                               │
                                               ▼
                              ┌────────────────────────────────┐
                              │ Explainable AI Engine (SHAP)   │ ──► [ Local Feature Attributions ]
                              │ (TreeExplainer Waterfall/Bars) │ ──► [ Natural Language Insights ]
                              └────────────────────────────────┘
                                               │
                                               ▼
                              ┌────────────────────────────────┐
                              │ Agronomic Rules & IPNS Hub     │ ──► [ Nutrient Gap ΔN, ΔP, ΔK ]
                              │ (Natural vs Chemical + Carbon) │ ──► [ Cost (₹) & Carbon (kg CO2e) ]
                              └────────────────────────────────┘
                                               │
                                               ▼
                              ┌────────────────────────────────┐
                              │ Streamlit Interactive Web App  │ ──► [ SQLite Persistent History ]
                              └────────────────────────────────┘
```

---

## 📊 Model Evaluation Summary

| Model | Algorithm | Target Output | Performance Metric |
| :--- | :--- | :--- | :--- |
| **Soil Anomaly Detector** | Isolation Forest | Anomaly Score (-1 outlier, 1 normal) | 2% Contamination Threshold |
| **Crop Recommender** | Random Forest Classifier | 22 Agricultural Crop Classes | **98.86% Test Accuracy** |
| **Fertilizer Classifier** | Random Forest Classifier | 10 Fertilizer Formulations | **90.72% Test Accuracy** |
| **Fertilizer Regressor** | Random Forest Regressor | Required Dosage (kg/acre) | **$R^2 = 0.963$ \| $\text{MAE} = 3.57\text{ kg/acre}$** |
| **Interpretability** | SHAP TreeExplainer | Local attributions & waterfall charts | Game-theoretic Shapley values |

---

## 🚀 Quick Start Guide

### 1. Prerequisites
Ensure Python 3.10+ is installed.

### 2. Run the Streamlit Application
From the project folder, run:
```bash
python -m streamlit run app.py
```
Open `http://localhost:8502` in your web browser.

### 3. Run Automated Unit & Integration Tests
```bash
python -m pytest tests/test_pipeline.py -v
```
All 9 unit tests verify anomaly detection, crop classification, fertilizer regression, SHAP generation, PDF report parsing, and database operations.

### 4. Retrain Models
To regenerate datasets and retrain the models:
```bash
python src/data_generator.py
python src/train.py
```

---

## 👤 Author & Developer Profile
- **Lead Developer:** Sanjay Devaraj Hegde
- **GitHub:** [@slvp89](https://github.com/slvp89)
- **LinkedIn:** [sanjay-hegde](https://linkedin.com/in/sanjay-hegde-702128354)
- **Official Contact Email:** `mid81759@gmail.com`
- **Institution:** RNS Institute of Technology, Dept. of MCA, Bengaluru

---

## 🌍 Sustainable Development Goal (SDG) Alignment
- **SDG 2 (Zero Hunger):** Guides smallholder farmers to select optimal crops and balanced nutrition to maximize yield stability.
- **SDG 12 (Responsible Consumption & Production):** Replaces excessive synthetic fertilizer dosage with balanced organic amendments, mitigating chemical runoff into water bodies.
- **SDG 15 (Life on Land):** Rebuilds soil organic carbon, protects beneficial microbial fauna, and stops soil acidification.

---

## 📁 Repository Structure
```
intelligent_crop_fertilizer_system/
├── app.py                     # Interactive multi-tab Streamlit dashboard
├── requirements.txt           # Python dependencies
├── README.md                  # Project overview and quickstart
├── PROJECT_REPORT.md          # Comprehensive academic project report
├── data/
│   ├── crop_recommendation.csv
│   ├── fertilizer_data.csv
│   ├── agronomy_benchmarks.json
│   └── recommendations_history.db  # SQLite database
├── models/
│   ├── crop_rf_model.joblib
│   ├── fertilizer_cls_model.joblib
│   ├── fertilizer_reg_model.joblib
│   ├── anomaly_isolation_forest.joblib
│   ├── label_encoders.joblib
│   └── model_metrics.json
├── src/
│   ├── __init__.py
│   ├── data_generator.py      # Generates agronomic datasets
│   ├── train.py               # ML training pipeline
│   ├── anomaly_detector.py    # Isolation Forest & agronomic validation
│   ├── crop_recommender.py    # Multi-class crop prediction
│   ├── fertilizer_engine.py   # Fertilizer classification & regression
│   ├── xai_explainer.py       # SHAP TreeExplainer visualization
│   ├── agronomy_rules.py      # Natural vs chemical allocation, cost & carbon
│   ├── report_parser.py       # Soil report PDF/text parser
│   └── database.py            # SQLite history database manager
├── sample_reports/            # Sample PDF & text test cards
│   ├── sample_soil_report_punjab.pdf
│   ├── sample_soil_report_punjab.txt
│   ├── sample_soil_report_karnataka.pdf
│   ├── sample_soil_report_karnataka.txt
│   └── sample_report_anomalous.txt
└── tests/
    └── test_pipeline.py       # Comprehensive pytest suite
```

