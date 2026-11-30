"""
Soil Sampling Protocols, Regional Depth Guides, and Nearest Testing Laboratory Locator.
Provides extensive agronomical guidance on how soil samples must be collected from earth,
depth guidelines based on regional soil types and crops, and geospatial lab discovery.
"""

import math
from typing import Dict, List, Any, Optional

# =====================================================================
# 1. STEP-BY-STEP SOIL SAMPLING GUIDE
# =====================================================================

SAMPLING_STEPS = [
    {
        "step": 1,
        "title": "Planning & Homogeneous Units",
        "icon": "🗺️",
        "points": [
            "Divide agricultural land into uniform units based on soil color, slope, crop history, and texture.",
            "Avoid unrepresentative spots: bunds, water channels, compost heaps, tree shade, and old manure piles.",
            "Field Area: One composite sample should represent no more than 2 to 5 hectares (5 to 12 acres)."
        ]
    },
    {
        "step": 2,
        "title": "Select Tools & Equipment",
        "icon": "🛠️",
        "points": [
            "Recommended Tools: Stainless steel soil auger, tube auger, or a clean khurpi / spade.",
            "Container: Clean plastic bucket (NEVER use galvanized or rusted iron buckets as they ruin Zinc/Iron tests).",
            "Packing: Clean polythene or cloth bags with waterproof tags and permanent markers."
        ]
    },
    {
        "step": 3,
        "title": "Surface Cleaning",
        "icon": "🧹",
        "points": [
            "Clear dry surface litter, mulch, stubble, weeds, and pebbles from the chosen sampling spot.",
            "Crucial Rule: Do NOT scrape away or discard the top layer of actual mineral soil.",
            "Topsoil carries valuable active organic carbon, microbial respiration, and mineralized nutrients."
        ]
    },
    {
        "step": 4,
        "title": "V-Shaped Cut & Core Extraction",
        "icon": "⛏️",
        "points": [
            "Dig a clean 'V'-shaped cut down to recommended depth (15 cm for field crops; 30 cm for deep crops).",
            "Remove all loose excavated soil from the pit floor.",
            "Shave a uniform 1 to 2 cm (1 inch) thick vertical slice of soil from the exposed wall top to bottom."
        ]
    },
    {
        "step": 5,
        "title": "Zig-Zag Trajectory & Collection",
        "icon": "⚡",
        "points": [
            "Walk in a continuous Zig-Zag ('W' or 'Z') pattern across the designated field block.",
            "Collect 10 to 20 individual sub-samples per homogeneous field unit.",
            "Deposit all sub-samples together directly into the clean plastic bucket."
        ]
    },
    {
        "step": 6,
        "title": "Mixing & Quartering Reduction",
        "icon": "🥣",
        "points": [
            "Thoroughly mix all sub-samples inside the bucket, crushing large clods by hand.",
            "Spread evenly in a circle on a clean polythene sheet and divide into four equal quadrants.",
            "Discard two opposite quadrants; remix remaining soil and repeat until ~500 g (0.5 kg) remains."
        ]
    },
    {
        "step": 7,
        "title": "Shade Drying (Never Heat or Sun)",
        "icon": "🌤️",
        "points": [
            "Spread the 500 g composite sample on clean paper under shade at room temperature.",
            "Air-dry completely under shade away from contamination.",
            "Never expose to direct harsh midday sun or ovens, as excessive heat volatilizes organic nitrogen."
        ]
    },
    {
        "step": 8,
        "title": "Waterproof Packing & Dispatch",
        "icon": "🏷️",
        "points": [
            "Pack into a sealed, heavy-gauge polythene bag.",
            "Affix label: Farmer Name, Field/Khasra ID, GPS coordinates, Date, and Previous/Proposed Crops.",
            "Hand over or courier to nearest certified Soil Testing Lab (STL) within 48 to 72 hours."
        ]
    }
]


# =====================================================================
# 2. REGION-BASED & CROPPING-SYSTEM DEPTH GUIDANCE
# =====================================================================

