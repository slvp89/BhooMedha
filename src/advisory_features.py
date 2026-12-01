"""
BhooMedha Smart Advisory Features Module:
1. Live Weather Auto-Fetch via Open-Meteo (Free, No API Key)
2. Crop Profit & ROI Estimator (INR / acre) for all 22 crop classes
3. Dated Fertilizer Split-Application Schedule & RFC 5545 .ics Calendar Export
4. Smart Crop Water Supply & Irrigation Planner (ICAR / FAO-56, all 22 crops)
5. Multilingual Farmer Advisory Summary (English / Kannada / Hindi)
6. Printable 1-Page Branded PDF Prescription Card (Matplotlib PdfPages + Pillow)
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
    irrigation_plan: Optional[Dict[str, Any]] = None,
    sowing_date: Optional[date] = None,
) -> str:
    """Build an RFC 5545 .ics iCalendar file with fertilizer application & critical irrigation reminders."""
    now_stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//BhooMedha Precision Agriculture//Fertilizer & Irrigation Schedule//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    safe_note = re.sub(r"[\r\n,;]+", " ", sample_note or "Field").strip()

    for idx, step in enumerate(dated_schedule, start=1):
        dt_start = step["target_date"].strftime("%Y%m%d")
        dt_end = (step["target_date"] + timedelta(days=1)).strftime("%Y%m%d")
        uid = f"bhoomedha-fert-{dt_start}-{idx}@bhoomedha.ai"
        summary = f"BhooMedha: Apply {step['dosage_kg']} kg/acre {fert_name} ({crop_display})"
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

    # Add critical irrigation stage reminders if irrigation_plan provided
    if irrigation_plan and sowing_date is not None:
        method_name = irrigation_plan.get("selected_method", "Precision Irrigation")
        for s_idx, stg in enumerate(irrigation_plan.get("stage_schedule", []), start=1):
            if not stg.get("critical", False):
                continue
            day_start = int(stg.get("start_day", 0))
            ev_dt = sowing_date + timedelta(days=day_start)
            dt_start = ev_dt.strftime("%Y%m%d")
            dt_end = (ev_dt + timedelta(days=1)).strftime("%Y%m%d")
            uid = f"bhoomedha-water-{dt_start}-{s_idx}@bhoomedha.ai"
            summary = f"BhooMedha Water Alert: {stg['stage']} Irrigation ({crop_display})"
            desc = (
                f"Field: {safe_note}\\n"
                f"Crop: {crop_display}\\n"
                f"Critical Water Stage: {stg['stage']} ({stg['day_window']})\\n"
                f"Method: {method_name} | Interval: Every {stg['interval_days']} days\\n"
                f"Stage Water Budget: {stg['water_mm']} mm (~{stg['liters']:,} L for {irrigation_plan.get('farm_acres', 1.0)} ac)\\n"
                f"Agronomic Tip: {stg['tip']}"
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
                    f"DESCRIPTION:Reminder: Critical irrigation stage for {crop_display} starts tomorrow.",
                    "END:VALARM",
                    "END:VEVENT",
                ]
            )

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


# =====================================================================
# 3B. SMART CROP WATER SUPPLY & IRRIGATION PLANNER (ICAR / FAO-56)
# =====================================================================

IRRIGATION_METHOD_EFFICIENCY: Dict[str, Dict[str, Any]] = {
    "Drip Irrigation": {"efficiency": 0.90, "badge": "90% Efficiency • Best Water Saver"},
    "Micro-Sprinkler / Drip": {"efficiency": 0.85, "badge": "85% Efficiency • Ideal for Orchards"},
    "Sprinkler Irrigation": {"efficiency": 0.78, "badge": "78% Efficiency • Uniform Field Coverage"},
    "Alternate Wetting & Drying (AWD)": {"efficiency": 0.75, "badge": "75% Efficiency • Cuts Paddy Methane & Water"},
    "Furrow / Ridge Irrigation": {"efficiency": 0.68, "badge": "68% Efficiency • Good Root Aeration"},
    "Traditional Flood / Basin": {"efficiency": 0.55, "badge": "55% Efficiency • Baseline (High Runoff Loss)"},
}

# ICAR / FAO-56 crop water specs for all 22 ML crop classes
CROP_IRRIGATION_DB: Dict[str, Dict[str, Any]] = {
    "rice": {
        "water_need_mm": (1100, 1300), "recommended_method": "Alternate Wetting & Drying (AWD)",
        "interval_days": 4, "depth_mm": 50, "water_class": "High Water Demand",
        "drainage_note": "Maintain 2–5 cm shallow standing water during active tillering and flowering; drain 12–15 days before harvest.",
        "stages": [
            ("Transplanting & Rooting", 0, 20, 0.20, True, "Keep 2–3 cm thin film of water for rapid seedling establishment."),
            ("Active Tillering", 21, 55, 0.30, False, "Use AWD: re-irrigate when field water drops 15 cm below soil surface."),
            ("Panicle Initiation & Flowering", 56, 95, 0.35, True, "Most water-critical stage — never allow moisture stress during heading."),
            ("Grain Filling & Maturity", 96, 125, 0.15, False, "Gradually taper water and drain completely 2 weeks before harvest."),
        ],
    },
    "maize": {
        "water_need_mm": (500, 650), "recommended_method": "Sprinkler Irrigation",
        "interval_days": 8, "depth_mm": 45, "water_class": "Moderate Water Demand",
        "drainage_note": "Highly sensitive to waterlogging — ensure ridge-and-furrow drainage during monsoon rains.",
        "stages": [
            ("Emergence & Knee-High", 0, 25, 0.18, False, "Light irrigation to ensure uniform germination without crusting."),
            ("Vegetative Stem Elongation", 26, 50, 0.25, False, "Maintain steady soil moisture to support stalk vigor."),
            ("Tasseling & Silking", 51, 78, 0.37, True, "Peak critical stage — even 2 days of drought can cut grain set by 20%."),
            ("Grain Filling & Dough", 79, 105, 0.20, True, "Keep moisture steady for plump kernels; stop 10 days before harvest."),
        ],
    },
    "chickpea": {
        "water_need_mm": (300, 400), "recommended_method": "Sprinkler Irrigation",
        "interval_days": 18, "depth_mm": 40, "water_class": "Low Water Demand (Drought Hardy)",
        "drainage_note": "Excess irrigation triggers vegetative overgrowth and wilt — avoid standing water completely.",
        "stages": [
            ("Pre-Sowing & Emergence", 0, 25, 0.25, False, "Usually sown on residual moisture; light irrigation only if topsoil is dry."),
            ("Branching Stage", 26, 50, 0.25, True, "One protective irrigation at 35–45 DAS boosts pod-bearing branches."),
            ("Pod Formation & Flowering", 51, 85, 0.35, True, "Key critical irrigation at early pod set; avoid heavy watering during peak bloom."),
            ("Pod Maturation", 86, 110, 0.15, False, "Withhold irrigation to promote uniform golden maturity."),
        ],
    },
    "kidneybeans": {
        "water_need_mm": (380, 480), "recommended_method": "Sprinkler Irrigation",
        "interval_days": 10, "depth_mm": 35, "water_class": "Low-Moderate Water Demand",
        "drainage_note": "Shallow root system requires light, frequent watering with well-drained loamy soil.",
        "stages": [
            ("Germination & Establishment", 0, 20, 0.20, False, "Light uniform watering avoids seed rot."),
            ("Vegetative Branching", 21, 45, 0.25, False, "Irrigate every 10–12 days to sustain nodulation."),
            ("Flowering & Pod Set", 46, 75, 0.38, True, "Critical moisture window — drought causes severe flower drop."),
            ("Seed Filling & Dry-Down", 76, 100, 0.17, False, "Reduce watering as pods begin turning yellow."),
        ],
    },
    "pigeonpeas": {
        "water_need_mm": (450, 600), "recommended_method": "Furrow / Ridge Irrigation",
        "interval_days": 16, "depth_mm": 45, "water_class": "Low-Moderate Water Demand",
        "drainage_note": "Deep taproot tolerates dry spells well but succumbs rapidly to waterlogging.",
        "stages": [
            ("Establishment", 0, 30, 0.18, False, "Ensure good drainage; light life-saving watering only if dry spell > 15 days."),
            ("Branching & Canopy", 31, 75, 0.24, False, "Supplemental furrow irrigation if monsoon withdraws early."),
            ("Flowering & Pod Initiation", 76, 120, 0.38, True, "Most responsive stage — 1–2 irrigations raise yield by 25–30%."),
            ("Pod Filling & Ripening", 121, 155, 0.20, True, "One final irrigation during pod fill maximizes grain weight."),
        ],
    },
    "mothbeans": {
        "water_need_mm": (250, 350), "recommended_method": "Sprinkler Irrigation",
        "interval_days": 20, "depth_mm": 30, "water_class": "Very Low Water Demand (Arid Hardy)",
        "drainage_note": "Naturally adapted to sandy arid plains; over-irrigation increases root rot.",
        "stages": [
            ("Germination", 0, 18, 0.25, False, "Relies primarily on early monsoon showers; minimal supplemental water."),
            ("Spreading Canopy", 19, 42, 0.25, False, "Irrigate only if severe heatwave wilts foliage."),
            ("Flowering & Podding", 43, 68, 0.35, True, "Single protective sprinkler cycle during podding prevents shedding."),
            ("Harvest Dry-Down", 69, 85, 0.15, False, "No irrigation needed; keep field dry for clean harvest."),
        ],
    },
    "mungbean": {
        "water_need_mm": (300, 400), "recommended_method": "Sprinkler Irrigation",
        "interval_days": 12, "depth_mm": 35, "water_class": "Low Water Demand",
        "drainage_note": "Short 70-day pulse crop; requires crisp drainage to protect nitrogen-fixing nodules.",
        "stages": [
            ("Sowing & Emergence", 0, 15, 0.22, False, "Pre-sowing moisture ensures fast 4-day emergence."),
            ("Pre-Flowering Growth", 16, 32, 0.25, True, "First light irrigation at 20–25 DAS strengthens canopy."),
            ("Flowering & Pod Development", 33, 55, 0.38, True, "Critical irrigation at 40–45 DAS boosts pod count per plant."),
            ("Pod Ripening", 56, 70, 0.15, False, "Stop watering 10 days before picking to avoid second flush."),
        ],
    },
    "blackgram": {
        "water_need_mm": (320, 420), "recommended_method": "Sprinkler Irrigation",
        "interval_days": 12, "depth_mm": 35, "water_class": "Low Water Demand",
        "drainage_note": "Avoid ponding; standing water causes yellow mosaic stress and root asphyxiation.",
        "stages": [
            ("Establishment", 0, 18, 0.20, False, "Light soil moisture for quick germination."),
            ("Vegetative Branching", 19, 38, 0.25, False, "Protective watering only during dry spells > 12 days."),
            ("Flowering & Pod Fill", 39, 64, 0.40, True, "Critical moisture stage — prevents blossom drop and shriveled seeds."),
            ("Maturity", 65, 80, 0.15, False, "Cut off water for uniform dry pods."),
        ],
    },
    "lentil": {
        "water_need_mm": (280, 380), "recommended_method": "Sprinkler Irrigation",
        "interval_days": 18, "depth_mm": 35, "water_class": "Low Water Demand",
        "drainage_note": "Rabi pulse thriving on stored moisture; 1–2 light irrigations are optimal.",
        "stages": [
            ("Seedling Establishment", 0, 25, 0.20, False, "Sown on conserved winter soil moisture."),
            ("Pre-Flowering / Branching", 26, 55, 0.30, True, "First light irrigation around 40–45 DAS."),
            ("Pod Formation", 56, 90, 0.35, True, "Second critical irrigation at early pod filling."),
            ("Ripening", 91, 115, 0.15, False, "Keep dry during final 3 weeks for clean threshing."),
        ],
    },
    "pomegranate": {
        "water_need_mm": (750, 950), "recommended_method": "Drip Irrigation",
        "interval_days": 3, "depth_mm": 22, "water_class": "Moderate-High (Precision Drip)",
        "drainage_note": "Irregular watering causes fruit cracking — steady daily/alternate-day drip is essential.",
        "stages": [
            ("Bahar Stress & Flowering", 0, 35, 0.18, True, "Resume controlled drip gradually after stress period to trigger bloom."),
            ("Fruit Set & Sizing", 36, 95, 0.35, True, "Consistent drip prevents flower drop and promotes uniform fruit size."),
            ("Aril Development & Colour", 96, 150, 0.32, True, "Avoid sudden water spikes which split fruit rinds."),
            ("Harvest & Rest", 151, 180, 0.15, False, "Slightly taper drip 10 days before picking to increase sweetness (Brix)."),
        ],
    },
    "banana": {
        "water_need_mm": (1400, 1800), "recommended_method": "Drip Irrigation",
        "interval_days": 2, "depth_mm": 20, "water_class": "Very High Water Demand",
        "drainage_note": "Needs abundant moisture with zero stagnation — drip irrigation saves 45% water & raises bunch weight.",
        "stages": [
            ("Planting & Establishment", 0, 60, 0.18, False, "Deliver 8–10 L/plant/day via inline drippers."),
            ("Vegetative Leaf Growth", 61, 165, 0.32, True, "Increase to 15–20 L/plant/day; broad leaves transpire rapidly."),
            ("Shooting & Bunch Emergence", 166, 255, 0.34, True, "Peak critical water phase (20–25 L/plant/day) — dictates finger length."),
            ("Bunch Filling & Harvest", 256, 330, 0.16, False, "Maintain steady moisture; taper slightly 10 days pre-harvest."),
        ],
    },
    "mango": {
        "water_need_mm": (850, 1100), "recommended_method": "Micro-Sprinkler / Drip",
        "interval_days": 7, "depth_mm": 35, "water_class": "Moderate-High (Orchard)",
        "drainage_note": "Withhold water 45–60 days before flowering to induce blossoms; resume after fruit set.",
        "stages": [
            ("Pre-Bloom Dry Stress", 0, 35, 0.10, False, "Keep root zone lightly stressed to trigger floral panicles."),
            ("Fruit Set (Pea-Size)", 36, 75, 0.32, True, "Start micro-sprinkler/drip immediately at pea-size stage to curb fruit drop."),
            ("Marble to Stone Sizing", 76, 120, 0.40, True, "Critical sizing stage — regular drip prevents spongy tissue and drop."),
            ("Pre-Harvest Ripening", 121, 150, 0.18, False, "Stop irrigation 15 days before harvest for better aroma and TSS."),
        ],
    },
    "grapes": {
        "water_need_mm": (700, 950), "recommended_method": "Drip Irrigation",
        "interval_days": 2, "depth_mm": 18, "water_class": "Moderate-High (Precision Drip)",
        "drainage_note": "Overhead wetting spreads downy mildew — strictly use sub-canopy drip irrigation.",
        "stages": [
            ("Pruning & Bud Break", 0, 30, 0.18, False, "Moderate drip awakens uniform bud burst."),
            ("Shoot Growth & Bloom", 31, 65, 0.27, True, "Steady light drip; avoid excess water right during pollination."),
            ("Berry Setting & Sizing", 66, 120, 0.38, True, "Peak demand stage for crisp, large berries."),
            ("Veraison & Sugar Ripening", 121, 160, 0.17, False, "Controlled deficit drip boosts sugar content and stops berry cracking."),
        ],
    },
    "watermelon": {
        "water_need_mm": (420, 560), "recommended_method": "Drip Irrigation",
        "interval_days": 4, "depth_mm": 25, "water_class": "Moderate Water Demand",
        "drainage_note": "Drip under plastic mulch cuts evaporation by 35% and prevents vine fungal rot.",
        "stages": [
            ("Seedling & Vine Start", 0, 20, 0.18, False, "Light frequent drip keeps roots active."),
            ("Vine Running & Flowering", 21, 45, 0.30, True, "Keep soil evenly moist for vigorous pollination."),
            ("Fruit Swelling", 46, 70, 0.38, True, "Peak water requirement (fruit is >90% water) — never skip watering."),
            ("Sweetening & Harvest", 71, 85, 0.14, False, "Cut water 7–10 days before harvest to concentrate sweetness."),
        ],
    },
    "muskmelon": {
        "water_need_mm": (380, 500), "recommended_method": "Drip Irrigation",
        "interval_days": 4, "depth_mm": 24, "water_class": "Moderate Water Demand",
        "drainage_note": "Keep foliage and fruit base dry with drip lines to avoid powdery mildew.",
        "stages": [
            ("Emergence & Early Vine", 0, 18, 0.18, False, "Light moisture for quick vine establishment."),
            ("Flowering & Fruit Set", 19, 42, 0.30, True, "Consistent root moisture supports high fruit set."),
            ("Fruit Expansion", 43, 66, 0.38, True, "Critical sizing stage; uneven watering splits fruit skin."),
            ("Netting & Sugar Peak", 67, 80, 0.14, False, "Gradually withhold water 7 days before picking for rich aroma."),
        ],
    },
    "apple": {
        "water_need_mm": (850, 1100), "recommended_method": "Micro-Sprinkler / Drip",
        "interval_days": 6, "depth_mm": 32, "water_class": "Moderate-High (Temperate Orchard)",
        "drainage_note": "Hill-slope orchards benefit greatly from pressure-compensated drip lines preventing erosion.",
        "stages": [
            ("Bud Break & Pink Bloom", 0, 35, 0.18, False, "Ensure moist spring soil after snowmelt."),
            ("Fruit Set & Cell Division", 36, 85, 0.34, True, "Critical stage determining final apple size and calcium uptake."),
            ("Fruit Enlargement", 86, 140, 0.34, True, "Steady drip prevents bitter pit and sunburn stress."),
            ("Colouring & Harvest", 141, 170, 0.14, False, "Moderate watering preserves crispness and storage life."),
        ],
    },
    "orange": {
        "water_need_mm": (900, 1200), "recommended_method": "Drip Irrigation",
        "interval_days": 4, "depth_mm": 26, "water_class": "High Water Demand (Citrus)",
        "drainage_note": "Keep tree trunk collar dry (place drippers 45–60 cm away) to prevent Phytophthora root rot.",
        "stages": [
            ("Bloom Induction & Flowering", 0, 45, 0.18, True, "Resume drip steadily to support healthy blossom set."),
            ("Fruit Set & June Drop Control", 46, 110, 0.32, True, "Water stress here causes heavy premature fruit drop."),
            ("Juice Vesicle Sizing", 111, 195, 0.35, True, "Peak seasonal water need for juicy, thin-skinned fruit."),
            ("Maturation & Harvest", 196, 240, 0.15, False, "Taper slightly to sharpen sugar-acid balance."),
        ],
    },
    "papaya": {
        "water_need_mm": (1100, 1450), "recommended_method": "Drip Irrigation",
        "interval_days": 3, "depth_mm": 24, "water_class": "High Water Demand (Zero Waterlogging)",
        "drainage_note": "Extremely sensitive to collar rot — even 24 hours of standing water can kill papaya trees.",
        "stages": [
            ("Transplanting & Root Set", 0, 45, 0.16, False, "Light drip on raised beds prevents stem rot."),
            ("Rapid Trunk & Canopy", 46, 120, 0.28, False, "Provide 10–15 L/plant/day with strict bed drainage."),
            ("Continuous Flowering & Fruit Set", 121, 215, 0.36, True, "Peak demand (18–22 L/plant/day) for continuous fruit columns."),
            ("Harvesting Phase", 216, 270, 0.20, True, "Maintain steady moisture for uniform sweet pulp."),
        ],
    },
    "coconut": {
        "water_need_mm": (1300, 1700), "recommended_method": "Micro-Sprinkler / Drip",
        "interval_days": 3, "depth_mm": 28, "water_class": "High Year-Round Demand",
        "drainage_note": "Basin mulching with coconut husks + 4 drippers/palm reduces summer water need by 40%.",
        "stages": [
            ("Summer Peak Stress (Mar–May)", 0, 90, 0.34, True, "Provide 40–60 L/palm/day via drip to prevent button shedding."),
            ("Monsoon Maintenance (Jun–Sep)", 91, 210, 0.18, False, "Rain-fed in coastal/Malnad zones; ensure drainage channels are clear."),
            ("Post-Monsoon Nut Sizing (Oct–Dec)", 211, 295, 0.24, True, "Resume drip as rains recede to maintain copra thickness."),
            ("Winter Flowering (Jan–Feb)", 296, 365, 0.24, True, "Steady moisture sustains year-round spathe emergence."),
        ],
    },
    "cotton": {
        "water_need_mm": (650, 850), "recommended_method": "Drip Irrigation",
        "interval_days": 7, "depth_mm": 40, "water_class": "Moderate-High Water Demand",
        "drainage_note": "Black Vertisols retain moisture deeply — avoid over-irrigating seedlings or wet open bolls.",
        "stages": [
            ("Emergence & Squaring", 0, 45, 0.18, False, "Light watering encourages deep taproot exploration."),
            ("Flowering & Square Retention", 46, 90, 0.32, True, "Critical window — stress triggers square and flower shedding."),
            ("Boll Development & Sizing", 91, 135, 0.36, True, "Highest moisture sensitivity for long, strong lint fiber."),
            ("Boll Opening & Picking", 136, 165, 0.14, False, "Stop irrigation once 30% bolls open to prevent boll rot."),
        ],
    },
    "jute": {
        "water_need_mm": (600, 800), "recommended_method": "Furrow / Ridge Irrigation",
        "interval_days": 10, "depth_mm": 45, "water_class": "Moderate-High (Humid Delta)",
        "drainage_note": "Needs warm humid moisture during vegetative growth and water availability later for retting.",
        "stages": [
            ("Pre-Monsoon Germination", 0, 25, 0.22, True, "1–2 light irrigations critical before monsoon onset."),
            ("Active Stem Elongation", 26, 70, 0.36, True, "Maintain steady moisture for tall, unbranched fiber stems."),
            ("Peak Vegetative Canopy", 71, 105, 0.28, False, "Usually met by monsoon rainfall; prevent early waterlogging."),
            ("Pre-Harvest & Retting Prep", 106, 125, 0.14, False, "Harvest at small-pod stage for finest quality fiber."),
        ],
    },
    "coffee": {
        "water_need_mm": (1200, 1600), "recommended_method": "Micro-Sprinkler / Drip",
        "interval_days": 6, "depth_mm": 30, "water_class": "High (Blossom & Backing Showers)",
        "drainage_note": "Hill slopes of Western Ghats / Malnad need shade-tree mulch and timed blossom sprinkler showers.",
        "stages": [
            ("Blossom Shower (Feb–Mar)", 0, 35, 0.22, True, "Critical 25–40 mm overhead sprinkler shower triggers uniform white flowering."),
            ("Backing Shower (Apr–May)", 36, 85, 0.24, True, "Essential 25 mm follow-up irrigation 20–25 days after blossom locks berry set."),
            ("Monsoon Berry Development (Jun–Sep)", 86, 200, 0.34, False, "Natural Western Ghats rainfall meets demand; keep hillside drains open."),
            ("Bean Filling & Ripening (Oct–Dec)", 201, 270, 0.20, True, "Light winter drip sustains bean density and next season's wood."),
        ],
    },
}


def calculate_crop_irrigation_plan(
    crop_key: str,
    rainfall_mm: float,
    temperature_c: float,
    humidity_pct: float,
    farm_acres: float = 1.0,
    organic_carbon: float = 0.65,
    selected_method: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Compute an ICAR / FAO-56 calibrated water supply & irrigation schedule for any
    of the 22 BhooMedha crops, dynamically adjusted for local Rainfall, Temperature,
    Humidity, Organic Carbon water-holding capacity, and Farm Area (acres).
    Hydraulic constant: 1 mm water depth over 1 acre (4,046.86 m²) = 4,047 Liters.
    """
    ck = str(crop_key or "rice").lower().strip()
    spec = CROP_IRRIGATION_DB.get(ck, CROP_IRRIGATION_DB["maize"])

    farm_acres = max(0.25, float(farm_acres))
    rainfall_mm = max(0.0, float(rainfall_mm))
    temperature_c = float(temperature_c)
    humidity_pct = float(humidity_pct)
    organic_carbon = float(organic_carbon)

    min_mm, max_mm = spec["water_need_mm"]
    base_need_mm = (min_mm + max_mm) / 2.0

    # Climate ET0 adjustment factor (heat + dryness increase evapotranspiration)
    temp_adj = max(-0.10, min(0.14, (temperature_c - 25.0) * 0.012))
    hum_adj = max(-0.08, min(0.10, (65.0 - humidity_pct) * 0.0025))
    oc_adj = -0.05 if organic_carbon >= 0.80 else (0.04 if organic_carbon < 0.45 else 0.0)
    climate_factor = round(1.0 + temp_adj + hum_adj + oc_adj, 3)

    adjusted_need_mm = round(base_need_mm * climate_factor, 1)
    # Effective rainfall credit (75% of observed seasonal rainfall infiltrates root zone)
    effective_rainfall_mm = round(min(adjusted_need_mm * 0.90, rainfall_mm * 0.75), 1)
    net_irrigation_mm = round(max(40.0, adjusted_need_mm - effective_rainfall_mm), 1)

    rec_method = spec["recommended_method"]
    method_used = selected_method if selected_method in IRRIGATION_METHOD_EFFICIENCY else rec_method
    method_eff = IRRIGATION_METHOD_EFFICIENCY[method_used]["efficiency"]
    flood_eff = IRRIGATION_METHOD_EFFICIENCY["Traditional Flood / Basin"]["efficiency"]

    # Gross water pumped accounting for irrigation method efficiency (Liters = mm * 4047 * acres)
    LITERS_PER_MM_ACRE = 4047.0
    gross_method_mm = round(net_irrigation_mm / method_eff, 1)
    gross_flood_mm = round(net_irrigation_mm / flood_eff, 1)

    total_liters_method = int(round(gross_method_mm * LITERS_PER_MM_ACRE * farm_acres))
    total_liters_flood = int(round(gross_flood_mm * LITERS_PER_MM_ACRE * farm_acres))
    water_saved_liters = max(0, total_liters_flood - total_liters_method)
    water_saved_pct = round((water_saved_liters / max(1, total_liters_flood)) * 100.0, 1)

    # Dynamic watering interval adjusted for climate heat/humidity
    base_interval = int(spec["interval_days"])
    adj_interval = max(1, int(round(base_interval / max(0.85, min(1.25, climate_factor)))))

    depth_per_cycle_mm = float(spec["depth_mm"])
    est_cycles = max(2, int(round(net_irrigation_mm / max(10.0, depth_per_cycle_mm))))
    liters_per_cycle = int(round((depth_per_cycle_mm / method_eff) * LITERS_PER_MM_ACRE * farm_acres))

    # Demand level classification
    deficit_ratio = net_irrigation_mm / max(1.0, adjusted_need_mm)
    if deficit_ratio < 0.45:
        demand_level = "Low (Mostly Rain-Fed)"
        demand_color = "#2e7d32"
    elif deficit_ratio < 0.75:
        demand_level = "Moderate (Supplemental)"
        demand_color = "#0277bd"
    else:
        demand_level = "High (Active Irrigation)"
        demand_color = "#e65100"

    # Build growth-stage breakdown (including exact Liters/Day per stage)
    total_cycle_days = max(1, max(d_end for _, _, d_end, _, _, _ in spec["stages"]))
    liters_per_day_avg = int(round(total_liters_method / total_cycle_days))
    liters_per_day_per_acre = int(round(liters_per_day_avg / farm_acres))

    stage_schedule: List[Dict[str, Any]] = []
    for stg_name, d_start, d_end, share, is_crit, tip in spec["stages"]:
        stg_net_mm = round(net_irrigation_mm * share, 1)
        stg_gross_liters = int(round((stg_net_mm / method_eff) * LITERS_PER_MM_ACRE * farm_acres))
        stg_days = max(1, int(d_end) - int(d_start) + 1)
        stg_liters_per_day = int(round(stg_gross_liters / stg_days))
        stg_interval = max(1, adj_interval - 1) if is_crit and adj_interval > 2 else adj_interval
        stage_schedule.append(
            {
                "stage": stg_name,
                "start_day": d_start,
                "end_day": d_end,
                "day_window": f"Day {d_start}–{d_end}",
                "stage_days": stg_days,
                "share_pct": int(round(share * 100)),
                "water_mm": stg_net_mm,
                "liters": stg_gross_liters,
                "liters_per_day": stg_liters_per_day,
                "interval_days": stg_interval,
                "critical": is_crit,
                "priority": "🔴 Critical" if is_crit else "🟢 Standard",
                "tip": tip,
            }
        )

    peak_liters_per_day = max(s["liters_per_day"] for s in stage_schedule)

    return {
        "crop": ck,
        "water_class": spec["water_class"],
        "seasonal_need_range_mm": f"{min_mm}–{max_mm} mm",
        "adjusted_need_mm": adjusted_need_mm,
        "effective_rainfall_mm": effective_rainfall_mm,
        "net_irrigation_mm": net_irrigation_mm,
        "climate_factor": climate_factor,
        "demand_level": demand_level,
        "demand_color": demand_color,
        "recommended_method": rec_method,
        "selected_method": method_used,
        "method_efficiency_pct": int(round(method_eff * 100)),
        "farm_acres": farm_acres,
        "cycle_days": total_cycle_days,
        "interval_days": adj_interval,
        "depth_per_cycle_mm": depth_per_cycle_mm,
        "estimated_cycles": est_cycles,
        "liters_per_day": liters_per_day_avg,
        "liters_per_day_per_acre": liters_per_day_per_acre,
        "peak_liters_per_day": peak_liters_per_day,
        "liters_per_cycle": liters_per_cycle,
        "total_liters_season": total_liters_method,
        "flood_liters_season": total_liters_flood,
        "water_saved_liters": water_saved_liters,
        "water_saved_pct": water_saved_pct,
        "drainage_note": spec["drainage_note"],
        "stage_schedule": stage_schedule,
    }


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
    irrigation_plan: Optional[Dict[str, Any]] = None,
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
        water_line = (
            f"{irrigation_plan['selected_method']} — ದಿನಕ್ಕೆ ಸುಮಾರು {irrigation_plan['liters_per_day']:,} ಲೀಟರ್ "
            f"(ಪ್ರತಿ {irrigation_plan['interval_days']} ದಿನಕ್ಕೊಮ್ಮೆ | {irrigation_plan['water_saved_pct']}% ನೀರು ಉಳಿತಾಯ)"
            if irrigation_plan else ""
        )
        return {
            "title": "🌾 ರೈತ ಸಲಹಾ ಸಾರಾಂಶ (ಕನ್ನಡ)",
            "crop_label": "ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆ",
            "crop_value": f"{crop_loc} ({confidence_pct}% ವಿಶ್ವಾಸ)",
            "fert_label": "ಗೊಬ್ಬರ ಮತ್ತು ಪ್ರಮಾಣ",
            "fert_value": f"{fert_loc} — ಎಕರೆಗೆ {dosage_kg} ಕೆ.ಜಿ.",
            "water_label": "ನೀರಾವರಿ ಮತ್ತು ನೀರು ಪೂರೈಕೆ",
            "water_value": water_line,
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
        water_line = (
            f"{irrigation_plan['selected_method']} — लगभग {irrigation_plan['liters_per_day']:,} लीटर / दिन "
            f"(हर {irrigation_plan['interval_days']} दिन पर सिंचाई | {irrigation_plan['water_saved_pct']}% जल बचत)"
            if irrigation_plan else ""
        )
        return {
            "title": "🌾 किसान सलाह सारांश (हिन्दी)",
            "crop_label": "सुझाई गई फसल",
            "crop_value": f"{crop_loc} ({confidence_pct}% सटीकता)",
            "fert_label": "उर्वरक और मात्रा",
            "fert_value": f"{fert_loc} — {dosage_kg} किग्रा / एकड़",
            "water_label": "सिंचाई एवं जल आपूर्ति",
            "water_value": water_line,
            "soil_label": "मिट्टी पोषक तत्व स्थिति",
            "soil_value": f"कमी वाले पोषक तत्व: {def_str}" if deficient_keys else def_str,
            "profit_line": profit_line,
            "tip": "सुझाव: उर्वरक की पूरी मात्रा एक साथ न डालें; बुवाई और वृद्धि की अवस्थाओं में विभाजित कर दें तथा 50% जैविक खाद (वर्मीकम्पोस्ट/गोबर खाद) मिलाकर मिट्टी की उर्वरता बढ़ाएँ।",
        }

    # English default
    nutr_map = {"N": "Nitrogen (N)", "P": "Phosphorus (P)", "K": "Potassium (K)"}
    def_str = ", ".join(nutr_map[k] for k in deficient_keys) if deficient_keys else "Core NPK levels are well-balanced"
    profit_line = f"Estimated Net Profit: ₹{net_profit_inr:,} / acre" if net_profit_inr is not None else ""
    water_line = (
        f"{irrigation_plan['selected_method']} — ~{irrigation_plan['liters_per_day']:,} Liters / day "
        f"(Peak: {irrigation_plan['peak_liters_per_day']:,} L/day • Every {irrigation_plan['interval_days']} days • saves {irrigation_plan['water_saved_pct']}% vs flood)"
        if irrigation_plan else ""
    )
    return {
        "title": "🌾 Farmer Advisory Summary (English)",
        "crop_label": "Recommended Crop",
        "crop_value": f"{crop_display} ({confidence_pct}% confidence)",
        "fert_label": "Fertilizer & Dosage",
        "fert_value": f"{fert_name} — {dosage_kg} kg / acre",
        "water_label": "Water Supply & Irrigation",
        "water_value": water_line,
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
    irrigation_plan: Optional[Dict[str, Any]] = None,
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

        ax.text(text_x, 134.2, "BhooMedha — Soil & Fertilizer Advisory Card", color="#ffffff", fontsize=15, fontweight="bold")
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

        # Climate & Water Supply box right next to soil table
        clim_box = FancyBboxPatch(
            (64.5, 71.3), 31.5, 24.2,
            boxstyle="round,pad=0.3,rounding_size=1.0",
            facecolor="#f0f9ff", edgecolor="#bae6fd", linewidth=0.9,
        )
        ax.add_patch(clim_box)
        ax.text(66.2, 92.6, "Climate & Water Supply", fontsize=8.6, fontweight="bold", color="#0369a1")
        ax.text(66.2, 88.6, f"Temp / Hum: {soil_data.get('temperature', 0)}°C | {soil_data.get('humidity', 0)}%", fontsize=7.9, color="#334155")
        ax.text(66.2, 85.1, f"Rainfall: {soil_data.get('rainfall', 0)} mm", fontsize=7.9, color="#334155")
        if irrigation_plan:
            ax.text(66.2, 81.2, f"Method: {irrigation_plan['selected_method'][:22]}", fontsize=7.8, fontweight="bold", color="#0277bd")
            ax.text(66.2, 77.7, f"Daily Need: {irrigation_plan['liters_per_day']:,} L/day ({irrigation_plan['farm_acres']} ac)", fontsize=7.8, color="#1b5e20", fontweight="bold")
            ax.text(66.2, 74.2, f"Per Cycle: {irrigation_plan['liters_per_cycle']:,} L (every {irrigation_plan['interval_days']}d)", fontsize=7.6, color="#1e3a8a")
            ax.text(66.2, 71.8, f"Net {irrigation_plan['net_irrigation_mm']} mm • Saves {irrigation_plan['water_saved_pct']}% vs Flood", fontsize=7.2, color="#2e7d32")
        elif roi_rows:
            ax.text(66.2, 75.5, f"Crop Cycle: ~{roi_rows[0]['duration_days']} days", fontsize=8.3, color="#1b5e20", fontweight="bold")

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
        ax.text(4.0, 1.4, "© 2026 BhooMedha  |  Intelligence Rooted in Nature.  |  Decision-Support Advisory Generated by Explainable AI", color="#ffffff", fontsize=7.4, fontweight="bold")

        pdf.savefig(fig)
        plt.close(fig)

    buf.seek(0)
    return buf.getvalue()
