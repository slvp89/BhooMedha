"""
Data Generator for Intelligent Crop & Fertilizer Recommendation System
Generates scientifically accurate agronomic datasets for:
1. Multi-crop recommendation (22 crops, N, P, K, pH, organic_carbon, temperature, humidity, rainfall)
2. Fertilizer type classification & quantity regression
3. Agronomic benchmark lookup data
"""

import json
import os
import numpy as np
import pandas as pd

# 22 standard crops and their agronomic optimal conditions
# (N, P, K in kg/ha, pH, Organic Carbon %, Temp C, Humidity %, Rainfall mm)
CROP_AGRONOMIC_SPECS = {
    "rice": {
        "n_mean": 80, "n_std": 12, "p_mean": 48, "p_std": 8, "k_mean": 40, "k_std": 5,
        "ph_mean": 6.4, "ph_std": 0.4, "oc_mean": 0.85, "oc_std": 0.15,
        "temp_mean": 24, "temp_std": 2.5, "humidity_mean": 82, "humidity_std": 5, "rainfall_mean": 230, "rainfall_std": 30,
        "fert_preference": "Urea", "base_fert_rate": 95.0
    },
    "maize": {
        "n_mean": 78, "n_std": 12, "p_mean": 48, "p_std": 9, "k_mean": 20, "k_std": 4,
        "ph_mean": 6.3, "ph_std": 0.4, "oc_mean": 0.70, "oc_std": 0.12,
        "temp_mean": 22.5, "temp_std": 3.0, "humidity_mean": 65, "humidity_std": 8, "rainfall_mean": 85, "rainfall_std": 15,
        "fert_preference": "DAP", "base_fert_rate": 80.0
    },
    "chickpea": {
        "n_mean": 40, "n_std": 8, "p_mean": 68, "p_std": 7, "k_mean": 80, "k_std": 6,
        "ph_mean": 7.3, "ph_std": 0.4, "oc_mean": 0.60, "oc_std": 0.10,
        "temp_mean": 19, "temp_std": 2.0, "humidity_mean": 17, "humidity_std": 3, "rainfall_mean": 80, "rainfall_std": 10,
        "fert_preference": "SSP", "base_fert_rate": 45.0
    },
    "kidneybeans": {
        "n_mean": 21, "n_std": 6, "p_mean": 67, "p_std": 7, "k_mean": 20, "k_std": 4,
        "ph_mean": 5.7, "ph_std": 0.3, "oc_mean": 0.75, "oc_std": 0.12,
        "temp_mean": 20, "temp_std": 2.2, "humidity_mean": 21, "humidity_std": 3, "rainfall_mean": 105, "rainfall_std": 20,
        "fert_preference": "DAP", "base_fert_rate": 50.0
    },
    "pigeonpeas": {
        "n_mean": 21, "n_std": 5, "p_mean": 68, "p_std": 7, "k_mean": 20, "k_std": 4,
        "ph_mean": 5.8, "ph_std": 0.4, "oc_mean": 0.55, "oc_std": 0.10,
        "temp_mean": 28, "temp_std": 3.0, "humidity_mean": 48, "humidity_std": 8, "rainfall_mean": 150, "rainfall_std": 25,
        "fert_preference": "14-35-14", "base_fert_rate": 55.0
    },
    "mothbeans": {
        "n_mean": 21, "n_std": 5, "p_mean": 48, "p_std": 8, "k_mean": 20, "k_std": 4,
        "ph_mean": 6.8, "ph_std": 0.6, "oc_mean": 0.40, "oc_std": 0.08,
        "temp_mean": 28, "temp_std": 2.5, "humidity_mean": 53, "humidity_std": 7, "rainfall_mean": 52, "rainfall_std": 10,
        "fert_preference": "SSP", "base_fert_rate": 35.0
    },
    "mungbean": {
        "n_mean": 21, "n_std": 6, "p_mean": 47, "p_std": 8, "k_mean": 20, "k_std": 4,
        "ph_mean": 6.7, "ph_std": 0.3, "oc_mean": 0.50, "oc_std": 0.10,
        "temp_mean": 28.5, "temp_std": 2.0, "humidity_mean": 85, "humidity_std": 4, "rainfall_mean": 48, "rainfall_std": 8,
        "fert_preference": "SSP", "base_fert_rate": 40.0
    },
    "blackgram": {
        "n_mean": 40, "n_std": 6, "p_mean": 67, "p_std": 7, "k_mean": 19, "k_std": 3,
        "ph_mean": 7.1, "ph_std": 0.3, "oc_mean": 0.65, "oc_std": 0.12,
        "temp_mean": 30, "temp_std": 2.5, "humidity_mean": 65, "humidity_std": 4, "rainfall_mean": 68, "rainfall_std": 6,
        "fert_preference": "DAP", "base_fert_rate": 45.0
    },
    "lentil": {
        "n_mean": 19, "n_std": 5, "p_mean": 68, "p_std": 7, "k_mean": 19, "k_std": 3,
        "ph_mean": 6.9, "ph_std": 0.4, "oc_mean": 0.58, "oc_std": 0.09,
        "temp_mean": 22.5, "temp_std": 3.0, "humidity_mean": 65, "humidity_std": 5, "rainfall_mean": 45, "rainfall_std": 7,
        "fert_preference": "14-35-14", "base_fert_rate": 40.0
    },
    "pomegranate": {
        "n_mean": 20, "n_std": 5, "p_mean": 19, "p_std": 4, "k_mean": 40, "k_std": 4,
        "ph_mean": 6.4, "ph_std": 0.4, "oc_mean": 0.70, "oc_std": 0.12,
        "temp_mean": 22, "temp_std": 2.5, "humidity_mean": 90, "humidity_std": 3, "rainfall_mean": 107, "rainfall_std": 6,
        "fert_preference": "17-17-17", "base_fert_rate": 70.0
    },
    "banana": {
        "n_mean": 100, "n_std": 10, "p_mean": 82, "p_std": 7, "k_mean": 50, "k_std": 5,
        "ph_mean": 6.0, "ph_std": 0.3, "oc_mean": 1.10, "oc_std": 0.18,
        "temp_mean": 27, "temp_std": 1.8, "humidity_mean": 80, "humidity_std": 4, "rainfall_mean": 105, "rainfall_std": 12,
        "fert_preference": "10-26-26", "base_fert_rate": 130.0
    },
    "mango": {
        "n_mean": 20, "n_std": 5, "p_mean": 27, "p_std": 5, "k_mean": 30, "k_std": 5,
        "ph_mean": 5.7, "ph_std": 0.4, "oc_mean": 0.80, "oc_std": 0.15,
        "temp_mean": 31, "temp_std": 2.5, "humidity_mean": 50, "humidity_std": 4, "rainfall_mean": 95, "rainfall_std": 8,
        "fert_preference": "17-17-17", "base_fert_rate": 85.0
    },
    "grapes": {
        "n_mean": 23, "n_std": 5, "p_mean": 133, "p_std": 8, "k_mean": 200, "k_std": 6,
        "ph_mean": 6.0, "ph_std": 0.3, "oc_mean": 0.90, "oc_std": 0.14,
        "temp_mean": 24, "temp_std": 6.0, "humidity_mean": 82, "humidity_std": 3, "rainfall_mean": 70, "rainfall_std": 6,
        "fert_preference": "MOP", "base_fert_rate": 110.0
    },
    "watermelon": {
        "n_mean": 99, "n_std": 8, "p_mean": 17, "p_std": 3, "k_mean": 50, "k_std": 4,
        "ph_mean": 6.5, "ph_std": 0.3, "oc_mean": 0.55, "oc_std": 0.10,
        "temp_mean": 26, "temp_std": 1.5, "humidity_mean": 85, "humidity_std": 3, "rainfall_mean": 51, "rainfall_std": 6,
        "fert_preference": "Urea", "base_fert_rate": 75.0
    },
    "muskmelon": {
        "n_mean": 100, "n_std": 9, "p_mean": 18, "p_std": 3, "k_mean": 50, "k_std": 4,
        "ph_mean": 6.4, "ph_std": 0.3, "oc_mean": 0.52, "oc_std": 0.10,
        "temp_mean": 28.6, "temp_std": 1.2, "humidity_mean": 92, "humidity_std": 3, "rainfall_mean": 25, "rainfall_std": 3,
        "fert_preference": "Urea", "base_fert_rate": 70.0
    },
    "apple": {
        "n_mean": 21, "n_std": 5, "p_mean": 134, "p_std": 8, "k_mean": 199, "k_std": 6,
        "ph_mean": 5.9, "ph_std": 0.4, "oc_mean": 1.25, "oc_std": 0.20,
        "temp_mean": 22.6, "temp_std": 1.8, "humidity_mean": 92, "humidity_std": 3, "rainfall_mean": 113, "rainfall_std": 8,
        "fert_preference": "MOP", "base_fert_rate": 105.0
    },
    "orange": {
        "n_mean": 20, "n_std": 5, "p_mean": 17, "p_std": 3, "k_mean": 10, "k_std": 3,
        "ph_mean": 7.0, "ph_std": 0.5, "oc_mean": 0.70, "oc_std": 0.12,
        "temp_mean": 22.8, "temp_std": 6.0, "humidity_mean": 92, "humidity_std": 2, "rainfall_mean": 110, "rainfall_std": 6,
        "fert_preference": "17-17-17", "base_fert_rate": 80.0
    },
    "papaya": {
        "n_mean": 50, "n_std": 8, "p_mean": 59, "p_std": 7, "k_mean": 50, "k_std": 5,
        "ph_mean": 6.7, "ph_std": 0.2, "oc_mean": 0.85, "oc_std": 0.15,
        "temp_mean": 33.7, "temp_std": 4.0, "humidity_mean": 92, "humidity_std": 3, "rainfall_mean": 142, "rainfall_std": 40,
        "fert_preference": "20-20-0", "base_fert_rate": 90.0
    },
    "coconut": {
        "n_mean": 22, "n_std": 5, "p_mean": 17, "p_std": 3, "k_mean": 31, "k_std": 4,
        "ph_mean": 6.0, "ph_std": 0.3, "oc_mean": 0.95, "oc_std": 0.15,
        "temp_mean": 27.4, "temp_std": 1.5, "humidity_mean": 97, "humidity_std": 2, "rainfall_mean": 176, "rainfall_std": 35,
        "fert_preference": "10-26-26", "base_fert_rate": 115.0
    },
    "cotton": {
        "n_mean": 118, "n_std": 12, "p_mean": 46, "p_std": 7, "k_mean": 20, "k_std": 3,
        "ph_mean": 6.9, "ph_std": 0.5, "oc_mean": 0.60, "oc_std": 0.11,
        "temp_mean": 24, "temp_std": 2.0, "humidity_mean": 80, "humidity_std": 4, "rainfall_mean": 80, "rainfall_std": 12,
        "fert_preference": "Urea", "base_fert_rate": 90.0
    },
    "jute": {
        "n_mean": 78, "n_std": 10, "p_mean": 47, "p_std": 6, "k_mean": 40, "k_std": 5,
        "ph_mean": 6.7, "ph_std": 0.4, "oc_mean": 0.78, "oc_std": 0.14,
        "temp_mean": 25, "temp_std": 1.5, "humidity_mean": 80, "humidity_std": 5, "rainfall_mean": 175, "rainfall_std": 20,
        "fert_preference": "28-28-0", "base_fert_rate": 85.0
    },
    "coffee": {
        "n_mean": 101, "n_std": 10, "p_mean": 29, "p_std": 5, "k_mean": 30, "k_std": 4,
        "ph_mean": 6.8, "ph_std": 0.4, "oc_mean": 1.30, "oc_std": 0.22,
        "temp_mean": 25.5, "temp_std": 1.8, "humidity_mean": 58, "humidity_std": 4, "rainfall_mean": 158, "rainfall_std": 25,
        "fert_preference": "17-17-17", "base_fert_rate": 100.0
    }
}