REGIONAL_DEPTH_PROFILES = {
    "Indo-Gangetic Alluvial Plains (Punjab, Haryana, UP, Bihar, WB)": {
        "depth_range": "0 – 15 cm (0 – 6 inches)",
        "category": "Standard / Topsoil Focus",
        "soil_types": ["Alluvial Loam", "Silty Clay Loam", "Sandy Loam"],
        "why_top_or_deep": (
            "Topsoil sampling (0-15 cm) is sufficient for intensive paddy-wheat-maize rotations because the fertile "
            "plow layer contains 85%+ of root-active mineralized nitrogen and phosphorus. "
            "However, if high tubewell irrigation has caused suspected sub-surface hardpan or sodicity, an additional deeper sample "
            "at 15-30 cm is advised to check electrical conductivity (EC) and sodium adsorption ratio (SAR)."
        ),
        "crops": ["Rice / Paddy", "Wheat", "Maize", "Mustard", "Sugarcane"],
        "recommended_tools": "Standard tube auger or spade",
        "specific_precautions": "Take sample when soil moisture is at field capacity (neither waterlogged nor bone dry)."
    },
    "Deccan Plateau & Central Vertisols (Maharashtra, MP, Gujarat, North Karnataka)": {
        "depth_range": "0 – 20 cm for field crops; 0 – 30 cm & 30 – 60 cm for Cotton/Perennials",
        "category": "Medium to Deep Profiling",
        "soil_types": ["Deep Black Soils (Vertisols)", "Black Cotton Soils", "Medium Black"],
        "why_top_or_deep": (
            "Deep black soils exhibit high swell-shrink montmorillonite clay. Surface cracking occurs in dry periods, "
            "which causes surface soil to fall into deep cracks. Furthermore, deep taproot crops like Cotton, Pigeon Pea (Tur), "
            "and Soybean draw moisture and potassium from 30-60 cm depths. Subsoil testing reveals calcium carbonate (kankar) nodules "
            "and subsoil salinity that restrict root elongation."
        ),
        "crops": ["Cotton", "Soybean", "Pigeon Pea (Arhar)", "Sorghum (Jowar)", "Chickpea"],
        "recommended_tools": "Heavy screw auger or post-hole auger (soil gets very hard when dry)",
        "specific_precautions": "Avoid sampling immediately after heavy rains when black soils become impassably sticky."
    },
    "Semi-Arid & Arid Sandy Plains (Rajasthan, South Haryana, North Gujarat)": {
        "depth_range": "0 – 20 cm (Topsoil) AND 20 – 40 cm (Sub-surface)",
        "category": "Dual-Depth Essential",
        "soil_types": ["Aridisols", "Desert Sandy Soils", "Calcareous Loams"],
        "why_top_or_deep": (
            "Because sandy soils have very low cation exchange capacity (CEC) and rapid water percolation, mobile nutrients "
            "like Nitrate (NO3-) and Sulfate (SO4--) rapidly leach past the top 10 cm. "
            "Deep sampling (down to 40 cm) is essential to detect sub-surface leaching, hard calcic pans, and salinity horizons."
        ),
        "crops": ["Pearl Millet (Bajra)", "Mothbeans", "Cluster Beans (Guar)", "Sesame", "Mustard"],
        "recommended_tools": "Core sampler or open-face bucket auger",
        "specific_precautions": "Mix quickly to avoid loose dry sand blowing away in high desert winds."
    },
    "Southern Peninsular Laterite & Red Soils (Karnataka, Kerala, Tamil Nadu, Andhra, Odisha)": {
        "depth_range": "0 – 15 cm for Field Crops; 0 – 30 cm & 30 – 60 cm for Plantation/Horticulture",
        "category": "Layered Profile (Topsoil + Subsoil)",
        "soil_types": ["Red Sandy Loam (Alfisols)", "Laterite Soils (Oxisols/Ultisols)"],
        "why_top_or_deep": (
            "Laterite and red soils suffer from heavy leaching and severe phosphorus fixation by aluminum and iron oxides. "
            "Topsoil (0-15 cm) reflects current organic matter and active acidity (pH), while subsoil (30-60 cm) reveals "
            "subsoil acidity and aluminum toxicity that stun coffee, pepper, coconut, and fruit trees."
        ),
        "crops": ["Coffee", "Tea", "Rubber", "Coconut", "Arecanut", "Maize", "Ragi (Finger Millet)"],
        "recommended_tools": "Stainless steel auger",
        "specific_precautions": "Lime requirement testing is almost always required due to inherent soil acidity (pH < 5.5)."
    },
    "Himalayan Hill & Mountain Valleys (Himachal, J&K, Uttarakhand, North-East)": {
        "depth_range": "0 – 15 cm for Terraced Crops; 0 – 30 cm & 30 – 90 cm for Apple/Fruit Orchards",
        "category": "Deep Horizon Profiling for Orchards",
        "soil_types": ["Brown Forest Soils", "Podzolic Soils", "Hill Terraced Loams"],
        "why_top_or_deep": (
            "For apple, walnut, and stone-fruit orchards, tree roots tap nutrients from deep soil horizons (up to 90 cm). "
            "Three-tier sampling (0-30 cm, 30-60 cm, and 60-90 cm) along the drip line of the tree canopy gives accurate "
            "micronutrient (Boron, Zinc, Calcium) status to prevent physiological disorders like fruit bitter pit."
        ),
        "crops": ["Apple", "Walnut", "Peach", "Potato", "Off-season Vegetables", "Tea"],
        "recommended_tools": "Orchard auger or step soil sampler",
        "specific_precautions": "Sample strictly under the canopy tree drip-line, never directly beside the main tree trunk."
    },
    "Coastal Saline & Mangrove Delta Ecosystems (Sundarbans, Coastal Odisha, Coastal AP/TN)": {
        "depth_range": "0 – 15 cm AND 15 – 45 cm",
        "category": "Salinity Stratification Profiling",
        "soil_types": ["Saline Alluvium", "Coastal Sandy Alluvials", "Acid Sulfate Soils"],
        "why_top_or_deep": (
            "Capillary upward movement of saltwater in hot months deposits thick white salt crusts on the top layer, "
            "whereas monsoon leaching drives salts downwards. Comparing 0-15 cm vs 15-45 cm indicates whether salinity "
            "is surface-driven or water-table driven, which is critical for choosing gypsum dosing vs drainage trenching."
        ),
        "crops": ["Saline-Tolerant Rice (Pokkali/CSR)", "Coconut", "Cashew", "Pulses"],
        "recommended_tools": "Mud auger or core sampler",
        "specific_precautions": "Record Electrical Conductivity (EC) and exchangeable sodium percentage (ESP)."
    },
    "Western Ghats & Malnad Plantation Belt (Uttara Kannada, Shivamogga, Chikmagalur, Kodagu, Wayanad, Nilgiris)": {
        "depth_range": "0 – 22 cm for Coffee/Spices; 0 – 30 cm & 30 – 60 cm for Arecanut/Estates",
        "category": "Acidic Plantation Layered Profiling",
        "soil_types": ["Forest Loams", "Humic Lateritic Soils", "Deep Red Mountain Loams"],
        "why_top_or_deep": (
            "Intense southwest monsoon rainfall (2,000–4,000 mm) washes basic cations (Calcium, Magnesium, Potassium) "
            "out of the topsoil while accumulating organic leaf litter near the surface. Testing both topsoil (0-22 cm) "
            "and subsoil (30-60 cm) is vital for accurate agricultural lime dosing and checking aluminum toxicity in feeder root zones."
        ),
        "crops": ["Coffee (Arabica & Robusta)", "Black Pepper", "Cardamom", "Arecanut", "Ginger"],
        "recommended_tools": "Stainless steel soil auger or core tube",
        "specific_precautions": "Clear thick shade-tree leaf mulch before augering, and sample away from recently limed drip basins."
    },
    "Konkan & Malabar Humid Coastal Plains (Coastal Karnataka, Kerala, Goa, Konkan MH)": {
        "depth_range": "0 – 15 cm for Paddy; 0 – 30 cm & 30 – 60 cm for Coconut/Mango/Cashew",
        "category": "High-Rainfall Coastal Laterite Profiling",
        "soil_types": ["Coastal Laterites", "Sandy Coastal Alluvium", "Kharland Soils"],
        "why_top_or_deep": (
            "High humidity and heavy monsoons cause rapid leaching of potassium, boron, and magnesium from porous coastal "
            "laterites and sandy soils. Deep profiling around palm basins (1.5–2 m from trunk) captures nutrient depletion "
            "in active perennial root zones and identifies seasonal acidity or tidal salinity intrusion."
        ),
        "crops": ["Coconut", "Alphonso Mango", "Cashew", "Kharif Paddy", "Banana", "Arecanut"],
        "recommended_tools": "Stainless steel tube auger or spade",
        "specific_precautions": "Sample post-monsoon (October–December) before basal organic/lime application; avoid waterlogged trenches."
    },
    "Cauvery & Krishna–Godavari River Deltas (Tamil Nadu, Andhra Pradesh, Telangana)": {
        "depth_range": "0 – 15 cm for Rice/Pulses; 0 – 30 cm for Banana/Sugarcane/Turmeric",
        "category": "Intensive Deltaic Alluvial Profiling",
        "soil_types": ["Deltaic Alluvial Clay", "Silty Clay Loam", "Riverine Loams"],
        "why_top_or_deep": (
            "Double and triple cropping under canal irrigation rapidly mines soil potassium, zinc, and sulfur from the "
            "puddled plow layer (0-15 cm). In heavy deltaic clays used for banana and sugarcane, 15-30 cm testing also "
            "diagnoses compaction pans and poor drainage that reduce fertilizer use efficiency."
        ),
        "crops": ["Rice / Paddy", "Banana", "Sugarcane", "Turmeric", "Blackgram", "Cotton"],
        "recommended_tools": "Tube auger or stainless steel khurpi/spade",
        "specific_precautions": "Allow puddled paddy fields to drain to moist workable condition before sampling; test Zinc and Boron."
    },
    "North-Eastern Humid Hills & Brahmaputra Valley (Assam, Meghalaya, Sikkim, Tripura, Manipur)": {
        "depth_range": "0 – 15 cm for Valley Crops; 0 – 25 cm & 25 – 50 cm for Tea & Orchards",
        "category": "Strongly Acidic & Organic-Rich Profiling",
        "soil_types": ["Acidic Alluvial Valley Soils", "Red Loamy Hill Soils", "High-Humus Forest Soils"],
        "why_top_or_deep": (
            "High rainfall and hill topography create strongly acidic soils (pH 4.2–5.5) rich in organic carbon yet low "
            "in plant-available phosphorus and boron. Testing both surface and sub-surface horizons ensures tea bushes "
            "maintain optimal acidity (pH 4.5–5.5) while annual crops receive balanced lime and rock phosphate."
        ),
        "crops": ["Tea", "Rice", "Ginger", "Turmeric", "Pineapple", "Orange", "Large Cardamom"],
        "recommended_tools": "Stainless steel screw auger or core sampler",
        "specific_precautions": "Sample upper, mid, and lower terrace slopes separately—never mix hilltop soil with valley-floor soil."
    },
    "Eastern Plateau & Chhotanagpur Red-Yellow Soils (Jharkhand, Chhattisgarh, Eastern MP, Western Odisha)": {
        "depth_range": "0 – 15 cm (Uplands & Medium Lands); 0 – 25 cm for Pulses/Oilseeds",
        "category": "Undulating Toposequence Profiling",
        "soil_types": ["Red & Yellow Soils (Alfisols)", "Gravelly Upland Loams", "Lowland Clay Loams"],
        "why_top_or_deep": (
            "Eastern plateau farmlands follow a sharp upland-midland-lowland gradient: uplands are shallow, acidic, and "
            "low in organic matter, whereas lowlands accumulate clay and moisture. Sampling each elevation band separately "
            "prevents averaging errors and accurately pinpoints phosphorus, sulfur, and boron deficiencies."
        ),
        "crops": ["Rainfed Rice", "Pigeon Pea (Arhar)", "Chickpea", "Groundnut", "Maize", "Niger / Oilseeds"],
        "recommended_tools": "Heavy core auger or pick-spade (for gravelly uplands)",
        "specific_precautions": "Discard stones and gravel larger than 2 mm during quartering, and keep upland vs lowland samples separate."
    },
    "Central Highlands, Malwa & Bundelkhand Plateau (Western MP, Southern UP, Eastern Rajasthan)": {
        "depth_range": "0 – 20 cm for Rainfed Crops; 20 – 40 cm for Deep Moisture & Subsoil Check",
        "category": "Medium Black & Mixed Red-Black Profiling",
        "soil_types": ["Medium Black Soils", "Mixed Red & Black Soils", "Alluvial Ravine Loams"],
        "why_top_or_deep": (
            "Malwa and Bundelkhand soils combine clay-rich moisture retention with widespread sulfur, zinc, and phosphorus "
            "deficiencies under soybean-wheat and pulse rotations. Testing 0-20 cm captures the active root zone, while "
            "20-40 cm sampling detects calcareous hard layers and subsoil moisture reserves critical for rabi crops."
        ),
        "crops": ["Soybean", "Wheat", "Chickpea (Gram)", "Lentil", "Mustard", "Sesame"],
        "recommended_tools": "Screw auger or sturdy tube auger",
        "specific_precautions": "Sample before pre-monsoon tillage and avoid mixing shallow red rocky patches with deep black pockets."
    }
}

