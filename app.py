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
import base64
import importlib
import tempfile
from datetime import date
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
from src.soil_guide_and_locator import (
    SAMPLING_STEPS,
    REGIONAL_DEPTH_PROFILES,
    STATE_DISTRICT_REGION_MAP,
    get_region_for_district,
    CROP_TYPE_DEPTH_RULES,
    SOIL_TEST_LABS,
    find_nearest_soil_labs
)
from src.auth_and_support import AuthAndSupportManager
import src.ui_components as _ui_mod
import src.advisory_features as _adv_mod

for _mod in (_ui_mod, _adv_mod):
    _m_mtime = os.path.getmtime(os.path.abspath(_mod.__file__))
    if getattr(_mod, "_loaded_mtime", None) != _m_mtime:
        _mod = importlib.reload(_mod)
        _mod._loaded_mtime = _m_mtime

from src.ui_components import (
    render_soil_sampling_guide,
    render_nearest_labs_locator,
    render_support_desk,
    render_how_agrisage_helps,
    render_user_profile,
    render_about_section,
    render_admin_section,
    render_app_footer,
    render_gps_location_button,
    sync_remember_cookie
)
from src.advisory_features import (
    fetch_live_weather,
    calculate_crop_roi_comparison,
    build_dated_schedule,
    generate_schedule_ics,
    build_multilingual_advisory,
    generate_prescription_pdf,
    CROP_IRRIGATION_DB,
    IRRIGATION_METHOD_EFFICIENCY,
    calculate_crop_irrigation_plan
)

LOGO_PATH = os.path.join(BASE_DIR, "assets", "bhumedha_logo.png")
LOGO_FULL_PATH = os.path.join(BASE_DIR, "assets", "bhumedha_logo_full.png")


def _load_logo_data_uri(path: str) -> str:
    if os.path.exists(path):
        with open(path, "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")
    return ""


LOGO_DATA_URI = _load_logo_data_uri(LOGO_PATH)
LOGO_FULL_DATA_URI = _load_logo_data_uri(LOGO_FULL_PATH) or LOGO_DATA_URI
LOGO_BANNER_IMG = (
    f'<img src="{LOGO_DATA_URI}" alt="BhooMedha Logo" '
    f'style="width:62px; height:62px; object-fit:contain; background:#ffffff; padding:3px; '
    f'border:1px solid #c8e6c9; border-radius:13px; box-shadow:0 3px 10px rgba(27,94,32,0.16); flex-shrink:0;" />'
    if LOGO_DATA_URI else ""
)
LOGO_SIDEBAR_HTML = (
    f'<div style="margin-bottom:10px;">'
    f'<img src="{LOGO_FULL_DATA_URI}" alt="BhooMedha — Intelligence Rooted in Nature" '
    f'style="width:100%; height:auto; display:block; border-radius:12px; '
    f'border:1px solid #d6e4d8; box-shadow:0 2px 8px rgba(27,94,32,0.10);" />'
    f'</div>'
    if LOGO_FULL_DATA_URI else "### 🌾 **BhooMedha (भूमेधा)**"
)

# Page configuration (Production / Hosting Metadata)
st.set_page_config(
    page_title="BhooMedha (भूमेधा) | Intelligence Rooted in Nature",
    page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else "🌾",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "mailto:mid81759@gmail.com",
        "Report a bug": "https://github.com/slvp89",
        "About": (
            "**BhooMedha (भूमेधा)** — *Intelligence Rooted in Nature.*\n\n"
            "AI-Powered Crop & Fertilizer Recommendation System Using Explainable AI (XAI).\n\n"
            "Developed by **Sanjay Devaraj Hegde**.\n\n"
            "© 2026 BhooMedha. All rights reserved."
        )
    }
)

# Global Production & Hosting CSS Styling
st.markdown("""
<style>
    /* Hide default Streamlit developer footer, Deploy button, toolbar menu, and input hint text */
    footer {display: none !important;}
    [data-testid="stAppDeployButton"],
    .stDeployButton,
    [data-testid="stMainMenu"],
    #MainMenu,
    [data-testid="InputInstructions"] {
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 2.6rem !important;
    }

    /* Full-page scrolling: keep top banner clear of header and bottom content clear of fixed copyright bar */
    .block-container,
    [data-testid="stMainBlockContainer"] {
        padding-top: 3.4rem !important;
        padding-bottom: 6.5rem !important;
        max-width: 100%;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding-bottom: 4.5rem !important;
    }

    /* Collapse hidden 0px component iframe container used to mount persistent footer */
    [data-testid="stElementContainer"]:has(iframe[data-testid="stIFrame"]),
    .element-container:has(iframe[data-testid="stIFrame"]) {
        position: absolute !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        pointer-events: none !important;
    }

    /* Brand Header Banner */
    .brand-banner {
        background: linear-gradient(135deg, #f1f8e9 0%, #e8f5e9 55%, #ffffff 100%);
        border: 1px solid #c8e6c9;
        border-left: 6px solid #1b5e20;
        border-radius: 12px;
        padding: 18px 24px;
        margin-bottom: 1.4rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
        box-shadow: 0 2px 6px rgba(27, 94, 32, 0.06);
    }
    .main-header {
        font-size: 1.85rem;
        font-weight: 800;
        color: #1b5e20;
        margin: 0;
        line-height: 1.25;
    }
    .sub-header {
        font-size: 0.95rem;
        color: #424242;
        margin: 4px 0 0 0;
    }
    .banner-badges {
        display: flex;
        align-items: center;
        gap: 8px;
        flex-wrap: wrap;
    }
    .banner-pill {
        background-color: #ffffff;
        border: 1px solid #a5d6a7;
        color: #1b5e20;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        white-space: nowrap;
    }
    .banner-pill-active {
        background-color: #1b5e20;
        border: 1px solid #1b5e20;
        color: #ffffff;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        white-space: nowrap;
    }

    /* Equal-Size & Matching Portal / Admin / Profile Cards (exact pixel stretch on both columns) */
    [data-testid="stHorizontalBlock"]:has(.st-key-auth_left_card),
    [data-testid="stHorizontalBlock"]:has(.st-key-admin_user_left_card),
    [data-testid="stHorizontalBlock"]:has(.st-key-user_profile_left_card) {
        align-items: stretch !important;
    }
    [data-testid="stHorizontalBlock"]:has(.st-key-auth_left_card) > [data-testid="stColumn"],
    [data-testid="stHorizontalBlock"]:has(.st-key-admin_user_left_card) > [data-testid="stColumn"],
    [data-testid="stHorizontalBlock"]:has(.st-key-user_profile_left_card) > [data-testid="stColumn"] {
        background-color: #ffffff !important;
        border: 1px solid #d6e4d8 !important;
        border-top: 4px solid #1b5e20 !important;
        border-radius: 12px !important;
        padding: 22px 24px !important;
        box-shadow: 0 2px 8px rgba(27, 94, 32, 0.06) !important;
        box-sizing: border-box !important;
    }

    /* Cards & Equal-Height Grids */
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 16px 18px;
        border: 1px solid #e2e8f0;
        border-left: 5px solid #2e7d32;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        margin-bottom: 12px;
        box-sizing: border-box;
    }
    .metric-card-danger {
        background-color: #fff3f3;
        border-radius: 10px;
        padding: 16px 18px;
        border: 1px solid #ffcdd2;
        border-left: 5px solid #d32f2f;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        margin-bottom: 12px;
        box-sizing: border-box;
    }
    .results-card-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 16px;
        align-items: stretch;
        margin: 10px 0 20px 0;
    }
    .admin-kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 16px;
        align-items: stretch;
        margin: 10px 0 22px 0;
    }
    .results-card-grid .metric-card,
    .admin-kpi-grid .metric-card,
    .comparison-card-grid .metric-card {
        height: 100%;
        margin-bottom: 0;
    }
    .comparison-card-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 16px;
        align-items: stretch;
    }
    .schedule-card-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 14px;
        align-items: stretch;
        margin: 10px 0 18px 0;
    }
    .schedule-card {
        background-color: #eef6fc;
        border: 1px solid #bbdefb;
        border-top: 3px solid #1565c0;
        border-radius: 10px;
        padding: 14px 16px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        height: 100%;
        box-sizing: border-box;
    }
    @media (max-width: 1000px) {
        .admin-kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    @media (max-width: 900px) {
        .results-card-grid,
        .comparison-card-grid {
            grid-template-columns: 1fr;
        }
    }
    @media (max-width: 600px) {
        .admin-kpi-grid {
            grid-template-columns: 1fr;
        }
    }

    /* Sidebar Navigation Polish */
    section[data-testid="stSidebar"] .stButton > button {
        justify-content: flex-start;
        text-align: left;
        border-radius: 8px;
        font-weight: 500;
        padding: 0.45rem 0.75rem;
        min-height: 42px;
        white-space: nowrap;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 46px;
        font-weight: 600;
        border-radius: 6px;
    }
</style>
""", unsafe_allow_html=True)