FERTILIZER_DATABASE = {
    "Urea": {"N": 46.0, "P": 0.0, "K": 0.0, "price_per_kg": 6.0, "carbon_factor": 4.8},
    "DAP": {"N": 18.0, "P": 46.0, "K": 0.0, "price_per_kg": 27.0, "carbon_factor": 3.2},
    "14-35-14": {"N": 14.0, "P": 35.0, "K": 14.0, "price_per_kg": 29.0, "carbon_factor": 2.9},
    "28-28-0": {"N": 28.0, "P": 28.0, "K": 0.0, "price_per_kg": 26.0, "carbon_factor": 3.4},
    "17-17-17": {"N": 17.0, "P": 17.0, "K": 17.0, "price_per_kg": 28.0, "carbon_factor": 2.6},
    "20-20-0": {"N": 20.0, "P": 20.0, "K": 0.0, "price_per_kg": 25.0, "carbon_factor": 2.8},
    "10-26-26": {"N": 10.0, "P": 26.0, "K": 26.0, "price_per_kg": 30.0, "carbon_factor": 2.4},
    "MOP": {"N": 0.0, "P": 0.0, "K": 60.0, "price_per_kg": 34.0, "carbon_factor": 1.2},
    "SSP": {"N": 0.0, "P": 16.0, "K": 0.0, "price_per_kg": 12.0, "carbon_factor": 1.5},
    "Ammonium Sulphate": {"N": 20.6, "P": 0.0, "K": 0.0, "price_per_kg": 18.0, "carbon_factor": 3.6}
}

