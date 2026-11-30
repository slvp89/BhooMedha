"""
AgriSage Smart Advisory Features Module:
1. Live Weather Auto-Fetch via Open-Meteo (Free, No API Key)
2. Crop Profit & ROI Estimator (INR / acre) for all 22 crop classes
3. Dated Fertilizer Split-Application Schedule & RFC 5545 .ics Calendar Export
4. Multilingual Farmer Advisory Summary (English / Kannada / Hindi)
5. Printable 1-Page Branded PDF Prescription Card (Matplotlib PdfPages + Pillow)
"""

import io
import os
import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
import requests


# =====================================================================
# 1. LIVE WEATHER AUTO-FETCH (OPEN-METEO API — FREE, NO API KEY)
# =====================================================================

def fetch_live_weather(lat: float, lon: float, timeout: int = 8) -> Dict[str, Any]:
    """
    Fetch real-time temperature (°C), relative humidity (%), and 30-day rainfall (mm)
    for the given GPS coordinates using the free Open-Meteo API.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": round(float(lat), 5),
        "longitude": round(float(lon), 5),
        "current": "temperature_2m,relative_humidity_2m,precipitation",
        "daily": "precipitation_sum",
        "past_days": 30,
        "forecast_days": 1,
        "timezone": "auto",
    }
    try:
        resp = requests.get(url, params=params, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()

        current = payload.get("current", {})
        daily = payload.get("daily", {})

        raw_temp = float(current.get("temperature_2m", 25.0))
        raw_hum = float(current.get("relative_humidity_2m", 65.0))

        precip_list = daily.get("precipitation_sum", []) or []
        observed_30d_rain = round(sum(float(x) for x in precip_list if x is not None), 1)
        # Keep model input rainfall inside realistic agronomic seasonal range while reflecting real rainfall
        model_rain = round(max(20.0, min(350.0, observed_30d_rain if observed_30d_rain >= 20.0 else max(25.0, observed_30d_rain * 3.0))), 1)

        return {
            "success": True,
            "temperature": round(max(5.0, min(50.0, raw_temp)), 1),
            "humidity": round(max(10.0, min(100.0, raw_hum)), 1),
            "rainfall": model_rain,
            "observed_30d_rainfall_mm": observed_30d_rain,
            "timezone": payload.get("timezone", "Local"),
            "observed_at": current.get("time", datetime.now().strftime("%Y-%m-%d %H:%M")),
        }
    except Exception as exc:
        return {
            "success": False,
            "error": f"Could not reach live weather service ({type(exc).__name__}). Check internet connectivity or enter climate values manually.",
        }


# =====================================================================
# 2. CROP PROFIT & ROI ESTIMATOR (ALL 22 INDIAN CROPS — INR / ACRE)
# =====================================================================

CROP_ECONOMICS_DB: Dict[str, Dict[str, Any]] = {
    "rice": {"yield_qtl": 22.0, "price_qtl": 2300, "base_cost": 18500, "duration_days": 125},
    "maize": {"yield_qtl": 20.0, "price_qtl": 2225, "base_cost": 14500, "duration_days": 105},
    "chickpea": {"yield_qtl": 7.5, "price_qtl": 5650, "base_cost": 12500, "duration_days": 110},
    "kidneybeans": {"yield_qtl": 6.5, "price_qtl": 7800, "base_cost": 15000, "duration_days": 100},
    "pigeonpeas": {"yield_qtl": 6.8, "price_qtl": 7550, "base_cost": 13500, "duration_days": 155},
    "mothbeans": {"yield_qtl": 4.2, "price_qtl": 6800, "base_cost": 9500, "duration_days": 85},
    "mungbean": {"yield_qtl": 4.8, "price_qtl": 8682, "base_cost": 11000, "duration_days": 70},
    "blackgram": {"yield_qtl": 5.0, "price_qtl": 7400, "base_cost": 11200, "duration_days": 80},
    "lentil": {"yield_qtl": 5.8, "price_qtl": 6700, "base_cost": 11500, "duration_days": 115},
    "pomegranate": {"yield_qtl": 42.0, "price_qtl": 5200, "base_cost": 68000, "duration_days": 180},
    "banana": {"yield_qtl": 160.0, "price_qtl": 1250, "base_cost": 62000, "duration_days": 330},
    "mango": {"yield_qtl": 38.0, "price_qtl": 4200, "base_cost": 45000, "duration_days": 150},
    "grapes": {"yield_qtl": 85.0, "price_qtl": 3800, "base_cost": 115000, "duration_days": 160},
    "watermelon": {"yield_qtl": 110.0, "price_qtl": 950, "base_cost": 32000, "duration_days": 85},
    "muskmelon": {"yield_qtl": 75.0, "price_qtl": 1400, "base_cost": 30000, "duration_days": 80},
    "apple": {"yield_qtl": 48.0, "price_qtl": 6200, "base_cost": 88000, "duration_days": 170},
    "orange": {"yield_qtl": 55.0, "price_qtl": 3100, "base_cost": 48000, "duration_days": 240},
    "papaya": {"yield_qtl": 180.0, "price_qtl": 1100, "base_cost": 58000, "duration_days": 270},
    "coconut": {"yield_qtl": 45.0, "price_qtl": 3400, "base_cost": 42000, "duration_days": 365},
    "cotton": {"yield_qtl": 10.5, "price_qtl": 7521, "base_cost": 26500, "duration_days": 165},
    "jute": {"yield_qtl": 11.0, "price_qtl": 5335, "base_cost": 22000, "duration_days": 125},
    "coffee": {"yield_qtl": 4.8, "price_qtl": 21500, "base_cost": 38000, "duration_days": 270},
}


def calculate_crop_roi_comparison(
    top_candidates: List[Dict[str, Any]],
    fert_cost_inr: float,
    top_n: int = 3,
) -> List[Dict[str, Any]]:
    """
    Estimate gross revenue, total cost (cultivation + fertilizer), net profit (INR/acre),
    and ROI (%) for the top ML-recommended crops.
    """
    rows: List[Dict[str, Any]] = []
    for cand in top_candidates[:top_n]:
        crop_key = str(cand.get("crop", "")).lower().strip()
        crop_display = cand.get("crop_display", crop_key.capitalize())
        conf_pct = float(cand.get("confidence_pct", 0.0))

        econ = CROP_ECONOMICS_DB.get(
            crop_key,
            {"yield_qtl": 15.0, "price_qtl": 3000, "base_cost": 18000, "duration_days": 120},
        )
        gross_revenue = round(econ["yield_qtl"] * econ["price_qtl"])
        total_cost = round(econ["base_cost"] + max(0.0, float(fert_cost_inr)))
        net_profit = round(gross_revenue - total_cost)
        roi_pct = round((net_profit / max(1, total_cost)) * 100, 1)

        rows.append(
            {
                "crop": crop_key,
                "crop_display": crop_display,
                "suitability_pct": conf_pct,
                "expected_yield_qtl_acre": econ["yield_qtl"],
                "market_rate_inr_qtl": econ["price_qtl"],
                "gross_revenue_inr": gross_revenue,
                "total_cost_inr": total_cost,
                "net_profit_inr": net_profit,
                "roi_pct": roi_pct,
                "duration_days": econ["duration_days"],
            }
        )
    return rows


# =====================================================================
# 3. DATED SPLIT-APPLICATION SCHEDULE & .ICS CALENDAR GENERATOR
# =====================================================================

def _infer_stage_day_offset(stage_name: str, idx: int) -> int:
    s = stage_name.lower()
    if "basal" in s or "sowing" in s or "land preparation" in s or idx == 0:
        return 0
    nums = [int(x) for x in re.findall(r"\d+", s)]
    if nums:
        return round(sum(nums) / len(nums))
    if "tillering" in s or "branching" in s or "vegetative" in s or idx == 1:
        return 25
    return 50


def build_dated_schedule(schedule: List[Dict[str, Any]], sowing_date: date) -> List[Dict[str, Any]]:
    """Attach exact calendar dates and day offsets to each fertilizer split-application stage."""
    dated: List[Dict[str, Any]] = []
    for idx, step in enumerate(schedule):
        offset = _infer_stage_day_offset(step.get("stage", ""), idx)
        target_dt = sowing_date + timedelta(days=offset)
        dated.append(
            {
                **step,
                "day_offset": offset,
                "target_date": target_dt,
                "target_date_str": target_dt.strftime("%d %b %Y"),
            }
        )
    return dated


def generate_schedule_ics(
    crop_display: str,
    fert_name: str,
    dated_schedule: List[Dict[str, Any]],
    sample_note: str = "Field",
) -> str:
    """Build an RFC 5545 .ics iCalendar file with all fertilizer application dates and reminders."""
    now_stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//BhūMedhā Precision Agriculture//Fertilizer Schedule//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    safe_note = re.sub(r"[\r\n,;]+", " ", sample_note or "Field").strip()

    for idx, step in enumerate(dated_schedule, start=1):
        dt_start = step["target_date"].strftime("%Y%m%d")
        dt_end = (step["target_date"] + timedelta(days=1)).strftime("%Y%m%d")
        uid = f"bhumedha-{dt_start}-{idx}@bhumedha.ai"
        summary = f"BhūMedhā: Apply {step['dosage_kg']} kg/acre {fert_name} ({crop_display})"
        desc = (
            f"Field: {safe_note}\\n"
            f"Crop: {crop_display}\\n"
            f"Stage: {step['stage']} (Day +{step['day_offset']})\\n"
            f"Dosage: {step['dosage_kg']} kg/acre of {fert_name}\\n"
            f"Instructions: {step['description']}"
        )
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART;VALUE=DATE:{dt_start}",
                f"DTEND;VALUE=DATE:{dt_end}",
                f"SUMMARY:{summary}",
                f"DESCRIPTION:{desc}",
                "BEGIN:VALARM",
                "TRIGGER:-P1D",
                "ACTION:DISPLAY",
                f"DESCRIPTION:Reminder: {summary} tomorrow.",
                "END:VALARM",
                "END:VEVENT",
            ]
        )

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


# =====================================================================
# 4. MULTILINGUAL FARMER ADVISORY SUMMARY (ENGLISH / KANNADA / HINDI)
# =====================================================================

CROP_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "rice": {"kn": "ಭತ್ತ (Rice)", "hi": "धान / चावल (Rice)"},
    "maize": {"kn": "ಮೆಕ್ಕೆಜೋಳ (Maize)", "hi": "मक्का (Maize)"},
    "chickpea": {"kn": "ಕಡಲೆ (Chickpea)", "hi": "चना (Chickpea)"},
    "kidneybeans": {"kn": "ರಾಜ್ಮಾ / ಹುರುಳಿ (Kidney Beans)", "hi": "राजमा (Kidney Beans)"},
    "pigeonpeas": {"kn": "ತೊಗರಿ (Pigeon Peas)", "hi": "अरहर / तूर (Pigeon Peas)"},
    "mothbeans": {"kn": "ಮಟಕಿ / ಮೋತ್ ಬೀನ್ಸ್ (Moth Beans)", "hi": "मोठ (Moth Beans)"},
    "mungbean": {"kn": "ಹೆಸರು ಕಾಳು (Mung Bean)", "hi": "मूंग (Mung Bean)"},
    "blackgram": {"kn": "ಉದ್ದಿನ ಕಾಳು (Black Gram)", "hi": "उड़द (Black Gram)"},
    "lentil": {"kn": "ಮಸೂರ್ ದಾಲ್ (Lentil)", "hi": "मसूर (Lentil)"},
    "pomegranate": {"kn": "ದಾಳಿಂಬೆ (Pomegranate)", "hi": "अनार (Pomegranate)"},
    "banana": {"kn": "ಬಾಳೆಹಣ್ಣು (Banana)", "hi": "केला (Banana)"},
    "mango": {"kn": "ಮಾವಿನಹಣ್ಣು (Mango)", "hi": "आम (Mango)"},
    "grapes": {"kn": "ದ್ರಾಕ್ಷಿ (Grapes)", "hi": "अंगूर (Grapes)"},
    "watermelon": {"kn": "ಕಲ್ಲಂಗಡಿ (Watermelon)", "hi": "तरबूज (Watermelon)"},
    "muskmelon": {"kn": "ಖರ್ಬೂಜ (Muskmelon)", "hi": "खरबूजा (Muskmelon)"},
    "apple": {"kn": "ಸೇಬು (Apple)", "hi": "सेब (Apple)"},
    "orange": {"kn": "ಕಿತ್ತಳೆ (Orange)", "hi": "संतरा (Orange)"},
    "papaya": {"kn": "ಪಪ್ಪಾಯಿ (Papaya)", "hi": "पपीता (Papaya)"},
    "coconut": {"kn": "ತೆಂಗಿನಕಾಯಿ (Coconut)", "hi": "नारियल (Coconut)"},
    "cotton": {"kn": "ಹತ್ತಿ (Cotton)", "hi": "कपास (Cotton)"},
    "jute": {"kn": "ಸೆಣಬು (Jute)", "hi": "जूट / पटसन (Jute)"},
    "coffee": {"kn": "ಕಾಫಿ (Coffee)", "hi": "कॉफ़ी (Coffee)"},
}

FERT_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "Urea": {"kn": "ಯೂರಿಯಾ (Urea)", "hi": "यूरिया (Urea)"},
    "DAP": {"kn": "ಡಿಎಪಿ (DAP)", "hi": "डीएपी (DAP)"},
    "MOP": {"kn": "ಎಂಒಪಿ / ಪೊಟ್ಯಾಶ್ (MOP)", "hi": "एमओपी / पोटाश (MOP)"},
    "SSP": {"kn": "ಎಸ್‌ಎಸ್‌ಪಿ (SSP)", "hi": "एसएसपी / सिंगल सुपर फॉस्फेट (SSP)"},
    "Ammonium Sulphate": {"kn": "ಅಮೋನಿಯಂ ಸಲ್ಫೇಟ್ (Ammonium Sulphate)", "hi": "अमोनियम सल्फेट (Ammonium Sulphate)"},
    "14-35-14": {"kn": "14-35-14 ಸಂಯುಕ್ತ ಗೊಬ್ಬರ", "hi": "14-35-14 एनपीके उर्वरक"},
    "28-28-0": {"kn": "28-28-0 ಸಂಯುಕ್ತ ಗೊಬ್ಬರ", "hi": "28-28-0 एनपीके उर्वरक"},
    "17-17-17": {"kn": "17-17-17 ಸಮತೋಲಿತ ಗೊಬ್ಬರ", "hi": "17-17-17 संतुलित उर्वरक"},
    "20-20-0": {"kn": "20-20-0 ಸಂಯುಕ್ತ ಗೊಬ್ಬರ", "hi": "20-20-0 एनपीके उर्वरक"},
    "10-26-26": {"kn": "10-26-26 ಸಂಯುಕ್ತ ಗೊಬ್ಬರ", "hi": "10-26-26 एनपीके उर्वरक"},
}


def build_multilingual_advisory(
    crop_key: str,
    crop_display: str,
    confidence_pct: float,
    fert_name: str,
    dosage_kg: float,
    nutrient_gap: Dict[str, Any],
    net_profit_inr: Optional[int],
    language: str = "English",
) -> Dict[str, Any]:
    """Generate a localized farmer-friendly advisory summary in English, Kannada, or Hindi."""
    ck = crop_key.lower().strip()
    statuses = nutrient_gap.get("status", {})
    deficient_keys = [k for k in ("N", "P", "K") if "Deficit" in str(statuses.get(k, "")) or "Low" in str(statuses.get(k, ""))]

    if language.startswith("ಕನ್ನಡ"):
        crop_loc = CROP_TRANSLATIONS.get(ck, {}).get("kn", crop_display)
        fert_loc = FERT_TRANSLATIONS.get(fert_name, {}).get("kn", fert_name)
        nutr_map = {"N": "ನೈಟ್ರೋಜನ್ (N)", "P": "ಫಾಸ್ಫರಸ್ (P)", "K": "ಪೊಟ್ಯಾಸಿಯಮ್ (K)"}
        def_str = ", ".join(nutr_map[k] for k in deficient_keys) if deficient_keys else "ಮಣ್ಣಿನ ಪ್ರಮುಖ ಪೋಷಕಾಂಶಗಳು ಸಮತೋಲನದಲ್ಲಿವೆ"
        profit_line = f"ಅಂದಾಜು ನಿವ್ವಳ ಲಾಭ: ಎಕರೆಗೆ ₹{net_profit_inr:,}" if net_profit_inr is not None else ""
        return {
            "title": "🌾 ರೈತ ಸಲಹಾ ಸಾರಾಂಶ (ಕನ್ನಡ)",
            "crop_label": "ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆ",
            "crop_value": f"{crop_loc} ({confidence_pct}% ವಿಶ್ವಾಸ)",
            "fert_label": "ಗೊಬ್ಬರ ಮತ್ತು ಪ್ರಮಾಣ",
            "fert_value": f"{fert_loc} — ಎಕರೆಗೆ {dosage_kg} ಕೆ.ಜಿ.",
            "soil_label": "ಮಣ್ಣಿನ ಪೋಷಕಾಂಶ ಸ್ಥಿತಿ",
            "soil_value": f"ಕೊರತೆ ಇರುವ ಪೋಷಕಾಂಶಗಳು: {def_str}" if deficient_keys else def_str,
            "profit_line": profit_line,
            "tip": "ಸಲಹೆ: ರಾಸಾಯನಿಕ ಗೊಬ್ಬರವನ್ನು ಒಂದೇ ಬಾರಿ ಹಾಕದೆ, ಬಿತ್ತನೆಯ ಸಮಯದಲ್ಲಿ ಮತ್ತು ಬೆಳವಣಿಗೆಯ ಹಂತಗಳಲ್ಲಿ ವಿಭಜಿಸಿ ನೀಡಿ ಹಾಗೂ ಎರೆಹುಳು ಗೊಬ್ಬರ/ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಬಳಸಿ ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಕಾಪಾಡಿ.",
        }

    if language.startswith("हिन्दी"):
        crop_loc = CROP_TRANSLATIONS.get(ck, {}).get("hi", crop_display)
        fert_loc = FERT_TRANSLATIONS.get(fert_name, {}).get("hi", fert_name)
        nutr_map = {"N": "नाइट्रोजन (N)", "P": "फॉस्फोरस (P)", "K": "पोटाश (K)"}
        def_str = ", ".join(nutr_map[k] for k in deficient_keys) if deficient_keys else "मिट्टी के मुख्य पोषक तत्व संतुलित हैं"
        profit_line = f"अनुमानित शुद्ध लाभ: ₹{net_profit_inr:,} प्रति एकड़" if net_profit_inr is not None else ""
        return {
            "title": "🌾 किसान सलाह सारांश (हिन्दी)",
            "crop_label": "सुझाई गई फसल",
            "crop_value": f"{crop_loc} ({confidence_pct}% सटीकता)",
            "fert_label": "उर्वरक और मात्रा",
            "fert_value": f"{fert_loc} — {dosage_kg} किग्रा / एकड़",
            "soil_label": "मिट्टी पोषक तत्व स्थिति",
            "soil_value": f"कमी वाले पोषक तत्व: {def_str}" if deficient_keys else def_str,
            "profit_line": profit_line,
            "tip": "सुझाव: उर्वरक की पूरी मात्रा एक साथ न डालें; बुवाई और वृद्धि की अवस्थाओं में विभाजित कर दें तथा 50% जैविक खाद (वर्मीकम्पोस्ट/गोबर खाद) मिलाकर मिट्टी की उर्वरता बढ़ाएँ।",
        }

    # English default
    nutr_map = {"N": "Nitrogen (N)", "P": "Phosphorus (P)", "K": "Potassium (K)"}
    def_str = ", ".join(nutr_map[k] for k in deficient_keys) if deficient_keys else "Core NPK levels are well-balanced"
    profit_line = f"Estimated Net Profit: ₹{net_profit_inr:,} / acre" if net_profit_inr is not None else ""
    return {
        "title": "🌾 Farmer Advisory Summary (English)",
        "crop_label": "Recommended Crop",
        "crop_value": f"{crop_display} ({confidence_pct}% confidence)",
        "fert_label": "Fertilizer & Dosage",
        "fert_value": f"{fert_name} — {dosage_kg} kg / acre",
        "soil_label": "Soil Nutrient Status",
        "soil_value": f"Deficient nutrients to replenish: {def_str}" if deficient_keys else def_str,
        "profit_line": profit_line,
        "tip": "Tip: Apply fertilizer in split doses (basal + top-dressing) rather than all at once, and integrate 50% organic compost/FYM to protect soil carbon and cut synthetic input costs.",
    }


# =====================================================================
# 5. PRINTABLE 1-PAGE BRANDED PDF PRESCRIPTION CARD
# =====================================================================

def generate_prescription_pdf(
    farmer_name: str,
    region: str,
    sample_id: str,
    soil_data: Dict[str, Any],
    crop_data: Dict[str, Any],
    fert_data: Dict[str, Any],
    anomaly_data: Dict[str, Any],
    dated_schedule: List[Dict[str, Any]],
    roi_rows: List[Dict[str, Any]],
    inm_plan: Dict[str, Any],
    logo_path: Optional[str] = None,
) -> bytes:
    """
    Generate a clean, printable 1-page A4 PDF Farmer Advisory & Prescription Card
    using matplotlib PdfPages (zero external PDF library dependencies).
    """
    buf = io.BytesIO()
    with PdfPages(buf) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)  # A4 portrait
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 140)
        ax.axis("off")

        # Background
        fig.patch.set_facecolor("#ffffff")

        # Top Brand Header Banner
        header_box = FancyBboxPatch(
            (0, 125.5), 100, 14.5,
            boxstyle="square,pad=0",
            facecolor="#1b5e20", edgecolor="none",
        )
        ax.add_patch(header_box)

        # Optional logo thumbnail inside header
        text_x = 4.5
        if logo_path and os.path.exists(logo_path):
            try:
                from PIL import Image
                img = Image.open(logo_path).convert("RGBA")
                logo_ax = fig.add_axes([0.04, 0.908, 0.08, 0.068])
                logo_ax.imshow(img)
                logo_ax.axis("off")
                text_x = 13.8
            except Exception:
                pass

        ax.text(text_x, 134.2, "BhūMedhā — Soil & Fertilizer Advisory Card", color="#ffffff", fontsize=15, fontweight="bold")
        ax.text(text_x, 130.0, "Intelligence Rooted in Nature.  |  Explainable AI (XAI) Precision Agriculture Prescription", color="#dcedc8", fontsize=9)
        ax.text(
            96.0, 134.2,
            f"Date: {datetime.now().strftime('%d %b %Y')}",
            color="#ffffff", fontsize=9, fontweight="bold", ha="right",
        )
        ax.text(
            96.0, 130.0,
            f"Sample ID: {sample_id or 'Field-Sample'}",
            color="#dcedc8", fontsize=8.5, ha="right",
        )

        # Farmer Metadata Strip
        meta_box = FancyBboxPatch(
            (4, 117.8), 92, 5.8,
            boxstyle="round,pad=0.3,rounding_size=1.0",
            facecolor="#f1f8e9", edgecolor="#c8e6c9", linewidth=1,
        )
        ax.add_patch(meta_box)
        anomaly_label = "ANOMALY FLAGGED" if anomaly_data.get("is_anomalous") else f"VERIFIED ({anomaly_data.get('normality_confidence', 100)}% Normal)"
        ax.text(6, 121.3, f"Farmer / User: {farmer_name}", fontsize=9, fontweight="bold", color="#1b5e20")
        ax.text(44, 121.3, f"Region: {region or 'All India'}", fontsize=9, color="#333333")
        ax.text(6, 118.9, f"Soil Sensor Verification: {anomaly_label}", fontsize=8.5, color="#b71c1c" if anomaly_data.get("is_anomalous") else "#2e7d32", fontweight="bold")

        # Primary 3 KPI Prescription Cards
        primary_roi = roi_rows[0] if roi_rows else None
        cards = [
            ("RECOMMENDED CROP", str(crop_data.get("primary_crop_display", "-")), f"Confidence: {crop_data.get('confidence_percentage', 0)}%", "#2e7d32", "#e8f5e9"),
            ("FERTILIZER & DOSAGE", str(fert_data.get("recommended_fertilizer", "-")), f"{fert_data.get('recommended_quantity_kg_acre', 0)} kg / acre", "#1565c0", "#e3f2fd"),
            ("ESTIMATED NET PROFIT", f"Rs. {primary_roi['net_profit_inr']:,} / acre" if primary_roi else "N/A", f"ROI: {primary_roi['roi_pct']}%" if primary_roi else "", "#e65100", "#fff3e0"),
        ]
        for idx, (label, val, sub, accent, bg) in enumerate(cards):
            cx = 4 + idx * 31.3
            card = FancyBboxPatch(
                (cx, 102.5), 29.4, 13.0,
                boxstyle="round,pad=0.3,rounding_size=1.2",
                facecolor=bg, edgecolor=accent, linewidth=1.3,
            )
            ax.add_patch(card)
            ax.text(cx + 2.0, 112.6, label, fontsize=7.5, fontweight="bold", color=accent)
            ax.text(cx + 2.0, 107.6, val, fontsize=11.5, fontweight="bold", color="#111827")
            ax.text(cx + 2.0, 104.2, sub, fontsize=8.2, color="#374151")

        # Section 1: Soil & Climate Parameters + Nutrient Gap
        ax.text(4, 98.0, "1. Soil & Climate Parameters with Nutrient Gap", fontsize=10.5, fontweight="bold", color="#1b5e20")
        ax.plot([4, 96], [96.8, 96.8], color="#c8e6c9", linewidth=1)

        gap = fert_data.get("nutrient_gap", {})
        actual = gap.get("actual", soil_data)
        target = gap.get("target", {})
        status = gap.get("status", {})

        soil_rows = [
            ("Nitrogen (N)", f"{soil_data.get('N', 0)} kg/ha", f"{target.get('N', '-')} kg/ha", str(status.get("N", "-"))),
            ("Phosphorus (P)", f"{soil_data.get('P', 0)} kg/ha", f"{target.get('P', '-')} kg/ha", str(status.get("P", "-"))),
            ("Potassium (K)", f"{soil_data.get('K', 0)} kg/ha", f"{target.get('K', '-')} kg/ha", str(status.get("K", "-"))),
            ("Organic Carbon", f"{soil_data.get('organic_carbon', 0)} %", f"{target.get('organic_carbon', '-')} %", str(status.get("organic_carbon", "-"))),
            ("Soil pH", f"{soil_data.get('pH', 0)}", f"{target.get('pH', '-')}", "Optimal" if abs(float(gap.get("gap", {}).get("pH", 0))) < 0.5 else "Adjust"),
        ]

        # Header row
        ax.add_patch(FancyBboxPatch((4, 91.5), 58, 4.0, boxstyle="square,pad=0", facecolor="#e8f5e9", edgecolor="#c8e6c9", linewidth=0.7))
        ax.text(5.5, 92.8, "Parameter", fontsize=8, fontweight="bold", color="#1b5e20")
        ax.text(24.0, 92.8, "Actual", fontsize=8, fontweight="bold", color="#1b5e20")
        ax.text(37.5, 92.8, "Target", fontsize=8, fontweight="bold", color="#1b5e20")
        ax.text(50.5, 92.8, "Status", fontsize=8, fontweight="bold", color="#1b5e20")

        for r_idx, (p_name, act_v, tgt_v, st_v) in enumerate(soil_rows):
            ry = 87.3 - r_idx * 4.0
            bg_c = "#ffffff" if r_idx % 2 == 0 else "#f9fafb"
            ax.add_patch(FancyBboxPatch((4, ry), 58, 4.0, boxstyle="square,pad=0", facecolor=bg_c, edgecolor="#e5e7eb", linewidth=0.5))
            ax.text(5.5, ry + 1.3, p_name, fontsize=8, color="#1f2937")
            ax.text(24.0, ry + 1.3, act_v, fontsize=8, color="#1f2937")
            ax.text(37.5, ry + 1.3, tgt_v, fontsize=8, color="#4b5563")
            ax.text(50.5, ry + 1.3, st_v[:14], fontsize=7.8, fontweight="bold", color="#b45309" if "Deficit" in st_v else "#1b5e20")

        # Climate box right next to soil table
        clim_box = FancyBboxPatch(
            (64.5, 71.3), 31.5, 24.2,
            boxstyle="round,pad=0.3,rounding_size=1.0",
            facecolor="#f8fafc", edgecolor="#cbd5e1", linewidth=0.9,
        )
        ax.add_patch(clim_box)
        ax.text(66.5, 92.3, "Climate Profile", fontsize=8.8, fontweight="bold", color="#0f172a")
        ax.text(66.5, 87.3, f"Temperature:  {soil_data.get('temperature', 0)} °C", fontsize=8.3, color="#334155")
        ax.text(66.5, 82.8, f"Humidity:       {soil_data.get('humidity', 0)} %", fontsize=8.3, color="#334155")
        ax.text(66.5, 78.3, f"Rainfall:        {soil_data.get('rainfall', 0)} mm", fontsize=8.3, color="#334155")
        if roi_rows:
            ax.text(66.5, 73.5, f"Crop Cycle:    ~{roi_rows[0]['duration_days']} days", fontsize=8.3, color="#1b5e20", fontweight="bold")

        # Section 2: Split-Application Schedule (with exact calendar dates)
        ax.text(4, 66.2, "2. Split-Application Fertilizer Schedule", fontsize=10.5, fontweight="bold", color="#1b5e20")
        ax.plot([4, 96], [65.0, 65.0], color="#c8e6c9", linewidth=1)

        sy = 60.2
        for step in dated_schedule[:3]:
            sbox = FancyBboxPatch(
                (4, sy - 4.2), 92, 7.2,
                boxstyle="round,pad=0.25,rounding_size=0.8",
                facecolor="#eef6fc", edgecolor="#90caf9", linewidth=0.8,
            )
            ax.add_patch(sbox)
            date_lbl = f"Date: {step['target_date_str']} (Day +{step['day_offset']})" if "target_date_str" in step else ""
            ax.text(6.0, sy + 0.5, f"{step['stage']}  —  {step['dosage_kg']} kg/acre", fontsize=8.6, fontweight="bold", color="#0d47a1")
            if date_lbl:
                ax.text(94.0, sy + 0.5, date_lbl, fontsize=8.2, fontweight="bold", color="#1b5e20", ha="right")
            ax.text(6.0, sy - 2.6, str(step.get("description", ""))[:105], fontsize=7.8, color="#334155")
            sy -= 9.0

        # Section 3: Top-3 Crop Profit & ROI Comparison
        roi_top_y = sy - 1.5
        ax.text(4, roi_top_y, "3. Top-3 Crop Profitability Comparison (Rs. / acre)", fontsize=10.5, fontweight="bold", color="#1b5e20")
        ax.plot([4, 96], [roi_top_y - 1.2, roi_top_y - 1.2], color="#c8e6c9", linewidth=1)

        hy = roi_top_y - 6.0
        ax.add_patch(FancyBboxPatch((4, hy), 92, 3.8, boxstyle="square,pad=0", facecolor="#e8f5e9", edgecolor="#c8e6c9", linewidth=0.7))
        ax.text(5.5, hy + 1.2, "Crop", fontsize=8, fontweight="bold", color="#1b5e20")
        ax.text(24.0, hy + 1.2, "AI Match", fontsize=8, fontweight="bold", color="#1b5e20")
        ax.text(38.0, hy + 1.2, "Est. Yield", fontsize=8, fontweight="bold", color="#1b5e20")
        ax.text(54.0, hy + 1.2, "Gross Rev.", fontsize=8, fontweight="bold", color="#1b5e20")
        ax.text(70.5, hy + 1.2, "Net Profit", fontsize=8, fontweight="bold", color="#1b5e20")
        ax.text(87.0, hy + 1.2, "ROI", fontsize=8, fontweight="bold", color="#1b5e20")

        for idx, r in enumerate(roi_rows[:3]):
            ry = hy - (idx + 1) * 3.9
            bg_c = "#ffffff" if idx % 2 == 0 else "#f9fafb"
            ax.add_patch(FancyBboxPatch((4, ry), 92, 3.9, boxstyle="square,pad=0", facecolor=bg_c, edgecolor="#e5e7eb", linewidth=0.5))
            ax.text(5.5, ry + 1.2, r["crop_display"], fontsize=8, fontweight="bold" if idx == 0 else "normal", color="#111827")
            ax.text(24.0, ry + 1.2, f"{r['suitability_pct']}%", fontsize=8, color="#1f2937")
            ax.text(38.0, ry + 1.2, f"{r['expected_yield_qtl_acre']} qtl", fontsize=8, color="#1f2937")
            ax.text(54.0, ry + 1.2, f"Rs. {r['gross_revenue_inr']:,}", fontsize=8, color="#1f2937")
            ax.text(70.5, ry + 1.2, f"Rs. {r['net_profit_inr']:,}", fontsize=8, fontweight="bold", color="#1b5e20")
            ax.text(87.0, ry + 1.2, f"{r['roi_pct']}%", fontsize=8, fontweight="bold", color="#1565c0")

        # Section 4: 50% Organic + 50% Chemical Sustainability Snapshot
        inm_y = hy - (len(roi_rows[:3]) + 1) * 3.9 - 2.5
        if inm_y > 12:
            env = inm_plan.get("environmental_analysis", {})
            econ_i = inm_plan.get("economic_analysis", {})
            inm_box = FancyBboxPatch(
                (4, max(8.5, inm_y - 9.0)), 92, 10.5,
                boxstyle="round,pad=0.3,rounding_size=1.0",
                facecolor="#f1f8e9", edgecolor="#81c784", linewidth=1.0,
            )
            ax.add_patch(inm_box)
            box_top = max(8.5, inm_y - 9.0) + 10.5
            ax.text(6.0, box_top - 2.6, "4. Recommended Integrated Nutrient Management (50% Organic + 50% Chemical)", fontsize=8.8, fontweight="bold", color="#1b5e20")
            ax.text(
                6.0, box_top - 5.6,
                f"Blend: {inm_plan.get('allocated_organic_kg', 0)} kg/acre {inm_plan.get('organic_source', 'Vermicompost')}  +  "
                f"{inm_plan.get('allocated_chemical_kg', 0)} kg/acre {inm_plan.get('chemical_type', '')}",
                fontsize=8.2, color="#1f2937",
            )
            ax.text(
                6.0, box_top - 8.4,
                f"Est. Input Cost: Rs. {econ_i.get('total_integrated_cost_inr', 0):,.0f}/acre   |   "
                f"CO2e Saved: {env.get('carbon_saved_kg_co2e', 0)} kg/acre ({env.get('carbon_reduction_percentage', 0)}% reduction)",
                fontsize=8.1, fontweight="bold", color="#2e7d32",
            )

        # Bottom Copyright & Agronomic Disclaimer Strip
        footer_box = FancyBboxPatch((0, 0), 100, 6.2, boxstyle="square,pad=0", facecolor="#1b5e20", edgecolor="none")
        ax.add_patch(footer_box)
        ax.text(4.0, 3.6, "Agronomic Note: Validate severe soil anomalies with a certified ICAR / SAU Soil Testing Laboratory before bulk application.", color="#dcedc8", fontsize=6.8)
        ax.text(4.0, 1.4, "© 2026 BhūMedhā  |  Intelligence Rooted in Nature.  |  Decision-Support Advisory Generated by Explainable AI", color="#ffffff", fontsize=7.4, fontweight="bold")

        pdf.savefig(fig)
        plt.close(fig)

    buf.seek(0)
    return buf.getvalue()