# Render fixed bottom copyright bar once at a constant top-level DOM index
# so it never unmounts, lags, or flickers behind the sidebar when switching tabs.
render_app_footer(key_prefix="global")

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
    auth_support = AuthAndSupportManager()
    return detector, crop_rec, fert_eng, explainer, rules_eng, db, auth_support

detector, crop_recommender, fert_engine, explainer, rules_engine, db, auth_mgr = load_components()

# App-Wide EmailJS Configuration (Safe lookup without raising StreamlitSecretNotFoundError)
def get_safe_secret(key: str, default: str = "") -> str:
    try:
        if hasattr(st, "secrets") and key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default

EMAILJS_CONFIG = {
    "service_id": get_safe_secret("EMAILJS_SERVICE_ID", ""),
    "template_id": get_safe_secret("EMAILJS_TEMPLATE_ID", ""),
    "public_key": get_safe_secret("EMAILJS_PUBLIC_KEY", ""),
    "private_key": get_safe_secret("EMAILJS_PRIVATE_KEY", "")
}

# Sync any pending Remember-Me browser cookie write/clear from previous login/logout rerun
_skip_auto_cookie_login = bool(st.session_state.get("_pending_cookie_clear", False))
sync_remember_cookie()

# Session State for User Authentication (with secure Remember-Me cookie auto-login for non-admin users)
if "auth_user" not in st.session_state:
    st.session_state.auth_user = None

if st.session_state.auth_user is None and not _skip_auto_cookie_login:
    try:
        _saved_tok = st.context.cookies.get("bhumedha_remember", "")
    except Exception:
        _saved_tok = ""
    if _saved_tok:
        _restored_user = auth_mgr.authenticate_remember_token(_saved_tok)
        if _restored_user:
            st.session_state.auth_user = _restored_user
            st.session_state.active_page = "🌱 Recommendation Studio"