ORGANIC_FERTILIZERS = {
    "Farmyard Manure (FYM)": {"N": 0.5, "P": 0.25, "K": 0.5, "price_per_kg": 2.5, "carbon_factor": 0.12},
    "Vermicompost": {"N": 1.5, "P": 1.0, "K": 1.5, "price_per_kg": 8.0, "carbon_factor": 0.10},
    "Neem Cake": {"N": 5.0, "P": 1.0, "K": 1.4, "price_per_kg": 24.0, "carbon_factor": 0.25}
}

def generate_crop_dataset(samples_per_crop=120, seed=42):
    np.random.seed(seed)
    records = []
    
    for crop, spec in CROP_AGRONOMIC_SPECS.items():
        for _ in range(samples_per_crop):
            n = max(5, np.random.normal(spec["n_mean"], spec["n_std"]))
            p = max(5, np.random.normal(spec["p_mean"], spec["p_std"]))
            k = max(5, np.random.normal(spec["k_mean"], spec["k_std"]))
            ph = np.clip(np.random.normal(spec["ph_mean"], spec["ph_std"]), 4.0, 9.2)
            oc = np.clip(np.random.normal(spec["oc_mean"], spec["oc_std"]), 0.15, 2.5)
            temp = np.clip(np.random.normal(spec["temp_mean"], spec["temp_std"]), 8.0, 45.0)
            hum = np.clip(np.random.normal(spec["humidity_mean"], spec["humidity_std"]), 14.0, 99.0)
            rain = max(15.0, np.random.normal(spec["rainfall_mean"], spec["rainfall_std"]))
            
            records.append({
                "N": round(float(n), 1),
                "P": round(float(p), 1),
                "K": round(float(k), 1),
                "pH": round(float(ph), 2),
                "organic_carbon": round(float(oc), 2),
                "temperature": round(float(temp), 1),
                "humidity": round(float(hum), 1),
                "rainfall": round(float(rain), 1),
                "crop": crop
            })
            
    df = pd.DataFrame(records)
    # Shuffle
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return df

