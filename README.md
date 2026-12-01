<p align="center">
  <img src="assets/bhumedha_logo_full.png" alt="BhooMedha — Intelligence Rooted in Nature" width="400" />
</p>

<h1 align="center">BhooMedha (भूमेधा)</h1>
<h3 align="center">Intelligent Crop and Fertilizer Recommendation System</h3>

<p align="center">
  <em>Intelligence Rooted in Nature.</em><br/>
  <strong>Bhū (भू):</strong> Earth, land, or soil &nbsp;•&nbsp; <strong>Medhā (मेधा):</strong> Intelligence, wisdom, or intellect
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Streamlit-AgriTech%20Platform-1B5E20?logo=streamlit&logoColor=white" alt="Streamlit" />
  <img src="https://img.shields.io/badge/Scikit--Learn-Random%20Forest%20%26%20IF-F7931E?logo=scikitlearn&logoColor=white" alt="Scikit-Learn" />
  <img src="https://img.shields.io/badge/Explainable%20AI-SHAP%20TreeExplainer-2E7D32" alt="SHAP" />
  <img src="https://img.shields.io/badge/Status-Production%20Ready-1B5E20" alt="Status" />
</p>

---

## 📌 Overview
**BhooMedha (भूमेधा)** is an AI-powered agricultural decision-support platform designed to help farmers, agronomists, and Krishi Vigyan Kendras (KVKs) make accurate, transparent, and eco-friendly farming decisions.

Unlike single-task black-box crop scripts, BhooMedha combines **soil anomaly validation**, **multi-class crop recommendation**, **exact fertilizer type and kg/acre dosage prediction**, **SHAP explainability**, **organic-chemical IPNS sustainability planning**, **localized Indian soil sampling guidance (12 ICAR agro-zones across 21 states and 182 districts)**, and a **Role-Based Admin Control Panel** inside one clean Streamlit web platform.

---

## ✨ Key Features

### 🧠 Core AI & Machine Learning Pipeline
- **Dual-Layer Soil Anomaly Guard (`Isolation Forest` + Biological Bounds):** Detects impossible or typo soil readings (e.g., extreme pH or NPK spikes) *before* prediction.
- **Crop Recommendation Engine (`RandomForestClassifier`):** Ranks Top-5 suitable crops across **22 crops** with **98.86% test accuracy**.
- **Fertilizer Type & Dosage Engine (`RandomForestClassifier` + `RandomForestRegressor`):** Predicts optimal commercial grade across **10 formulations** (**90.72% accuracy**) and exact dosage in **kg/acre** ($R^2 = 0.963$, $\text{MAE} = 3.57\text{ kg/acre}$).
- **Explainable AI (`SHAP TreeExplainer`):** Generates exact game-theoretic local attribution charts and plain-English agronomic reasoning for every recommendation.
- **IPNS Sustainability & Carbon Footprint Planner:** Blends 0%–70% organic amendments (FYM, Vermicompost, Neem Cake, Poultry Manure) with live CO₂e savings, cost impact (₹/acre), and Soil Organic Carbon enrichment.

### 🌾 Smart Farmer & Field Advisory Tools
- **Smart Crop Water Supply & Irrigation Planner (ICAR / FAO-56):** Calculates seasonal crop water needs (`mm`), rainfall credit, exact Liters/cycle by farm area (acres), precision method efficiency (*Drip, Micro-Sprinkler, Sprinkler, AWD, Furrow* vs. *Flood*), water saved, and 4-stage critical watering schedules across all **22 crops**.
- **Automated Soil Health Card Parser (PDF & TXT):** Extracts N, P, K, pH, and Organic Carbon from digital Soil Health Cards via `pypdf` + regex.
- **Live GPS Weather & Advisory Suite:** Real-time Open-Meteo weather integration, 3-stage Split-Dosing Schedule with downloadable `.ics` phone calendar reminders (fertilizer + critical irrigation alerts), Multi-Crop Profit & ROI Comparison, What-If Soil Simulator, Soil Health Score Gauge, and Printable **Farmer Prescription PDF**.
- **12 ICAR Agro-Ecological Zones & 182 Districts:** Covers 21 Indian states and 182 districts (including all 31 districts of Karnataka) with localized topsoil/subsoil sampling depth SOPs and **14 certified ICAR/SAU/KVK Soil Testing Labs** with direct Google Maps links.
- **Pre-Login Discovery & Self-Service Profile:** *How BhooMedha Helps* visual guide, User Registration with State/District auto-mapping, 7-day Remember-Me (SHA-256 token-backed for non-admin users), and *My Profile* self-service updates.