# =====================================================================
# GATEWAY CHECK: IF NOT LOGGED IN, RENDER PRE-LOGIN PORTAL WITH LEFT SIDEBAR
# =====================================================================
if st.session_state.auth_user is None:
    PORTAL_PAGES = [
        "🔐 Sign In / Register",
        "🌾 How BhooMedha Helps",
        "🧪 Soil Sampling Guide",
        "📍 Find Nearest Soil Test Lab",
        "📬 Help & Support Desk",
        "📖 About Us & Developer Info"
    ]

    if "portal_page" not in st.session_state or st.session_state.portal_page not in PORTAL_PAGES:
        st.session_state.portal_page = "🔐 Sign In / Register"

    def navigate_portal(page_name: str):
        st.session_state.portal_page = page_name

    with st.sidebar:
        st.markdown(LOGO_SIDEBAR_HTML, unsafe_allow_html=True)
        st.markdown("---")
        st.markdown("### 🧭 **Portal Navigation**")

        for p_page in PORTAL_PAGES:
            btn_type = "primary" if st.session_state.portal_page == p_page else "secondary"
            st.button(
                p_page,
                key=f"portal_nav_{p_page}",
                use_container_width=True,
                type=btn_type,
                on_click=navigate_portal,
                args=(p_page,)
            )

    active_portal = st.session_state.portal_page

    st.markdown(f"""
<div class="brand-banner">
<div style="display:flex; align-items:center; gap:16px;">
{LOGO_BANNER_IMG}
<div>
<div class="main-header">BhooMedha <span style="font-size:1.2rem; font-weight:700; color:#2e7d32;">(भूमेधा)</span></div>
<div class="sub-header"><b>Intelligence Rooted in Nature.</b> &bull; AI-Powered Crop &amp; Fertilizer Recommendation System</div>
</div>
</div>
<div class="banner-badges">
<span class="banner-pill-active">{active_portal}</span>
</div>
</div>
""", unsafe_allow_html=True)

    if active_portal == "🔐 Sign In / Register":
        st.markdown("### 🔐 Account Access Portal")
        st.markdown(
            "Welcome to **BhooMedha (भूमेधा)** — where agricultural wisdom meets artificial intelligence. "
            "Discover smarter crop and fertilizer recommendations through intelligent soil analysis and machine learning."
        )

        auth_col1, auth_col2 = st.columns(2, gap="medium", border=True)

        with auth_col1:
            with st.container(border=False, key="auth_left_card"):
                st.markdown("""
<h4 style="margin: 0 0 10px 0; color: #1b5e20;">🌱 User &amp; Farmer Portal</h4>
<p style="margin: 0 0 12px 0; font-size: 0.9rem; color: #4a5568; line-height: 1.55;">
Everything you need for data-driven crop planning, balanced fertilization, and soil health restoration in one workspace:
</p>
<ul style="margin: 0 0 16px 0; padding-left: 1.2rem; font-size: 0.9rem; color: #2d3748; line-height: 1.8;">
<li>Personalized regional soil depth advice tailored to your agro-ecological zone.</li>
<li>Instant AI crop and fertilizer predictions with SHAP explainability.</li>
<li>Automated logging of all soil test recommendations to your profile.</li>
<li>Geospatial nearest lab discovery with 1-click Google Maps navigation.</li>
<li>Interactive scenario what-if simulator and historical CSV report exports.</li>
</ul>
<div style="display:flex; flex-wrap:wrap; gap:8px; margin-top:8px;">
<span class="banner-pill">22 Crops &bull; 98.86% Acc</span>
<span class="banner-pill">SHAP XAI</span>
<span class="banner-pill">IPNS Carbon Planner</span>
<span class="banner-pill">14 ICAR/SAU Labs</span>
</div>
""", unsafe_allow_html=True)

        with auth_col2:
            with st.container(border=False, key="auth_right_card"):
                st.markdown('<h4 style="margin: 0 0 6px 0; color: #1b5e20;">🔑 Access Your Account</h4>', unsafe_allow_html=True)
                auth_action = st.radio(
                    "Select Access Mode:",
                    ["👤 User Login", "✨ Create New Account", "🛡️ Admin Login"],
                    horizontal=True,
                    label_visibility="collapsed"
                )

                if auth_action == "👤 User Login":
                    from urllib.parse import unquote
                    try:
                        _cookie_user = unquote(st.context.cookies.get("bhumedha_last_user", ""))
                    except Exception:
                        _cookie_user = ""
                    _remembered_user = st.session_state.get("last_logged_in_user") or _cookie_user
                    with st.form("login_form", border=False):
                        l_user = st.text_input(
                            "Username or Registered Email",
                            value=_remembered_user,
                            autocomplete="username",
                            placeholder="Enter your username or email",
                            key="login_user_input"
                        )
                        l_pass = st.text_input(
                            "Password",
                            type="password",
                            autocomplete="current-password",
                            placeholder="Enter your password",
                            key="login_pass_input"
                        )
                        l_remember = st.checkbox("Keep me signed in on this browser (7 days)", value=False)
                        l_sub = st.form_submit_button("🚀 Log In to BhooMedha", type="primary", use_container_width=True)

                        if l_sub:
                            if not l_user.strip() or not l_pass.strip():
                                st.error("Please enter both username and password.")
                            else:
                                user_data = auth_mgr.authenticate_user(l_user, l_pass)
                                if user_data:
                                    st.session_state.auth_user = user_data
                                    if user_data.get("role") == "System Admin":
                                        st.session_state.admin_page = "📊 Overview & Analytics"
                                    else:
                                        st.session_state.active_page = "🌱 Recommendation Studio"
                                        st.session_state["last_logged_in_user"] = l_user.strip()
                                        st.session_state["_pending_last_user"] = l_user.strip()
                                        if l_remember:
                                            raw_tok = auth_mgr.create_remember_token(int(user_data["id"]), days=7)
                                            if raw_tok:
                                                st.session_state["_active_remember_token"] = raw_tok
                                                st.session_state["_pending_cookie_set"] = (raw_tok, 7 * 86400)
                                    st.success(f"Welcome back, {user_data['full_name']}!")
                                    st.rerun()
                                else:
                                    st.error("❌ Invalid credentials. Please verify your username and password, or register a new account.")

                elif auth_action == "✨ Create New Account":
                    reg_r1_c1, reg_r1_c2 = st.columns(2, gap="small")
                    with reg_r1_c1:
                        r_user = st.text_input("Choose Username *", placeholder="Enter a username", key="reg_user_inp")
                    with reg_r1_c2:
                        r_name = st.text_input("Full Name *", placeholder="Enter your full name", key="reg_name_inp")

                    reg_r2_c1, reg_r2_c2 = st.columns(2, gap="small")
                    with reg_r2_c1:
                        r_email = st.text_input("Email Address *", placeholder="Enter your email address", key="reg_email_inp")
                    with reg_r2_c2:
                        r_role = st.selectbox(
                            "Role",
                            ["Farmer / Cultivator", "Agronomist / Scientist", "Soil Testing Lab Analyst", "Extension Officer"],
                            key="reg_role_inp"
                        )

                    reg_loc_c1, reg_loc_c2 = st.columns(2, gap="small")
                    with reg_loc_c1:
                        r_state = st.selectbox(
                            "State",
                            ["Not Specified"] + sorted(STATE_DISTRICT_REGION_MAP.keys()),
                            key="reg_state_sel"
                        )
                    with reg_loc_c2:
                        if r_state != "Not Specified":
                            r_district = st.selectbox(
                                "District",
                                ["Not Specified"] + sorted(STATE_DISTRICT_REGION_MAP.get(r_state, {}).keys()),
                                key=f"reg_dist_sel_{r_state}"
                            )
                        else:
                            r_district = "Not Specified"
                            st.selectbox("District", ["Select State first"], disabled=True, key="reg_dist_disabled")

                    auto_reg_region = (
                        get_region_for_district(r_state, r_district)
                        if (r_state != "Not Specified" and r_district != "Not Specified")
                        else "Not Specified"
                    )
                    reg_region_opts = ["Not Specified"] + list(REGIONAL_DEPTH_PROFILES.keys())
                    reg_region_idx = reg_region_opts.index(auto_reg_region) if auto_reg_region in reg_region_opts else 0

                    reg_r3_c1, reg_r3_c2 = st.columns(2, gap="small")
                    with reg_r3_c1:
                        r_region = st.selectbox(
                            "Agro-Ecological Region (auto-matched)",
                            reg_region_opts,
                            index=reg_region_idx,
                            key=f"reg_region_sel_{r_state}_{r_district}"
                        )
                    with reg_r3_c2:
                        r_pass = st.text_input("Password (min 4 chars) *", type="password", key="reg_pass_inp")

                    if st.button("✨ Register New Account", type="primary", use_container_width=True, key="reg_submit_btn"):
                        ok, msg = auth_mgr.register_user(
                            r_user, r_name, r_email, r_pass, r_role,
                            r_region or "Not Specified",
                            state="" if r_state == "Not Specified" else r_state,
                            district="" if r_district == "Not Specified" else r_district,
                        )
                        if ok:
                            st.success(f"✅ {msg} You can now switch to '👤 User Login' and sign in!")
                        else:
                            st.error(f"❌ {msg}")

                else:  # 🛡️ Admin Login
                    st.markdown("""
<div style="background:#fff8e1; border:1px solid #ffe082; border-left:4px solid #ef6c00; border-radius:8px; padding:10px 14px; margin-bottom:10px; font-size:0.86rem; color:#5d4037;">
<b>🛡️ Restricted Administrator Gateway</b> — Only accounts with <code>System Admin</code> privileges can sign in here.
</div>
""", unsafe_allow_html=True)
                    with st.form("admin_login_form", border=False):
                        a_user = st.text_input("Admin Username or Email", placeholder="Enter administrator username or email")
                        a_pass = st.text_input("Admin Password", type="password", placeholder="Enter administrator password")
                        a_sub = st.form_submit_button("🛡️ Sign In as Administrator", type="primary", use_container_width=True)

                        if a_sub:
                            if not a_user.strip() or not a_pass.strip():
                                st.error("Please enter both administrator username and password.")
                            else:
                                admin_data, status_msg = auth_mgr.authenticate_admin(a_user, a_pass)
                                if admin_data:
                                    st.session_state.auth_user = admin_data
                                    st.session_state.admin_page = "📊 Overview & Analytics"
                                    st.success(f"Welcome, {admin_data['full_name']}!")
                                    st.rerun()
                                else:
                                    st.error(f"❌ {status_msg}")

    elif active_portal == "🌾 How BhooMedha Helps":
        render_how_agrisage_helps(
            base_dir=BASE_DIR,
            on_get_started=lambda: navigate_portal("🔐 Sign In / Register")
        )

    elif active_portal == "🧪 Soil Sampling Guide":
        render_soil_sampling_guide(user_region_hint="")

    elif active_portal == "📍 Find Nearest Soil Test Lab":
        render_nearest_labs_locator(key_prefix="prelogin")

    elif active_portal == "📬 Help & Support Desk":
        render_support_desk(auth_mgr, emailjs_config=EMAILJS_CONFIG, pre_user=None, key_prefix="prelogin")

    elif active_portal == "📖 About Us & Developer Info":
        render_about_section(unlocked_hint=True)

    # Stop rendering the protected application until user logs in
    st.stop()


# =====================================================================
# DEDICATED ADMIN PORTAL (Shown ONLY when logged in as System Admin)
# =====================================================================
u = st.session_state.auth_user
is_admin = u.get("role") == "System Admin"

if is_admin:
    ADMIN_PAGES = [
        "📊 Overview & Analytics",
        "👥 User Management",
        "🎫 Support Tickets",
        "📜 Recommendation Audit",
        "🧪 Soil Lab Directory",
        "⚙️ System & Model Health"
    ]
    ALL_ADMIN_PAGES = ADMIN_PAGES + ["👤 Admin Profile"]

    if "admin_page" not in st.session_state or st.session_state.admin_page not in ALL_ADMIN_PAGES:
        st.session_state.admin_page = "📊 Overview & Analytics"

    def navigate_admin(page_name: str):
        st.session_state.admin_page = page_name

    with st.sidebar:
        st.markdown(LOGO_SIDEBAR_HTML, unsafe_allow_html=True)
        st.markdown(f"""
<div style="background:#fff8e1; border:1px solid #ffe082; border-radius:10px; padding:10px 12px; margin-bottom:10px;">
<div style="font-weight:700; color:#e65100; font-size:0.95rem;">🛡️ {u['full_name']}</div>
<div style="font-size:0.8rem; color:#5d4037; margin-top:2px;">System Administrator</div>
</div>
""", unsafe_allow_html=True)

        adm_p1, adm_p2 = st.columns(2, gap="small")
        with adm_p1:
            adm_prof_type = "primary" if st.session_state.admin_page == "👤 Admin Profile" else "secondary"
            st.button(
                "👤 Profile",
                key="nav_admin_profile",
                use_container_width=True,
                type=adm_prof_type,
                on_click=navigate_admin,
                args=("👤 Admin Profile",)
            )
        with adm_p2:
            if st.button("🚪 Log Out", type="secondary", use_container_width=True, key="admin_logout_btn"):
                st.session_state.auth_user = None
                st.session_state.admin_page = "📊 Overview & Analytics"
                st.session_state.portal_page = "🔐 Sign In / Register"
                st.rerun()

        st.markdown("---")
        st.markdown("### 🛡️ **Admin Console**")

        for a_page in ADMIN_PAGES:
            btn_type = "primary" if st.session_state.admin_page == a_page else "secondary"
            st.button(
                a_page,
                key=f"admin_nav_{a_page}",
                use_container_width=True,
                type=btn_type,
                on_click=navigate_admin,
                args=(a_page,)
            )

    active_admin_page = st.session_state.admin_page

    st.markdown(f"""
<div class="brand-banner" style="border-left-color: #ef6c00; background: linear-gradient(135deg, #fff8e1 0%, #f1f8e9 60%, #ffffff 100%);">
<div style="display:flex; align-items:center; gap:16px;">
{LOGO_BANNER_IMG}
<div>
<div class="main-header" style="color: #1b5e20;">BhooMedha <span style="font-size:1.15rem; color:#2e7d32;">(भूमेधा)</span> — Admin Control Panel</div>
<div class="sub-header">Platform Administration &amp; Governance &bull; Signed in as <b>{u['full_name']}</b></div>
</div>
</div>
<div class="banner-badges">
<span class="banner-pill-active" style="background-color:#ef6c00; border-color:#ef6c00;">{active_admin_page}</span>
<span class="banner-pill">Admin Mode</span>
</div>
</div>
""", unsafe_allow_html=True)

    if active_admin_page == "👤 Admin Profile":
        render_user_profile(auth_mgr, u, is_admin_profile=True)
    else:
        render_admin_section(
            section=active_admin_page,
            auth_mgr=auth_mgr,
            db=db,
            models_dir=os.path.join(BASE_DIR, "models"),
            emailjs_config=EMAILJS_CONFIG
        )

    st.stop()