def generate_fertilizer_dataset(crop_df, seed=42):
    np.random.seed(seed)
    records = []
    
    for idx, row in crop_df.iterrows():
        crop = row["crop"]
        spec = CROP_AGRONOMIC_SPECS[crop]
        
        # Calculate nutrient deficit compared to crop benchmark
        n_def = spec["n_mean"] - row["N"]
        p_def = spec["p_mean"] - row["P"]
        k_def = spec["k_mean"] - row["K"]
        oc_def = spec["oc_mean"] - row["organic_carbon"]
        
        # Rule-based logic with realistic variation for fertilizer choice
        # If crop needs high P and soil is deficient in P -> DAP or 14-35-14
        # If crop needs high K and soil is deficient in K -> MOP or 10-26-26
        # If crop needs high N and soil is deficient in N -> Urea or Ammonium Sulphate
        # If balanced deficit -> 17-17-17 or 20-20-0
        
        if p_def > 25 and n_def > 15:
            fert = "DAP"
        elif k_def > 35:
            fert = "MOP" if k_def > 50 else "10-26-26"
        elif n_def > 30 and p_def <= 10:
            fert = "Urea" if row["pH"] <= 7.5 else "Ammonium Sulphate"
        elif p_def > 20 and k_def > 20:
            fert = "14-35-14"
        elif n_def > 20 and p_def > 20:
            fert = "28-28-0"
        elif n_def > 15 and p_def > 10:
            fert = "20-20-0"
        elif k_def > 15 and p_def > 15:
            fert = "10-26-26"
        else:
            fert = spec["fert_preference"]
            
        # Add realistic noise/substitution
        if np.random.rand() < 0.08:
            fert = np.random.choice(list(FERTILIZER_DATABASE.keys()))
            
        # Quantity calculation in kg/acre
        base = spec["base_fert_rate"]
        # Adjustment factors:
        # Deficit adds quantity, surplus reduces quantity
        adj_n = max(-20.0, min(35.0, n_def * 0.45))
        adj_p = max(-15.0, min(25.0, p_def * 0.35))
        adj_k = max(-15.0, min(25.0, k_def * 0.25))
        adj_oc = max(-10.0, min(15.0, (1.0 - row["organic_carbon"]) * 10))
        
        noise = np.random.normal(0, 3.5)
        fert_qty = base + adj_n + adj_p + adj_k + adj_oc + noise
        fert_qty = max(25.0, min(220.0, fert_qty))
        
        records.append({
            "N": row["N"],
            "P": row["P"],
            "K": row["K"],
            "pH": row["pH"],
            "organic_carbon": row["organic_carbon"],
            "temperature": row["temperature"],
            "humidity": row["humidity"],
            "rainfall": row["rainfall"],
            "crop": crop,
            "fertilizer": fert,
            "quantity_kg_per_acre": round(float(fert_qty), 1)
        })
        
    df = pd.DataFrame(records)
    return df

