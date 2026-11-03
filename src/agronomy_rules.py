"""
Agronomic Rules Engine:
1. Natural vs Chemical Fertilizer Allocation (Integrated Nutrient Management - INM)
2. Cost Calculation & Economic Comparison (₹ / acre)
3. Carbon Footprint & Environmental Impact Assessment (kg CO2e / acre)
4. SDG Alignment Mapping (SDG 2: Zero Hunger, SDG 12: Responsible Consumption, SDG 15: Life on Land)
"""

import json
import os

class AgronomyRulesEngine:
    def __init__(self, data_dir=None):
        if data_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            data_dir = os.path.join(base_dir, "data")
            
        benchmarks_path = os.path.join(data_dir, "agronomy_benchmarks.json")
        with open(benchmarks_path, "r") as f:
            benchmarks = json.load(f)
            self.chemical_db = benchmarks["chemical_fertilizers"]
            self.organic_db = benchmarks["organic_fertilizers"]

    def allocate_fertilizer(self, 
                            fert_type: str, 
                            total_chemical_kg: float, 
                            organic_percentage: float = 50.0,
                            organic_source: str = "Vermicompost") -> dict:
        """
        Calculates balanced allocation between natural organic amendments and supplementary chemical fertilizer.
        organic_percentage: 0 to 100% (e.g. 50% for Integrated Nutrient Management)
        """
        chem_info = self.chemical_db.get(fert_type, {"N": 20.0, "P": 20.0, "K": 20.0, "price_per_kg": 26.0, "carbon_factor": 2.8})
        org_info = self.organic_db.get(organic_source, self.organic_db["Vermicompost"])
        
        # 1. Chemical Only Scenario (Baseline)
        cost_chem_only = total_chemical_kg * chem_info["price_per_kg"]
        carbon_chem_only = total_chemical_kg * chem_info["carbon_factor"]
        
        # 2. Integrated Allocation Scenario
        org_ratio = organic_percentage / 100.0
        chem_ratio = 1.0 - org_ratio
        
        # Reduced chemical dose
        supplementary_chem_kg = round(total_chemical_kg * chem_ratio, 1)
        chem_portion_cost = supplementary_chem_kg * chem_info["price_per_kg"]
        chem_portion_carbon = supplementary_chem_kg * chem_info["carbon_factor"]
        
        # Nitrogen equivalent mapping to calculate organic amendment quantity
        # 1 kg of chemical fertilizer supplies chem_info['N'] % nitrogen
        # We replace org_ratio portion of that nutrient load
        target_n_to_replace = (total_chemical_kg * org_ratio) * (chem_info["N"] / 100.0)
        # If chemical has no N (e.g., MOP or SSP), use P or K or fixed dosage ratio
        if target_n_to_replace <= 0.0:
            target_metric = (total_chemical_kg * org_ratio) * ((chem_info["P"] + chem_info["K"]) / 100.0)
            org_metric = (org_info["P"] + org_info["K"]) / 100.0
            organic_kg_needed = target_metric / max(0.01, org_metric)
        else:
            organic_kg_needed = target_n_to_replace / max(0.005, (org_info["N"] / 100.0))
            
        # Realistic agronomic clamping:
        # FYM is applied in bulk (500 - 4000 kg/acre), Vermicompost (200 - 1500 kg/acre), Neem cake (50 - 300 kg/acre)
        if organic_source == "Farmyard Manure (FYM)":
            organic_kg_needed = max(300.0 * org_ratio, min(3500.0, organic_kg_needed))
        elif organic_source == "Vermicompost":
            organic_kg_needed = max(100.0 * org_ratio, min(1200.0, organic_kg_needed))
        elif organic_source == "Neem Cake":
            organic_kg_needed = max(30.0 * org_ratio, min(350.0, organic_kg_needed))
            
        organic_kg_needed = round(organic_kg_needed, 1)
        org_portion_cost = organic_kg_needed * org_info["price_per_kg"]
        org_portion_carbon = organic_kg_needed * org_info["carbon_factor"]
        
        # Net for integrated plan
        total_integrated_cost = round(chem_portion_cost + org_portion_cost, 2)
        total_integrated_carbon = round(chem_portion_carbon + org_portion_carbon, 2)
        
        # Carbon savings
        carbon_saved_kg = max(0.0, round(carbon_chem_only - total_integrated_carbon, 2))
        carbon_reduction_pct = round((carbon_saved_kg / max(0.1, carbon_chem_only)) * 100, 1)
        
        # Organic Carbon Soil Addition estimate
        # FYM contains ~15% organic C, Vermicompost ~18%, Neem Cake ~25%
        oc_multiplier = 0.18 if "Vermicompost" in organic_source else (0.15 if "FYM" in organic_source else 0.25)
        added_soil_carbon_kg = round(organic_kg_needed * oc_multiplier, 1)
        
        return {
            "strategy": f"{int(organic_percentage)}% Organic ({organic_source}) + {int(100 - organic_percentage)}% Chemical ({fert_type})",
            "organic_percentage": organic_percentage,
            "organic_source": organic_source,
            "chemical_type": fert_type,
            "baseline_chemical_kg": total_chemical_kg,
            "allocated_chemical_kg": supplementary_chem_kg,
            "allocated_organic_kg": organic_kg_needed,
            "economic_analysis": {
                "chemical_baseline_cost_inr": round(cost_chem_only, 2),
                "integrated_chemical_cost_inr": round(chem_portion_cost, 2),
                "integrated_organic_cost_inr": round(org_portion_cost, 2),
                "total_integrated_cost_inr": total_integrated_cost,
                "cost_difference_inr": round(total_integrated_cost - cost_chem_only, 2)
            },
            "environmental_analysis": {
                "chemical_baseline_carbon_kg_co2e": round(carbon_chem_only, 2),
                "integrated_carbon_kg_co2e": total_integrated_carbon,
                "carbon_saved_kg_co2e": carbon_saved_kg,
                "carbon_reduction_percentage": carbon_reduction_pct,
                "soil_carbon_enriched_kg": added_soil_carbon_kg
            },
            "sdg_impact": {
                "sdg_2": "Promotes balanced soil fertilization to enhance stable agricultural yields without land degradation.",
                "sdg_12": f"Reduces synthetic chemical fertilizer footprint by {carbon_reduction_pct}% through resource-efficient organic inputs.",
                "sdg_15": f"Sequesters approx {added_soil_carbon_kg} kg of organic matter into the soil profile, restoring microbial biodiversity."
            }
        }