# =====================================================================
# PROTECTED USER APPLICATION (Farmer / Agronomist / Analyst Workspace)
# =====================================================================
CORE_PAGES = [
    "🌱 Recommendation Studio",
    "🔍 Explainable AI (SHAP)",
    "⚖️ Natural vs Chemical",
    "💧 Water & Irrigation",
    "🧪 What-If Simulator",
    "📜 History & Export"
]

EXTRA_PAGES = [
    "🧪 Soil Sampling Guide",
    "📍 Find Nearest Lab",
    "ℹ️ About Us & Author",
    "📬 Help & Support"
]

ALL_PAGES = CORE_PAGES + EXTRA_PAGES + ["👤 My Profile"]

# Initialize session state for page routing and workflow persistence
if "active_page" not in st.session_state or st.session_state.active_page not in ALL_PAGES:
    st.session_state.active_page = "🌱 Recommendation Studio"

if "current_soil" not in st.session_state:
    st.session_state.current_soil = {
        "N": 85.0, "P": 48.0, "K": 40.0, "pH": 6.5,
        "organic_carbon": 0.85, "temperature": 25.0, "humidity": 80.0, "rainfall": 210.0
    }
if "latest_result" not in st.session_state:
    st.session_state.latest_result = None


def navigate_to(page_name: str):
    st.session_state.active_page = page_name


# Sidebar: Authenticated User Profile & Direct Page Navigation
with st.sidebar:
    st.markdown(LOGO_SIDEBAR_HTML, unsafe_allow_html=True)
    st.markdown(f"""
<div style="background:#f1f8e9; border:1px solid #c8e6c9; border-radius:10px; padding:10px 12px; margin-bottom:10px;">
<div style="font-weight:700; color:#1b5e20; font-size:0.95rem;">👤 {u['full_name']}</div>
<div style="font-size:0.8rem; color:#4a5568; margin-top:2px;">{u['role']}</div>
</div>
""", unsafe_allow_html=True)

    sb_p1, sb_p2 = st.columns(2, gap="small")
    with sb_p1:
        prof_btn_type = "primary" if st.session_state.active_page == "👤 My Profile" else "secondary"
        st.button(
            "👤 Profile",
            key="nav_user_profile",
            use_container_width=True,
            type=prof_btn_type,
            on_click=navigate_to,
            args=("👤 My Profile",)
        )
    with sb_p2:
        if st.button("🚪 Log Out", type="secondary", use_container_width=True):
            try:
                _cur_tok = st.context.cookies.get("bhumedha_remember", "")
                if _cur_tok:
                    auth_mgr.revoke_remember_token(_cur_tok)
            except Exception:
                pass
            _active_tok = st.session_state.pop("_active_remember_token", None)
            if _active_tok:
                auth_mgr.revoke_remember_token(_active_tok)
            st.session_state.pop("login_user_input", None)
            st.session_state.pop("login_pass_input", None)
            st.session_state["_pending_cookie_clear"] = True
            st.session_state.auth_user = None
            st.session_state.active_page = "🌱 Recommendation Studio"
            st.session_state.portal_page = "🔐 Sign In / Register"
            st.rerun()

    st.markdown("---")
    st.markdown("### 📊 **Core AI Modules**")

    for page in CORE_PAGES:
        btn_type = "primary" if st.session_state.active_page == page else "secondary"
        st.button(
            page,
            key=f"nav_{page}",
            use_container_width=True,
            type=btn_type,
            on_click=navigate_to,
            args=(page,)
        )

    st.markdown("---")
    st.markdown("### 🗂️ **Field Tools & Info**")

    for page in EXTRA_PAGES:
        btn_type = "primary" if st.session_state.active_page == page else "secondary"
        st.button(
            page,
            key=f"nav_{page}",
            use_container_width=True,
            type=btn_type,
            on_click=navigate_to,
            args=(page,)
        )

# Active Module Reference
active_page = st.session_state.active_page

# Production Brand Header Banner
_u_dist = u.get("district", "")
_u_state = u.get("state", "")
_u_reg = u.get("region", "")
if _u_dist and _u_state:
    _region_suffix = f" &bull; {_u_dist}, {_u_state}"
elif _u_reg and _u_reg != "Not Specified":
    _region_suffix = f" &bull; {_u_reg}"
else:
    _region_suffix = ""
st.markdown(f"""
<div class="brand-banner">
<div style="display:flex; align-items:center; gap:16px;">
{LOGO_BANNER_IMG}
<div>
<div class="main-header">BhooMedha <span style="font-size:1.15rem; font-weight:700; color:#2e7d32;">(भूमेधा)</span> — AI Crop &amp; Fertilizer System</div>
<div class="sub-header"><b>Intelligence Rooted in Nature.</b> &bull; <b>{u['full_name']}</b> ({u['role']}){_region_suffix}</div>
</div>
</div>
<div class="banner-badges">
<span class="banner-pill-active">{active_page}</span>
</div>
</div>
""", unsafe_allow_html=True)


# =====================================================================
# PAGE ROUTER (Controlled exclusively by Sidebar — no duplicate center tabs)
# =====================================================================