# =====================================================================
# 2B. STATE -> DISTRICT -> AGRO-ECOLOGICAL REGION MAPPING
# =====================================================================

_R_IGP = "Indo-Gangetic Alluvial Plains (Punjab, Haryana, UP, Bihar, WB)"
_R_DECCAN = "Deccan Plateau & Central Vertisols (Maharashtra, MP, Gujarat, North Karnataka)"
_R_ARID = "Semi-Arid & Arid Sandy Plains (Rajasthan, South Haryana, North Gujarat)"
_R_SOUTH_RED = "Southern Peninsular Laterite & Red Soils (Karnataka, Kerala, Tamil Nadu, Andhra, Odisha)"
_R_HIMALAYA = "Himalayan Hill & Mountain Valleys (Himachal, J&K, Uttarakhand, North-East)"
_R_COAST_SALINE = "Coastal Saline & Mangrove Delta Ecosystems (Sundarbans, Coastal Odisha, Coastal AP/TN)"
_R_WG_MALNAD = "Western Ghats & Malnad Plantation Belt (Uttara Kannada, Shivamogga, Chikmagalur, Kodagu, Wayanad, Nilgiris)"
_R_KONKAN_MALABAR = "Konkan & Malabar Humid Coastal Plains (Coastal Karnataka, Kerala, Goa, Konkan MH)"
_R_DELTAS = "Cauvery & Krishna–Godavari River Deltas (Tamil Nadu, Andhra Pradesh, Telangana)"
_R_NE_HILLS = "North-Eastern Humid Hills & Brahmaputra Valley (Assam, Meghalaya, Sikkim, Tripura, Manipur)"
_R_EAST_PLATEAU = "Eastern Plateau & Chhotanagpur Red-Yellow Soils (Jharkhand, Chhattisgarh, Eastern MP, Western Odisha)"
_R_CENTRAL_MALWA = "Central Highlands, Malwa & Bundelkhand Plateau (Western MP, Southern UP, Eastern Rajasthan)"