### 🛡️ Isolated Admin Control Panel & Governance
- **Strict RBAC Authentication:** Salted SHA-256 password hashing separating Farmer/Agronomist views from the dedicated Admin Control Panel.
- **Overview & Analytics PDF Export:** Live platform KPIs, top recommended crops visualization, and one-click multi-page **Admin Analytics PDF** export.
- **User Management, Audit Logs & Support Desk:** Full SQLite recommendation history ledger (CSV export) and Support Ticket inbox with **EmailJS Strict-Mode** delivery.

---

## 📊 Verified Model Performance

| Model | Algorithm | Scope / Target | Verified Metric |
| :--- | :--- | :--- | :--- |
| **Soil Anomaly Detector** | Isolation Forest (150 trees) | 8 soil & climate features | 2% contamination + hard bounds |
| **Crop Recommender** | Random Forest Classifier | 22 agricultural crops | **98.86% Test Accuracy** |
| **Fertilizer Classifier** | Random Forest Classifier | 10 commercial grades | **90.72% Test Accuracy** |
| **Fertilizer Dosage Regressor** | Random Forest Regressor | Dosage (kg/acre) | **$R^2 = 0.963$ \| MAE = 3.57 kg/ac** |
| **Explainability** | SHAP TreeExplainer | Local & global attributions | Exact Shapley values |

---

## 🛠️ Technology Stack
- **Language & Data:** Python 3.10+, Pandas, NumPy
- **Machine Learning & XAI:** Scikit-Learn, SHAP, Joblib
- **Web Interface & Reporting:** Streamlit, Matplotlib (`PdfPages`), PyPDF
- **Persistence & Integrations:** SQLite 3, Open-Meteo Weather API, EmailJS Strict Mode
- **Testing:** Pytest & Streamlit `AppTest`

---

## 🚀 Quick Start Guide

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/slvp89/BhooMedha.git
cd BhooMedha
pip install -r requirements.txt
```

### 2. Optional: Configure EmailJS Secrets
Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add your EmailJS keys (`.streamlit/secrets.toml` is gitignored).

### 3. Run BhooMedha
```bash
python -m streamlit run app.py
```
Open `http://localhost:8502` in your browser (or double-click `run_app.bat` on Windows).

**Demo Accounts:**
- **Farmer / User:** `farmer_demo` / `farmer123`
- **Admin Control Panel:** `admin` / `admin123`

### 4. Run Automated Tests
```bash
python -m pytest tests/test_pipeline.py -v
```

### 5. Retrain Models (Optional)
```bash
python src/data_generator.py
python src/train.py
```

---

## 📁 Repository Structure
```text
intelligent_crop_fertilizer_system/
├── app.py                                      # Main Streamlit application & routing
├── requirements.txt                            # Python dependencies
├── run_app.bat                                 # One-click Windows launcher
├── README.md                                   # Project overview & setup guide
├── .streamlit/
│   ├── config.toml                             # Deep forest green & cream AgriTech theme
│   └── secrets.toml.example                    # Template for EmailJS credentials
├── assets/                                     # BhooMedha logos & onboarding illustrations
├── data/
│   ├── crop_recommendation.csv
│   ├── fertilizer_data.csv
│   └── agronomy_benchmarks.json
├── models/
│   ├── anomaly_isolation_forest.joblib
│   ├── crop_rf_model.joblib
│   ├── fertilizer_cls_model.joblib
│   ├── fertilizer_reg_model.joblib
│   ├── label_encoders.joblib
│   └── model_metrics.json
├── src/
│   ├── data_generator.py                       # Dataset generation
│   ├── train.py                                # Model training & evaluation
│   ├── anomaly_detector.py                     # Isolation Forest + bounds check
│   ├── crop_recommender.py                     # Top-5 crop recommendation engine
│   ├── fertilizer_engine.py                    # Fertilizer grade & dosage prediction
│   ├── xai_explainer.py                        # SHAP TreeExplainer charts & insights
│   ├── agronomy_rules.py                       # IPNS organic-chemical split, cost & CO2e
│   ├── advisory_features.py                    # Live weather, split-dosing, .ics, ROI & Rx PDF
│   ├── report_parser.py                        # PDF/TXT Soil Health Card NLP parser
│   ├── soil_guide_and_locator.py               # 12 ICAR zones, 182 districts & 14 labs
│   ├── auth_and_support.py                     # RBAC, Remember-Me tokens, Profile & EmailJS
│   ├── database.py                             # SQLite recommendation history ledger
│   └── ui_components.py                        # BhooMedha branding & Admin Analytics PDF
├── sample_reports/                             # Sample PDF/TXT Soil Health Cards
└── tests/
    └── test_pipeline.py                        # Automated Pytest verification suite
```

---

## 👤 Author
**Sanjay Devaraj Hegde**  
Dept. of MCA, RNS Institute of Technology, Bengaluru
- GitHub: [@slvp89](https://github.com/slvp89)
- LinkedIn: [sanjay-hegde](https://linkedin.com/in/sanjay-hegde-702128354)
- Email: `mid81759@gmail.com`