# 1. RECOMMENDATION STUDIO
if active_page == "🌱 Recommendation Studio":
    st.markdown("### 1. Soil & Environmental Parameters Input")

    input_mode = st.radio(
        "Select Input Method:",
        ["Manual Parametric Entry", "Upload Soil Test Report (PDF/Text)", "Load Curated Regional Presets"],
        horizontal=True
    )

    col_input, col_meta = st.columns([2, 1])

    if input_mode == "Manual Parametric Entry":
        with col_input:
            # Auto-Fill Live Weather from Browser GPS (Open-Meteo API — Free, No API Key)
            with st.expander("🌦️ Auto-Fill Live Weather from Your GPS Location (Optional)", expanded=False):
                st.caption("Uses your browser location + Open-Meteo to automatically fill Temperature, Humidity, and Rainfall.")
                w_gps_payload = render_gps_location_button(
                    key="studio_weather_gps",
                    has_loc=bool(st.session_state.get("_live_weather_meta")),
                )
                if isinstance(w_gps_payload, dict):
                    if w_gps_payload.get("error"):
                        st.warning(f"⚠️ {w_gps_payload['error']}")
                    elif w_gps_payload.get("lat") is not None and w_gps_payload.get("lon") is not None:
                        coords_key = (round(float(w_gps_payload["lat"]), 4), round(float(w_gps_payload["lon"]), 4))
                        if st.session_state.get("_last_weather_gps") != coords_key:
                            with st.spinner("Fetching live weather from Open-Meteo..."):
                                w_res = fetch_live_weather(coords_key[0], coords_key[1])
                            if w_res.get("success"):
                                st.session_state._last_weather_gps = coords_key
                                st.session_state._live_weather_meta = w_res
                                st.session_state.current_soil["temperature"] = w_res["temperature"]
                                st.session_state.current_soil["humidity"] = w_res["humidity"]
                                st.session_state.current_soil["rainfall"] = w_res["rainfall"]
                                st.session_state["studio_temp_in"] = float(w_res["temperature"])
                                st.session_state["studio_hum_in"] = float(w_res["humidity"])
                                st.session_state["studio_rain_in"] = float(w_res["rainfall"])
                            else:
                                st.warning(f"⚠️ {w_res.get('error', 'Live weather lookup failed.')}")

                w_meta = st.session_state.get("_live_weather_meta")
                if w_meta:
                    st.success(
                        f"🌦️ **Live Weather Synced:** {w_meta['temperature']} °C  •  "
                        f"{w_meta['humidity']}% Humidity  •  30-day Rain: {w_meta['observed_30d_rainfall_mm']} mm "
                        f"(Model Rainfall set to {w_meta['rainfall']} mm)"
                    )

            c1, c2, c3, c4 = st.columns(4)
            n_val = c1.number_input("Nitrogen (N) [kg/ha]", min_value=0.0, max_value=400.0, value=float(st.session_state.current_soil["N"]), step=1.0)
            p_val = c2.number_input("Phosphorus (P) [kg/ha]", min_value=0.0, max_value=300.0, value=float(st.session_state.current_soil["P"]), step=1.0)
            k_val = c3.number_input("Potassium (K) [kg/ha]", min_value=0.0, max_value=400.0, value=float(st.session_state.current_soil["K"]), step=1.0)
            ph_val = c4.number_input("Soil Reaction (pH)", min_value=1.0, max_value=14.0, value=float(st.session_state.current_soil["pH"]), step=0.1)

            st.session_state.setdefault("studio_temp_in", float(st.session_state.current_soil["temperature"]))
            st.session_state.setdefault("studio_hum_in", float(st.session_state.current_soil["humidity"]))
            st.session_state.setdefault("studio_rain_in", float(st.session_state.current_soil["rainfall"]))

            c5, c6, c7, c8 = st.columns(4)
            oc_val = c5.number_input("Organic Carbon (%)", min_value=0.0, max_value=10.0, value=float(st.session_state.current_soil["organic_carbon"]), step=0.05)
            temp_val = c6.number_input("Temperature (°C)", min_value=0.0, max_value=60.0, step=0.5, key="studio_temp_in")
            hum_val = c7.number_input("Humidity (%)", min_value=5.0, max_value=100.0, step=1.0, key="studio_hum_in")
            rain_val = c8.number_input("Rainfall (mm)", min_value=0.0, max_value=3500.0, step=5.0, key="studio_rain_in")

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

    else:  # Regional Presets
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
            crop_res = crop_recommender.predict(soil_data, top_k=5)
            fert_res = fert_engine.predict_fertilizer(soil_data, crop_res["primary_crop"])

            st.session_state.latest_result = {
                "soil": soil_data,
                "crop": crop_res,
                "fertilizer": fert_res,
                "anomaly": anomaly_check,
                "sample_id": sample_note,
            }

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

        st.markdown(f"""
<div class="results-card-grid">
<div class="metric-card" style="border-left-color:#2e7d32;">
<h4 style="margin:0; color:#1b5e20;">🌱 Recommended Crop</h4>
<h2 style="margin:6px 0; color:#2e7d32;">{crop_data['primary_crop_display']}</h2>
<p style="margin:0; color:#374151;">Model Confidence: <b>{crop_data['confidence_percentage']}%</b></p>
</div>
<div class="metric-card" style="border-left-color:#1565c0;">
<h4 style="margin:0; color:#0d47a1;">🧪 Recommended Fertilizer</h4>
<h2 style="margin:6px 0; color:#1565c0;">{fert_data['recommended_fertilizer']}</h2>
<p style="margin:0; color:#374151;">Classifier Confidence: <b>{fert_data['confidence_percentage']}%</b></p>
</div>
<div class="metric-card" style="border-left-color:#ef6c00;">
<h4 style="margin:0; color:#e65100;">⚖️ Recommended Dosage</h4>
<h2 style="margin:6px 0; color:#ef6c00;">{fert_data['recommended_quantity_kg_acre']} <span style="font-size:1.1rem;">kg / acre</span></h2>
<p style="margin:0; color:#374151;">Precision Regressor Estimate</p>
</div>
</div>
""", unsafe_allow_html=True)

        # Compute ROI & 50% INM snapshot for cards, multilingual summary, and PDF export
        fert_spec = fert_data.get("fertilizer_spec", {})
        fert_cost_est = fert_data["recommended_quantity_kg_acre"] * float(fert_spec.get("price_per_kg", 25.0))
        roi_rows = calculate_crop_roi_comparison(crop_data["top_candidates"], fert_cost_est, top_n=3)
        primary_net_profit = roi_rows[0]["net_profit_inr"] if roi_rows else None
        inm_snapshot = rules_engine.allocate_fertilizer(
            fert_type=fert_data["recommended_fertilizer"],
            total_chemical_kg=fert_data["recommended_quantity_kg_acre"],
            organic_percentage=50.0,
            organic_source="Vermicompost"
        )
        irrigation_plan = calculate_crop_irrigation_plan(
            crop_key=crop_data["primary_crop"],
            rainfall_mm=res["soil"]["rainfall"],
            temperature_c=res["soil"]["temperature"],
            humidity_pct=res["soil"]["humidity"],
            farm_acres=1.0,
            organic_carbon=res["soil"]["organic_carbon"],
        )

        # Multilingual Farmer Advisory Summary (English / Kannada / Hindi)
        adv_lang = st.radio(
            "🌐 Farmer Advisory Language:",
            ["English", "ಕನ್ನಡ (Kannada)", "हिन्दी (Hindi)"],
            horizontal=True,
            key="studio_advisory_lang"
        )
        adv_box = build_multilingual_advisory(
            crop_key=crop_data["primary_crop"],
            crop_display=crop_data["primary_crop_display"],
            confidence_pct=crop_data["confidence_percentage"],
            fert_name=fert_data["recommended_fertilizer"],
            dosage_kg=fert_data["recommended_quantity_kg_acre"],
            nutrient_gap=fert_data["nutrient_gap"],
            net_profit_inr=primary_net_profit,
            language=adv_lang,
            irrigation_plan=irrigation_plan,
        )
        water_html = (
            f'<div><b>💧 {adv_box["water_label"]}:</b> {adv_box["water_value"]}</div>'
            if adv_box.get("water_value") else ""
        )
        profit_html = f'<div style="margin-top:6px; font-weight:700; color:#e65100;">💰 {adv_box["profit_line"]}</div>' if adv_box["profit_line"] else ""
        st.markdown(f"""
<div class="metric-card" style="border-left-color:#1b5e20; background: linear-gradient(135deg, #f1f8e9 0%, #ffffff 100%);">
<h4 style="margin:0 0 8px 0; color:#1b5e20;">{adv_box['title']}</h4>
<div style="font-size:0.94rem; color:#1f2937; line-height:1.7;">
<div><b>{adv_box['crop_label']}:</b> {adv_box['crop_value']}</div>
<div><b>{adv_box['fert_label']}:</b> {adv_box['fert_value']}</div>
{water_html}
<div><b>{adv_box['soil_label']}:</b> {adv_box['soil_value']}</div>
{profit_html}
<div style="margin-top:8px; color:#374151; font-size:0.88rem;">💡 {adv_box['tip']}</div>
</div>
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

        # Crop Profit & ROI Comparison (Top-3 Candidates)
        if roi_rows:
            st.markdown("#### 💰 Top-3 Crop Profit & ROI Comparison (₹ / acre)")
            roi_col1, roi_col2 = st.columns([1.35, 1])
            with roi_col1:
                roi_display_df = pd.DataFrame([
                    {
                        "Crop": r["crop_display"],
                        "AI Match (%)": f"{r['suitability_pct']}%",
                        "Est. Yield (qtl/ac)": r["expected_yield_qtl_acre"],
                        "Gross Revenue (₹)": f"₹{r['gross_revenue_inr']:,}",
                        "Est. Cost (₹)": f"₹{r['total_cost_inr']:,}",
                        "Net Profit (₹/ac)": f"₹{r['net_profit_inr']:,}",
                        "ROI (%)": f"{r['roi_pct']}%",
                    }
                    for r in roi_rows
                ])
                st.dataframe(roi_display_df, use_container_width=True, hide_index=True)
            with roi_col2:
                fig_roi, ax_roi = plt.subplots(figsize=(5.2, 2.5))
                roi_labels = [r["crop_display"] for r in roi_rows][::-1]
                roi_profits = [r["net_profit_inr"] for r in roi_rows][::-1]
                bar_colors = ["#81c784", "#43a047", "#1b5e20"][-len(roi_labels):]
                ax_roi.barh(roi_labels, roi_profits, color=bar_colors)
                ax_roi.set_xlabel("Est. Net Profit (₹ / acre)")
                max_p = max(roi_profits) if roi_profits else 1
                ax_roi.set_xlim(0, max_p * 1.28)
                for idx_p, val_p in enumerate(roi_profits):
                    ax_roi.text(val_p + max_p * 0.02, idx_p, f"₹{val_p:,}", va="center", fontsize=8.5, fontweight="bold")
                plt.tight_layout()
                st.pyplot(fig_roi)
                plt.close(fig_roi)

        # Sowing Date -> Dated Fertilizer Application Calendar + .ics & PDF Exports
        st.markdown("#### 📅 Agronomic Application Schedule & Calendar Planner")
        cal_c1, cal_c2, cal_c3 = st.columns([1.1, 1, 1])
        with cal_c1:
            sowing_dt = st.date_input("Select Sowing / Transplanting Date:", value=date.today(), key="studio_sowing_date")

        dated_schedule = build_dated_schedule(fert_data["schedule"], sowing_dt)
        sample_label = res.get("sample_id") or sample_note or "Field-Sample"
        ics_content = generate_schedule_ics(
            crop_display=crop_data["primary_crop_display"],
            fert_name=fert_data["recommended_fertilizer"],
            dated_schedule=dated_schedule,
            sample_note=sample_label,
            irrigation_plan=irrigation_plan,
            sowing_date=sowing_dt,
        )
        pdf_bytes = generate_prescription_pdf(
            farmer_name=u["full_name"],
            region=u.get("region", "All Regions"),
            sample_id=sample_label,
            soil_data=res["soil"],
            crop_data=crop_data,
            fert_data=fert_data,
            anomaly_data=res["anomaly"],
            dated_schedule=dated_schedule,
            roi_rows=roi_rows,
            inm_plan=inm_snapshot,
            logo_path=LOGO_PATH,
            irrigation_plan=irrigation_plan,
        )

        with cal_c2:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            st.download_button(
                "📲 Download Calendar (.ics)",
                data=ics_content,
                file_name=f"bhoomedha_schedule_{crop_data['primary_crop']}.ics",
                mime="text/calendar",
                use_container_width=True,
            )
        with cal_c3:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            st.download_button(
                "📥 Download Advisory PDF",
                data=pdf_bytes,
                file_name=f"BhooMedha_Prescription_{crop_data['primary_crop']}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )

        sched_cards = ['<div class="schedule-card-grid">']
        for step in dated_schedule:
            sched_cards.append(
                f'<div class="schedule-card">'
                f'<div style="font-weight:700; color:#0d47a1; margin-bottom:4px;">{step["stage"]}</div>'
                f'<div style="font-size:0.82rem; font-weight:600; color:#1565c0; margin-bottom:6px;">🗓️ {step["target_date_str"]} (Day +{step["day_offset"]})</div>'
                f'<div style="font-size:1.05rem; font-weight:700; color:#1b5e20; margin-bottom:8px;">📌 {step["dosage_kg"]} kg/acre</div>'
                f'<div style="font-size:0.88rem; color:#334155; line-height:1.5;">{step["description"]}</div>'
                f'</div>'
            )
        sched_cards.append("</div>")
        st.markdown("\n".join(sched_cards), unsafe_allow_html=True)

        # Smart Crop Water Supply & Irrigation Advisory right inside Recommendation Studio
        st.markdown(f"#### 💧 Crop Water Supply & Irrigation Plan ({crop_data['primary_crop_display']} — per Acre)")
        w_k1, w_k2, w_k3, w_k4 = st.columns(4)
        w_k1.metric("Daily Water Needed", f"{irrigation_plan['liters_per_day']:,} L / day", f"Peak stage: {irrigation_plan['peak_liters_per_day']:,} L/day")
        w_k2.metric("Net Irrigation Needed", f"{irrigation_plan['net_irrigation_mm']} mm", f"Rain credit: -{irrigation_plan['effective_rainfall_mm']} mm")
        w_k3.metric("Recommended Method", irrigation_plan["selected_method"], f"Every {irrigation_plan['interval_days']} days • {irrigation_plan['liters_per_cycle']:,} L/cycle")
        w_k4.metric("Water Saved vs Flood", f"{irrigation_plan['water_saved_pct']}%", f"{irrigation_plan['water_saved_liters']:,} L / season saved")

        water_stage_df = pd.DataFrame([
            {
                "Growth Stage": s["stage"],
                "Window": s["day_window"],
                "Priority": s["priority"],
                "Liters / Day": f"{s['liters_per_day']:,} L/day",
                "Stage Total (L/ac)": f"{s['liters']:,} L",
                "Interval": f"Every {s['interval_days']} days",
                "Field Guidance": s["tip"],
            }
            for s in irrigation_plan["stage_schedule"]
        ])
        st.dataframe(water_stage_df, use_container_width=True, hide_index=True)
        st.info(f"🚿 **Drainage & Water Demand ({irrigation_plan['demand_level']}):** {irrigation_plan['drainage_note']}")

        # Quick action links to explore SHAP, IPNS & Irrigation Calculator directly from results
        q1, q2, q3, q4 = st.columns(4)
        with q1:
            st.button("🔍 Inspect SHAP →", use_container_width=True, on_click=navigate_to, args=("🔍 Explainable AI (SHAP)",))
        with q2:
            st.button("⚖️ Organic Split →", use_container_width=True, on_click=navigate_to, args=("⚖️ Natural vs Chemical",))
        with q3:
            st.button("💧 Irrigation Planner →", use_container_width=True, on_click=navigate_to, args=("💧 Water & Irrigation",))
        with q4:
            st.button("🧪 What-If Sim →", use_container_width=True, on_click=navigate_to, args=("🧪 What-If Simulator",))


# 2. EXPLAINABLE AI (SHAP XAI HUB)
elif active_page == "🔍 Explainable AI (SHAP)":
    st.markdown("### 🔍 Explainable AI (SHAP) Insights")
    st.markdown("""
    Black-box predictions in agriculture can risk farmer livelihoods. **SHAP (SHapley Additive exPlanations)** 
    grounds the model's decisions into game-theoretic feature attributions, revealing *why* a specific crop and fertilizer dosage were prescribed.
    """)

    if st.session_state.latest_result is None:
        st.info("💡 Run a recommendation in **🌱 Recommendation Studio** first to inspect SHAP explanations.")
        st.button("🌱 Go to Recommendation Studio", type="primary", on_click=navigate_to, args=("🌱 Recommendation Studio",))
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


# 3. NATURAL VS CHEMICAL ALLOCATION & ESG IMPACT
elif active_page == "⚖️ Natural vs Chemical":
    st.markdown("### ⚖️ Integrated Plant Nutrition System (IPNS) & Carbon Impact")
    st.markdown("""
    Over-reliance on synthetic fertilizers causes soil salinization, nitrogen leaching, and greenhouse gas emissions.
    This module uses rule-based agronomic guidelines to substitute synthetic chemical fertilizers with natural organic amendments.
    """)

    if st.session_state.latest_result is None:
        base_fert = "Urea"
        base_qty = 95.0
        st.caption("ℹ️ Showing default baseline (Urea, 95 kg/acre). Generate a recommendation in **🌱 Recommendation Studio** to load your custom field prescription.")
    else:
        base_fert = st.session_state.latest_result["fertilizer"]["recommended_fertilizer"]
        base_qty = st.session_state.latest_result["fertilizer"]["recommended_quantity_kg_acre"]

    c_alloc1, c_alloc2 = st.columns([1, 1])
    with c_alloc1:
        org_pct = st.slider(
            "Organic Amendment Share (%)", min_value=0, max_value=100, value=50, step=10,
            help="0% = 100% Chemical (Conventional), 50% = Integrated (Recommended), 100% = Certified Organic"
        )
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


# 3B. SMART CROP WATER SUPPLY & IRRIGATION PLANNER
elif active_page == "💧 Water & Irrigation":
    st.markdown("### 💧 Smart Crop Water Supply & Precision Irrigation Planner")
    st.markdown(
        "Calibrated to **ICAR / FAO-56** crop water requirements across all **22 crops**. "
        "Calculate exact **Liters per irrigation cycle**, compare **Drip / Sprinkler / AWD vs. Flood Irrigation**, "
        "and plan moisture around critical flowering and grain-filling stages."
    )

    all_crops = sorted(CROP_IRRIGATION_DB.keys())
    default_crop = (
        st.session_state.latest_result["crop"]["primary_crop"]
        if st.session_state.latest_result is not None
        else "rice"
    )
    if default_crop not in all_crops:
        default_crop = "rice"

    soil_ref = st.session_state.current_soil
    ctrl1, ctrl2, ctrl3 = st.columns([1.15, 0.95, 1.35])
    with ctrl1:
        sel_crop = st.selectbox(
            "🌱 Select Crop (22 Crops)",
            all_crops,
            index=all_crops.index(default_crop),
            format_func=lambda c: c.capitalize(),
            key="water_crop_select",
        )
    with ctrl2:
        farm_acres = st.number_input(
            "📐 Farm Area (Acres)",
            min_value=0.25,
            max_value=100.0,
            value=1.0,
            step=0.25,
            key="water_farm_acres",
        )
    rec_default_method = CROP_IRRIGATION_DB[sel_crop]["recommended_method"]
    method_options = list(IRRIGATION_METHOD_EFFICIENCY.keys())
    with ctrl3:
        sel_method = st.selectbox(
            "🚿 Irrigation Method (Compare Efficiency)",
            method_options,
            index=method_options.index(rec_default_method),
            format_func=lambda m: f"{m} ({IRRIGATION_METHOD_EFFICIENCY[m]['badge']})" + (" ★ Recommended" if m == rec_default_method else ""),
            key="water_method_select",
        )

    cl1, cl2, cl3, cl4 = st.columns(4)
    w_rain = cl1.slider("🌧️ Seasonal Rainfall (mm)", 0.0, 1200.0, float(min(1200.0, max(0.0, soil_ref.get("rainfall", 210.0)))), 10.0, key="water_rain_sl")
    w_temp = cl2.slider("🌡️ Temperature (°C)", 10.0, 45.0, float(min(45.0, max(10.0, soil_ref.get("temperature", 25.0)))), 0.5, key="water_temp_sl")
    w_hum = cl3.slider("💨 Relative Humidity (%)", 15.0, 99.0, float(min(99.0, max(15.0, soil_ref.get("humidity", 70.0)))), 1.0, key="water_hum_sl")
    w_oc = cl4.slider("🌿 Soil Organic Carbon (%)", 0.2, 2.5, float(min(2.5, max(0.2, soil_ref.get("organic_carbon", 0.75)))), 0.05, key="water_oc_sl")

    plan = calculate_crop_irrigation_plan(
        crop_key=sel_crop,
        rainfall_mm=w_rain,
        temperature_c=w_temp,
        humidity_pct=w_hum,
        farm_acres=farm_acres,
        organic_carbon=w_oc,
        selected_method=sel_method,
    )

    st.markdown(f"""
<div class="metric-card" style="border-left-color:{plan['demand_color']}; background:linear-gradient(135deg, #f0f9ff 0%, #ffffff 100%); margin-top:8px;">
<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
  <div>
    <h4 style="margin:0; color:#0369a1;">💧 {sel_crop.capitalize()} — {plan['water_class']}</h4>
    <div style="font-size:0.9rem; color:#334155; margin-top:3px;">
      Method: <b>{plan['selected_method']} ({plan['method_efficiency_pct']}% efficiency)</b> &nbsp;|&nbsp;
      Climate ET₀ Factor: <b>{plan['climate_factor']}×</b> &nbsp;|&nbsp;
      Farm Area: <b>{plan['farm_acres']} acre(s)</b>
    </div>
  </div>
  <span style="background:{plan['demand_color']}; color:#ffffff; padding:5px 12px; border-radius:999px; font-size:0.84rem; font-weight:700;">
    {plan['demand_level']}
  </span>
</div>
</div>
""", unsafe_allow_html=True)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Daily Water Needed", f"{plan['liters_per_day']:,} L / day", f"Peak stage: {plan['peak_liters_per_day']:,} L/day ({plan['farm_acres']} ac)")
    k2.metric("Pump Volume per Cycle", f"{plan['liters_per_cycle']:,} L", f"Every {plan['interval_days']} days (~{plan['estimated_cycles']} cycles)")
    k3.metric("Net Irrigation Depth", f"{plan['net_irrigation_mm']} mm", f"Need {plan['adjusted_need_mm']} mm − Rain {plan['effective_rainfall_mm']} mm")
    k4.metric("Water Saved vs Flood", f"{plan['water_saved_pct']}%", f"{plan['water_saved_liters']:,} L saved / season")

    col_w_chart, col_w_info = st.columns([1.15, 1])
    with col_w_chart:
        st.markdown("#### 📊 Seasonal Water Usage: Selected Method vs. Flood Irrigation")
        fig_w, ax_w = plt.subplots(figsize=(5.8, 3.1))
        labels_w = ["Traditional Flood\n(55% Eff.)", f"{plan['selected_method']}\n({plan['method_efficiency_pct']}% Eff.)"]
        vals_kl = [round(plan["flood_liters_season"] / 1000.0, 1), round(plan["total_liters_season"] / 1000.0, 1)]
        bars_w = ax_w.bar(labels_w, vals_kl, color=["#94a3b8", "#0284c7"], width=0.52)
        ax_w.set_ylabel("Total Water Pumped (Thousand Liters / kL)")
        max_kl = max(vals_kl) if vals_kl else 1.0
        ax_w.set_ylim(0, max_kl * 1.24)
        ax_w.spines["top"].set_visible(False)
        ax_w.spines["right"].set_visible(False)
        for b_obj, v_kl in zip(bars_w, vals_kl):
            ax_w.text(b_obj.get_x() + b_obj.get_width() / 2.0, v_kl + max_kl * 0.03, f"{v_kl:,.1f} kL", ha="center", fontweight="bold", fontsize=9.5)
        plt.tight_layout()
        st.pyplot(fig_w)
        plt.close(fig_w)

    with col_w_info:
        st.markdown("#### 🚿 Drainage & Soil Moisture Advisory")
        st.info(f"**Best Method for {sel_crop.capitalize()}:** {plan['recommended_method']}\n\n{plan['drainage_note']}")
        st.success(
            f"**Total Season Supply ({plan['farm_acres']} ac):** {plan['total_liters_season']:,} Liters "
            f"({plan['total_liters_season'] / 1000.0:,.1f} kL) across ~{plan['estimated_cycles']} watering cycles."
        )
        if w_oc >= 0.80:
            st.caption("🌿 High Soil Organic Carbon (≥0.8%) detected — applied a 5% water-retention credit to crop water demand.")
        elif w_oc < 0.45:
            st.caption("⚠️ Low Soil Organic Carbon (<0.45%) reduces water-holding capacity; adding FYM/Vermicompost helps retain moisture.")

    st.markdown(f"#### 📅 Growth-Stage Watering Schedule for {sel_crop.capitalize()} ({plan['farm_acres']} acre)")
    stage_table_df = pd.DataFrame([
        {
            "Growth Stage": s["stage"],
            "Crop Window": s["day_window"],
            "Priority": s["priority"],
            f"Liters / Day ({plan['farm_acres']} ac)": f"{s['liters_per_day']:,} L/day",
            f"Stage Total ({plan['farm_acres']} ac)": f"{s['liters']:,} L",
            "Net Depth (mm)": s["water_mm"],
            "Interval": f"Every {s['interval_days']} days",
            "Agronomic Moisture Tip": s["tip"],
        }
        for s in plan["stage_schedule"]
    ])
    st.dataframe(stage_table_df, use_container_width=True, hide_index=True)

    with st.expander("📋 Compare Water Requirements Across All 22 Crops (ICAR / FAO-56 Reference)"):
        all_ref_rows = []
        for ck in all_crops:
            sp = CROP_IRRIGATION_DB[ck]
            ref_p = calculate_crop_irrigation_plan(ck, rainfall_mm=w_rain, temperature_c=w_temp, humidity_pct=w_hum, farm_acres=farm_acres, organic_carbon=w_oc)
            all_ref_rows.append({
                "Crop": ck.capitalize(),
                "Water Demand Class": sp["water_class"],
                f"Avg Liters / Day ({farm_acres} ac)": f"{ref_p['liters_per_day']:,} L/day",
                "Seasonal Need (mm)": f"{sp['water_need_mm'][0]}–{sp['water_need_mm'][1]} mm",
                "Recommended Method": sp["recommended_method"],
                "Base Interval": f"Every {sp['interval_days']} days",
            })
        st.dataframe(pd.DataFrame(all_ref_rows), use_container_width=True, hide_index=True)


# 4. WHAT-IF SCENARIO SIMULATOR
elif active_page == "🧪 What-If Simulator":
    st.markdown("### 🧪 Interactive What-If Scenario Simulator")
    st.markdown("""
    Explore how changes in climate (e.g. monsoon rainfall), soil degradation (loss of nitrogen/carbon), 
    or regenerative interventions (applying biochar/compost to raise pH and organic matter) alter recommendations.
    """)

    base_soil = st.session_state.current_soil.copy()

    st.markdown("#### Adjust What-If Parameters:")
    sim_c1, sim_c2, sim_c3, sim_c4 = st.columns(4)
    w_n = sim_c1.slider("What-If Nitrogen (kg/ha)", 10.0, 200.0, float(min(max(base_soil["N"], 10.0), 200.0)), 5.0)
    w_p = sim_c2.slider("What-If Phosphorus (kg/ha)", 5.0, 150.0, float(min(max(base_soil["P"], 5.0), 150.0)), 5.0)
    w_k = sim_c3.slider("What-If Potassium (kg/ha)", 5.0, 200.0, float(min(max(base_soil["K"], 5.0), 200.0)), 5.0)
    w_ph = sim_c4.slider("What-If Soil pH", 4.5, 9.0, float(min(max(base_soil["pH"], 4.5), 9.0)), 0.1)

    sim_c5, sim_c6, sim_c7, sim_c8 = st.columns(4)
    w_oc = sim_c5.slider("What-If Organic Carbon (%)", 0.2, 2.5, float(min(max(base_soil["organic_carbon"], 0.2), 2.5)), 0.05)
    w_temp = sim_c6.slider("What-If Temperature (°C)", 10.0, 42.0, float(min(max(base_soil["temperature"], 10.0), 42.0)), 0.5)
    w_hum = sim_c7.slider("What-If Humidity (%)", 15.0, 99.0, float(min(max(base_soil["humidity"], 15.0), 99.0)), 1.0)
    w_rain = sim_c8.slider("What-If Rainfall (mm)", 20.0, 1500.0, float(min(max(base_soil["rainfall"], 20.0), 1500.0)), 10.0)

    whatif_soil = {
        "N": w_n, "P": w_p, "K": w_k, "pH": w_ph,
        "organic_carbon": w_oc, "temperature": w_temp, "humidity": w_hum, "rainfall": w_rain
    }

    orig_crop = crop_recommender.predict(base_soil)
    orig_fert = fert_engine.predict_fertilizer(base_soil, orig_crop["primary_crop"])

    sim_crop = crop_recommender.predict(whatif_soil)
    sim_fert = fert_engine.predict_fertilizer(whatif_soil, sim_crop["primary_crop"])

    st.markdown("---")
    st.markdown("#### 🔄 Dynamic Comparison: Base Soil vs What-If Scenario")

    is_changed = sim_crop["primary_crop"] != orig_crop["primary_crop"]
    badge = "🔄 Crop Shifted!" if is_changed else "🌱 Crop Maintained"
    qty_diff = round(sim_fert["recommended_quantity_kg_acre"] - orig_fert["recommended_quantity_kg_acre"], 1)

    st.markdown(f"""
<div class="comparison-card-grid">
<div class="metric-card" style="border-left-color:#546e7a;">
<h4 style="margin:0 0 10px 0; color:#37474f;">📌 Base Scenario</h4>
<p style="margin:4px 0;"><b>Recommended Crop:</b> <code>{orig_crop['primary_crop_display']}</code> ({orig_crop['confidence_percentage']}%)</p>
<p style="margin:4px 0;"><b>Recommended Fertilizer:</b> <code>{orig_fert['recommended_fertilizer']}</code></p>
<p style="margin:4px 0;"><b>Required Dosage:</b> <code>{orig_fert['recommended_quantity_kg_acre']} kg/acre</code></p>
</div>
<div class="metric-card" style="border-left-color:#2e7d32;">
<h4 style="margin:0 0 10px 0; color:#1b5e20;">⚡ Simulated What-If Scenario</h4>
<p style="margin:4px 0;"><b>Recommended Crop:</b> <code>{sim_crop['primary_crop_display']}</code> ({sim_crop['confidence_percentage']}%) <b>{badge}</b></p>
<p style="margin:4px 0;"><b>Recommended Fertilizer:</b> <code>{sim_fert['recommended_fertilizer']}</code></p>
<p style="margin:4px 0;"><b>Required Dosage:</b> <code>{sim_fert['recommended_quantity_kg_acre']} kg/acre</code> (Shift: <code>{qty_diff:+} kg/acre</code>)</p>
</div>
</div>
""", unsafe_allow_html=True)


# 5. HISTORY & EXPORT
elif active_page == "📜 History & Export":
    st.markdown("### 📜 Recommendation History & Report Export")
    st.markdown("All queries and recommendations are recorded in the local SQLite database.")

    history_df = db.get_all_records()
    if history_df.empty:
        st.info("No saved records yet. Perform a recommendation in **🌱 Recommendation Studio** to populate history.")
        st.button("🌱 Go to Recommendation Studio", type="primary", on_click=navigate_to, args=("🌱 Recommendation Studio",))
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


# 6. SOIL SAMPLING GUIDE
elif active_page == "🧪 Soil Sampling Guide":
    render_soil_sampling_guide(
        user_region_hint=u.get("region", ""),
        user_state_hint=u.get("state", ""),
        user_district_hint=u.get("district", "")
    )


# 7. FIND NEAREST LAB
elif active_page == "📍 Find Nearest Lab":
    render_nearest_labs_locator(key_prefix="postlogin")


# 8. ABOUT US & AUTHOR
elif active_page == "ℹ️ About Us & Author":
    render_about_section(unlocked_hint=False)


# 9. HELP & SUPPORT
elif active_page == "📬 Help & Support":
    render_support_desk(auth_mgr, emailjs_config=EMAILJS_CONFIG, pre_user=u, key_prefix="postlogin")

# 10. USER PROFILE & CREDENTIALS
elif active_page == "👤 My Profile":
    render_user_profile(auth_mgr, u)