STATE_DISTRICT_REGION_MAP: Dict[str, Dict[str, str]] = {
    "Karnataka": {
        # Western Ghats & Malnad Belt
        "Uttara Kannada": _R_WG_MALNAD,
        "Shivamogga": _R_WG_MALNAD,
        "Chikkamagaluru": _R_WG_MALNAD,
        "Kodagu": _R_WG_MALNAD,
        "Hassan": _R_WG_MALNAD,
        # Coastal Karnataka (Konkan / Karavali)
        "Dakshina Kannada": _R_KONKAN_MALABAR,
        "Udupi": _R_KONKAN_MALABAR,
        # North Karnataka (Deccan Vertisols / Black Cotton Soils)
        "Belagavi": _R_DECCAN,
        "Dharwad": _R_DECCAN,
        "Gadag": _R_DECCAN,
        "Haveri": _R_DECCAN,
        "Vijayapura": _R_DECCAN,
        "Bagalkot": _R_DECCAN,
        "Kalaburagi": _R_DECCAN,
        "Bidar": _R_DECCAN,
        "Raichur": _R_DECCAN,
        "Koppal": _R_DECCAN,
        "Yadgir": _R_DECCAN,
        "Ballari": _R_DECCAN,
        "Vijayanagara": _R_DECCAN,
        # Southern Maidan (Red & Laterite Soils)
        "Bengaluru Urban": _R_SOUTH_RED,
        "Bengaluru Rural": _R_SOUTH_RED,
        "Mysuru": _R_SOUTH_RED,
        "Mandya": _R_SOUTH_RED,
        "Tumakuru": _R_SOUTH_RED,
        "Kolar": _R_SOUTH_RED,
        "Chikkaballapur": _R_SOUTH_RED,
        "Ramanagara": _R_SOUTH_RED,
        "Chitradurga": _R_SOUTH_RED,
        "Davanagere": _R_SOUTH_RED,
        "Chamarajanagar": _R_SOUTH_RED,
    },
    "Andhra Pradesh": {
        "East Godavari": _R_DELTAS,
        "West Godavari": _R_DELTAS,
        "Krishna": _R_DELTAS,
        "Guntur": _R_DELTAS,
        "Prakasam": _R_COAST_SALINE,
        "Nellore": _R_COAST_SALINE,
        "Visakhapatnam": _R_COAST_SALINE,
        "Anantapur": _R_SOUTH_RED,
        "Chittoor": _R_SOUTH_RED,
        "Kurnool": _R_DECCAN,
        "Kadapa": _R_SOUTH_RED,
    },
    "Assam": {
        "Dibrugarh": _R_NE_HILLS,
        "Jorhat": _R_NE_HILLS,
        "Kamrup": _R_NE_HILLS,
        "Nagaon": _R_NE_HILLS,
        "Sonitpur": _R_NE_HILLS,
        "Cachar": _R_NE_HILLS,
    },
    "Bihar": {
        "Patna": _R_IGP,
        "Muzaffarpur": _R_IGP,
        "Bhagalpur": _R_IGP,
        "Gaya": _R_IGP,
        "Purnia": _R_IGP,
        "Darbhanga": _R_IGP,
    },
    "Chhattisgarh": {
        "Raipur": _R_EAST_PLATEAU,
        "Bilaspur": _R_EAST_PLATEAU,
        "Durg": _R_EAST_PLATEAU,
        "Bastar": _R_EAST_PLATEAU,
        "Surguja": _R_EAST_PLATEAU,
    },
    "Goa": {
        "North Goa": _R_KONKAN_MALABAR,
        "South Goa": _R_KONKAN_MALABAR,
    },
    "Gujarat": {
        "Anand": _R_DECCAN,
        "Rajkot": _R_DECCAN,
        "Surat": _R_DECCAN,
        "Vadodara": _R_DECCAN,
        "Junagadh": _R_DECCAN,
        "Banaskantha": _R_ARID,
        "Kutch": _R_ARID,
        "Mehsana": _R_ARID,
    },
    "Haryana": {
        "Karnal": _R_IGP,
        "Kurukshetra": _R_IGP,
        "Ambala": _R_IGP,
        "Rohtak": _R_IGP,
        "Hisar": _R_ARID,
        "Sirsa": _R_ARID,
        "Bhiwani": _R_ARID,
    },
    "Himachal Pradesh": {
        "Shimla": _R_HIMALAYA,
        "Kullu": _R_HIMALAYA,
        "Kangra": _R_HIMALAYA,
        "Mandi": _R_HIMALAYA,
        "Solan": _R_HIMALAYA,
        "Kinnaur": _R_HIMALAYA,
    },
    "Jharkhand": {
        "Ranchi": _R_EAST_PLATEAU,
        "Hazaribagh": _R_EAST_PLATEAU,
        "Dhanbad": _R_EAST_PLATEAU,
        "East Singhbhum": _R_EAST_PLATEAU,
        "Dumka": _R_EAST_PLATEAU,
    },
    "Kerala": {
        "Wayanad": _R_WG_MALNAD,
        "Idukki": _R_WG_MALNAD,
        "Kasaragod": _R_KONKAN_MALABAR,
        "Kannur": _R_KONKAN_MALABAR,
        "Kozhikode": _R_KONKAN_MALABAR,
        "Thrissur": _R_KONKAN_MALABAR,
        "Ernakulam": _R_KONKAN_MALABAR,
        "Kottayam": _R_KONKAN_MALABAR,
        "Alappuzha": _R_COAST_SALINE,
        "Palakkad": _R_SOUTH_RED,
        "Thiruvananthapuram": _R_KONKAN_MALABAR,
    },
    "Madhya Pradesh": {
        "Indore": _R_CENTRAL_MALWA,
        "Ujjain": _R_CENTRAL_MALWA,
        "Bhopal": _R_CENTRAL_MALWA,
        "Sagar": _R_CENTRAL_MALWA,
        "Gwalior": _R_CENTRAL_MALWA,
        "Jabalpur": _R_DECCAN,
        "Nagpur Border / Chhindwara": _R_DECCAN,
        "Rewa": _R_EAST_PLATEAU,
    },
    "Maharashtra": {
        "Pune": _R_DECCAN,
        "Nashik": _R_DECCAN,
        "Nagpur": _R_DECCAN,
        "Kolhapur": _R_DECCAN,
        "Satara": _R_DECCAN,
        "Sangli": _R_DECCAN,
        "Solapur": _R_DECCAN,
        "Chhatrapati Sambhajinagar (Aurangabad)": _R_DECCAN,
        "Amravati": _R_DECCAN,
        "Jalgaon": _R_DECCAN,
        "Ratnagiri": _R_KONKAN_MALABAR,
        "Sindhudurg": _R_KONKAN_MALABAR,
        "Raigad": _R_KONKAN_MALABAR,
    },
    "Odisha": {
        "Cuttack": _R_COAST_SALINE,
        "Puri": _R_COAST_SALINE,
        "Balasore": _R_COAST_SALINE,
        "Ganjam": _R_SOUTH_RED,
        "Sambalpur": _R_EAST_PLATEAU,
        "Koraput": _R_EAST_PLATEAU,
        "Mayurbhanj": _R_EAST_PLATEAU,
    },
    "Punjab": {
        "Ludhiana": _R_IGP,
        "Amritsar": _R_IGP,
        "Jalandhar": _R_IGP,
        "Patiala": _R_IGP,
        "Sangrur": _R_IGP,
        "Bathinda": _R_IGP,
        "Ferozepur": _R_IGP,
    },
    "Rajasthan": {
        "Jaipur": _R_ARID,
        "Jodhpur": _R_ARID,
        "Bikaner": _R_ARID,
        "Jaisalmer": _R_ARID,
        "Barmer": _R_ARID,
        "Sri Ganganagar": _R_ARID,
        "Kota": _R_CENTRAL_MALWA,
        "Udaipur": _R_CENTRAL_MALWA,
        "Alwar": _R_ARID,
    },
    "Tamil Nadu": {
        "Nilgiris": _R_WG_MALNAD,
        "Thanjavur": _R_DELTAS,
        "Tiruvarur": _R_DELTAS,
        "Nagapattinam": _R_COAST_SALINE,
        "Tiruchirappalli": _R_DELTAS,
        "Coimbatore": _R_SOUTH_RED,
        "Erode": _R_SOUTH_RED,
        "Salem": _R_SOUTH_RED,
        "Madurai": _R_SOUTH_RED,
        "Vellore": _R_SOUTH_RED,
        "Tirunelveli": _R_SOUTH_RED,
        "Kanyakumari": _R_KONKAN_MALABAR,
    },
    "Telangana": {
        "Hyderabad / Rangareddy": _R_SOUTH_RED,
        "Warangal": _R_DELTAS,
        "Karimnagar": _R_DELTAS,
        "Nizamabad": _R_DECCAN,
        "Khammam": _R_DELTAS,
        "Adilabad": _R_DECCAN,
        "Nalgonda": _R_SOUTH_RED,
    },
    "Uttar Pradesh": {
        "Lucknow": _R_IGP,
        "Meerut": _R_IGP,
        "Varanasi": _R_IGP,
        "Prayagraj": _R_IGP,
        "Kanpur": _R_IGP,
        "Agra": _R_IGP,
        "Gorakhpur": _R_IGP,
        "Jhansi": _R_CENTRAL_MALWA,
        "Banda": _R_CENTRAL_MALWA,
    },
    "Uttarakhand": {
        "Dehradun": _R_HIMALAYA,
        "Nainital": _R_HIMALAYA,
        "Almora": _R_HIMALAYA,
        "Pauri Garhwal": _R_HIMALAYA,
        "Udham Singh Nagar": _R_IGP,
    },
    "West Bengal": {
        "Nadia": _R_IGP,
        "Purba Bardhaman": _R_IGP,
        "Hooghly": _R_IGP,
        "Murshidabad": _R_IGP,
        "South 24 Parganas (Sundarbans)": _R_COAST_SALINE,
        "Darjeeling": _R_HIMALAYA,
        "Jalpaiguri": _R_NE_HILLS,
    },
}