def generate_anomaly_evaluation_data():
    """Generates synthetic anomalous and normal test cases for verification."""
    normal_samples = [
        {"N": 80, "P": 45, "K": 40, "pH": 6.5, "organic_carbon": 0.8, "temperature": 25.0, "humidity": 80.0, "rainfall": 200.0, "is_anomaly": False, "reason": "Normal alluvial rice soil"},
        {"N": 40, "P": 70, "K": 80, "pH": 7.2, "organic_carbon": 0.6, "temperature": 19.5, "humidity": 18.0, "rainfall": 80.0, "is_anomaly": False, "reason": "Normal chickpea semiarid soil"},
        {"N": 115, "P": 45, "K": 20, "pH": 7.0, "organic_carbon": 0.65, "temperature": 24.0, "humidity": 78.0, "rainfall": 82.0, "is_anomaly": False, "reason": "Normal cotton vertisol soil"}
    ]
    
    anomalous_samples = [
        {"N": 950, "P": 45, "K": 40, "pH": 6.5, "organic_carbon": 0.8, "temperature": 25.0, "humidity": 80.0, "rainfall": 200.0, "is_anomaly": True, "reason": "Extreme Nitrogen spike (>900 kg/ha)"},
        {"N": 80, "P": 45, "K": 40, "pH": 1.2, "organic_carbon": 0.8, "temperature": 25.0, "humidity": 80.0, "rainfall": 200.0, "is_anomaly": True, "reason": "Biologically impossible agricultural soil pH (1.2)"},
        {"N": 80, "P": 45, "K": 40, "pH": 13.5, "organic_carbon": 0.8, "temperature": 25.0, "humidity": 80.0, "rainfall": 200.0, "is_anomaly": True, "reason": "Hyper-alkaline caustic soil pH (13.5)"},
        {"N": 80, "P": 45, "K": 40, "pH": 6.5, "organic_carbon": 14.5, "temperature": 25.0, "humidity": 80.0, "rainfall": 200.0, "is_anomaly": True, "reason": "Extreme organic carbon (>10%)"},
        {"N": 80, "P": 45, "K": 40, "pH": 6.5, "organic_carbon": 0.8, "temperature": 68.0, "humidity": 80.0, "rainfall": 200.0, "is_anomaly": True, "reason": "Lethal ambient temperature (68°C)"}
    ]
    return normal_samples, anomalous_samples

def save_benchmarks_and_datasets(base_dir):
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    
    print("Generating Crop Recommendation Dataset (2,640 samples across 22 crops)...")
    crop_df = generate_crop_dataset(samples_per_crop=120)
    crop_csv_path = os.path.join(data_dir, "crop_recommendation.csv")
    crop_df.to_csv(crop_csv_path, index=False)
    print(f"Saved: {crop_csv_path} with shape {crop_df.shape}")
    
    print("Generating Fertilizer Recommendation Dataset...")
    fert_df = generate_fertilizer_dataset(crop_df)
    fert_csv_path = os.path.join(data_dir, "fertilizer_data.csv")
    fert_df.to_csv(fert_csv_path, index=False)
    print(f"Saved: {fert_csv_path} with shape {fert_df.shape}")
    
    benchmarks = {
        "crop_specs": CROP_AGRONOMIC_SPECS,
        "chemical_fertilizers": FERTILIZER_DATABASE,
        "organic_fertilizers": ORGANIC_FERTILIZERS
    }
    benchmarks_path = os.path.join(data_dir, "agronomy_benchmarks.json")
    with open(benchmarks_path, "w") as f:
        json.dump(benchmarks, f, indent=2)
    print(f"Saved: {benchmarks_path}")

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    save_benchmarks_and_datasets(current_dir)