def get_region_for_district(state: str, district: str) -> str:
    """Return the mapped ICAR Agro-Ecological Region for a given State & District."""
    if not state or not district:
        return "Not Specified"
    return STATE_DISTRICT_REGION_MAP.get(state, {}).get(district, "Not Specified")

# General Soil Depths by Crop Type
CROP_TYPE_DEPTH_RULES = [
    {
        "crop_group": "Shallow Rooted Cereals & Millets (Rice, Wheat, Finger Millet, Barley)",
        "depth": "0 – 15 cm (0 – 6 inches)",
        "focus": "Topsoil layer holds 80%+ of active feeding root volume."
    },
    {
        "crop_group": "Medium Rooted Crops & Pulses (Chickpea, Groundnut, Soybean, Maize)",
        "depth": "0 – 20 cm (0 – 8 inches)",
        "focus": "Plough layer plus root nodulation zone for rhizobium activity."
    },
    {
        "crop_group": "Deep Rooted Field Crops (Cotton, Sugarcane, Pigeon Pea, Sunflowers)",
        "depth": "0 – 30 cm (0 – 12 inches)",
        "focus": "Taproots penetrate deep for subsoil moisture and nutrients."
    },
    {
        "crop_group": "Perennial Fruit Trees & Plantation (Mango, Apple, Citrus, Coconut, Coffee)",
        "depth": "0 – 30 cm, 30 – 60 cm, and 60 – 90 cm (Tiered Depth)",
        "focus": "Collected at 3 distinct depth strata beneath the outer canopy drip line."
    },
    {
        "crop_group": "Grassland, Pasture & Zero-Till Fields",
        "depth": "0 – 10 cm (0 – 4 inches)",
        "focus": "Dense sod and no-till stratification keep organic matter strictly on top."
    }
]


# =====================================================================
# 3. COMPREHENSIVE SOIL TESTING LAB (STL) DATABASE & GEOLOCATION
# =====================================================================

# Curated reference database of Indian Soil Testing Laboratories (STLs, KVKs, ICAR Institutes)
SOIL_TEST_LABS: List[Dict[str, Any]] = [
    # Punjab / North
    {
        "id": "STL-PB-01",
        "name": "PAU Central Soil & Water Testing Laboratory",
        "state": "Punjab",
        "district": "Ludhiana",
        "address": "Department of Soil Science, Punjab Agricultural University, Ludhiana, Punjab 141004",
        "pincode": "141004",
        "lat": 30.9010,
        "lon": 75.8105,
        "phone": "+91-161-2401960",
        "email": "soilscience@pau.edu",
        "type": "State Agricultural University (SAU) Central Lab",
        "services": ["NPK & pH", "Micronutrients (Zn, Fe, Cu, Mn, B)", "Water Salinity (EC/SAR)", "Organic Carbon"],
        "timing": "09:00 AM - 05:00 PM (Mon-Fri)"
    },
    {
        "id": "STL-PB-02",
        "name": "District Soil Testing Laboratory (KVK Bathinda)",
        "state": "Punjab",
        "district": "Bathinda",
        "address": "Krishi Vigyan Kendra, Dabwali Road, Bathinda, Punjab 151001",
        "pincode": "151001",
        "lat": 30.2110,
        "lon": 74.9455,
        "phone": "+91-164-2212159",
        "email": "kvkbathinda@pau.edu",
        "type": "ICAR - Krishi Vigyan Kendra (KVK)",
        "services": ["Standard NPK", "Soil Health Card issuance", "Gypsum Requirement"],
        "timing": "09:30 AM - 04:30 PM (Mon-Sat)"
    },
    # Haryana / Delhi
    {
        "id": "STL-DL-01",
        "name": "ICAR-IARI Soil & Plant Analysis Laboratory (Pusa)",
        "state": "Delhi",
        "district": "New Delhi",
        "address": "Division of Soil Science and Agricultural Chemistry, ICAR-IARI, Pusa, New Delhi 110012",
        "pincode": "110012",
        "lat": 28.6369,
        "lon": 77.1574,
        "phone": "+91-11-25841494",
        "email": "head_ssac@iari.res.in",
        "type": "Apex National ICAR Research Institute",
        "services": ["Comprehensive Macro & Micro", "Heavy Metal Screening", "Soil Biological Activity", "SHC"],
        "timing": "09:30 AM - 05:30 PM (Mon-Fri)"
    },
    {
        "id": "STL-HR-01",
        "name": "CCS HAU Regional Soil Testing Laboratory",
        "state": "Haryana",
        "district": "Hisar",
        "address": "Chaudhary Charan Singh Haryana Agricultural University, Hisar, Haryana 125004",
        "pincode": "125004",
        "lat": 29.1492,
        "lon": 75.7066,
        "phone": "+91-1662-284305",
        "email": "soils@hau.ac.in",
        "type": "State Agricultural University (SAU)",
        "services": ["NPK", "Zinc/Boron Testing", "Salinity & Alkalinity Analysis"],
        "timing": "09:00 AM - 05:00 PM"
    },
    # Maharashtra / Central
    {
        "id": "STL-MH-01",
        "name": "MPKV District Soil Testing Lab & Agriculture College",
        "state": "Maharashtra",
        "district": "Pune",
        "address": "College of Agriculture Pune, Shivajinagar, Pune, Maharashtra 411005",
        "pincode": "411005",
        "lat": 18.5314,
        "lon": 73.8446,
        "phone": "+91-20-25537033",
        "email": "soil_pune@mpkv.ac.in",
        "type": "Agricultural College & Government STL",
        "services": ["Black Soil Profiling", "Fertilizer Recommendation", "EC, pH, Organic Carbon, NPK"],
        "timing": "10:00 AM - 05:30 PM (Mon-Sat)"
    },
    {
        "id": "STL-MH-02",
        "name": "ICAR-Central Institute for Cotton Research (CICR) STL",
        "state": "Maharashtra",
        "district": "Nagpur",
        "address": "Post Bag No. 2, Shankarnagar PO, Wardha Road, Nagpur, Maharashtra 440010",
        "pincode": "440010",
        "lat": 21.0425,
        "lon": 79.0560,
        "phone": "+91-7103-275536",
        "email": "cicrnagpur@gmail.com",
        "type": "National Research Institute",
        "services": ["Vertisol Soil Health", "Micronutrients", "Deep Soil Profile Testing"],
        "timing": "09:30 AM - 05:00 PM"
    },
    # Karnataka / South
    {
        "id": "STL-KA-01",
        "name": "UAS Bangalore Central Soil Testing Laboratory (GKVK)",
        "state": "Karnataka",
        "district": "Bangalore Urban",
        "address": "Gandhi Krishi Vigyana Kendra (GKVK), Bellary Road, Bengaluru, Karnataka 560065",
        "pincode": "560065",
        "lat": 13.0768,
        "lon": 77.5753,
        "phone": "+91-80-23330153",
        "email": "soiltesting@uasbangalore.edu.in",
        "type": "University Central Lab",
        "services": ["Complete Soil Health Card", "Red Soil Micronutrient Profiling", "Irrigation Water Suitability"],
        "timing": "09:00 AM - 04:30 PM"
    },
    {
        "id": "STL-KA-02",
        "name": "KVK Mudigere & Regional Agricultural Research Station (RARS)",
        "state": "Karnataka",
        "district": "Chikmagalur",
        "address": "Keladi Shivappa Nayaka UAHSE, Mudigere, Chikmagalur, Karnataka 577132",
        "pincode": "577132",
        "lat": 13.1360,
        "lon": 75.6420,
        "phone": "+91-8263-220247",
        "email": "kvkmudigere@uahs.edu.in",
        "type": "Horticultural & Plantation STL",
        "services": ["Laterite Soil Acidity & Liming Requirement", "Organic Carbon", "Coffee & Spices Nutrition"],
        "timing": "09:30 AM - 05:00 PM"
    },
    # Tamil Nadu
    {
        "id": "STL-TN-01",
        "name": "TNAU Soil Testing & Plant Nutrition Laboratory",
        "state": "Tamil Nadu",
        "district": "Coimbatore",
        "address": "Department of Soil Science and Ag Chemistry, TNAU, Coimbatore, Tamil Nadu 641003",
        "pincode": "641003",
        "lat": 11.0124,
        "lon": 76.9356,
        "phone": "+91-422-6611235",
        "email": "soils@tnau.ac.in",
        "type": "State University STL",
        "services": ["Full 12 Parameter SHC", "Micronutrients", "Fertilizer Prescriptions by STCR Model"],
        "timing": "09:00 AM - 05:00 PM"
    },
    # Rajasthan / West
    {
        "id": "STL-RJ-01",
        "name": "SKNAU District Soil Testing Lab / KVK Durgapura",
        "state": "Rajasthan",
        "district": "Jaipur",
        "address": "Agricultural Research Station, Durgapura, Jaipur, Rajasthan 302018",
        "pincode": "302018",
        "lat": 26.8488,
        "lon": 75.7873,
        "phone": "+91-141-2550229",
        "email": "arsdurgapura@sknau.ac.in",
        "type": "State Agricultural Research Station",
        "services": ["Arid Soil Salinity", "Boron/Zinc", "Gypsum Requirement for Calcareous Soils"],
        "timing": "09:30 AM - 05:00 PM"
    },
    # Uttar Pradesh
    {
        "id": "STL-UP-01",
        "name": "District Soil Testing Laboratory Lucknow",
        "state": "Uttar Pradesh",
        "district": "Lucknow",
        "address": "State Agriculture Department Complex, Aliganj, Lucknow, UP 226024",
        "pincode": "226024",
        "lat": 26.8920,
        "lon": 80.9420,
        "phone": "+91-522-2326744",
        "email": "stllucknow@up.gov.in",
        "type": "Government District Soil Testing Laboratory",
        "services": ["Alluvial Soil NPK", "Zinc & Iron Deficiency", "Soil Health Card"],
        "timing": "10:00 AM - 05:00 PM"
    },
    # West Bengal
    {
        "id": "STL-WB-01",
        "name": "BCKV Central Soil Testing Laboratory",
        "state": "West Bengal",
        "district": "Nadia",
        "address": "Bidhan Chandra Krishi Viswavidyalaya, Mohanpur, Nadia, West Bengal 741252",
        "pincode": "741252",
        "lat": 22.9430,
        "lon": 88.5280,
        "phone": "+91-3473-222269",
        "email": "soilscience@bckv.edu.in",
        "type": "Agricultural University Lab",
        "services": ["Delta Alluvial Soil Testing", "Arsenic & Heavy Metal Detection", "NPK"],
        "timing": "10:00 AM - 05:00 PM"
    },
    # Gujarat
    {
        "id": "STL-GJ-01",
        "name": "Anand Agricultural University (AAU) Soil Testing Lab",
        "state": "Gujarat",
        "district": "Anand",
        "address": "B.A. College of Agriculture, AAU Campus, Anand, Gujarat 388110",
        "pincode": "388110",
        "lat": 22.5450,
        "lon": 72.9810,
        "phone": "+91-2692-261310",
        "email": "soil@aau.in",
        "type": "State University STL",
        "services": ["NPK & Micronutrients", "Saline Soil Profiling", "Fertigation Advisory"],
        "timing": "09:00 AM - 05:00 PM"
    },
    # Kerala
    {
        "id": "STL-KL-01",
        "name": "KAU Central Soil & Plant Health Clinic",
        "state": "Kerala",
        "district": "Thrissur",
        "address": "Kerala Agricultural University Main Campus, Vellanikkara, Thrissur, Kerala 680656",
        "pincode": "680656",
        "lat": 10.5510,
        "lon": 76.2840,
        "phone": "+91-487-2438555",
        "email": "soilclinic@kau.in",
        "type": "State University Specialist Clinic",
        "services": ["Acid Soil Remediation", "Liming Prescriptions", "Spices & Rubber Soil Analysis"],
        "timing": "09:30 AM - 04:30 PM"
    }
]


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance in kilometers between two points on the earth."""
    R = 6371.0 # Earth's radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)


def find_nearest_soil_labs(user_lat: Optional[float] = None,
                           user_lon: Optional[float] = None,
                           filter_state: Optional[str] = None,
                           filter_query: Optional[str] = None,
                           limit: int = 5) -> List[Dict[str, Any]]:
    """
    Search and rank nearest soil test labs based on coordinates, state, or search text.
    """
    results = []
    for lab in SOIL_TEST_LABS:
        lab_copy = dict(lab)
        
        # State match filter if supplied
        if filter_state and filter_state != "All States / Nationwide":
            if lab_copy["state"].lower() != filter_state.lower():
                continue
                
        # Text query filter if supplied
        if filter_query:
            q = filter_query.lower()
            haystack = f"{lab_copy['name']} {lab_copy['district']} {lab_copy['state']} {lab_copy['address']} {lab_copy['pincode']}".lower()
            if q not in haystack:
                continue

        # Distance calculation
        if user_lat is not None and user_lon is not None:
            dist = haversine_distance_km(user_lat, user_lon, lab_copy["lat"], lab_copy["lon"])
            lab_copy["distance_km"] = dist
        else:
            lab_copy["distance_km"] = None
            
        results.append(lab_copy)

    # Sort results
    if user_lat is not None and user_lon is not None:
        results.sort(key=lambda x: x["distance_km"])
    else:
        results.sort(key=lambda x: (x["state"], x["district"]))

    return results[:limit]
