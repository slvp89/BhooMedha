"""
Soil Test Report Parser (Extended Feature)
Extracts agronomic parameters (N, P, K, pH, Organic Carbon, Temperature, Humidity, Rainfall)
from uploaded soil test reports in PDF, text, or image formats.
"""

import io
import re
from typing import Dict, Any
from pypdf import PdfReader

# Regex patterns to extract agronomic soil readings from standard Indian/Global Soil Health Cards
REGEX_PATTERNS = {
    "N": [
        r"(?:available\s*nitrogen|nitrogen|available\s*n|\bn\b)(?:\s*\([a-z0-9]+\))?\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:kg\/ha|ppm|mg\/kg)?",
        r"n\s*value\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)"
    ],
    "P": [
        r"(?:available\s*phosphorus|phosphorus|available\s*p|p2o5|\bp\b)(?:\s*\([a-z0-9]+\))?\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:kg\/ha|ppm|mg\/kg)?",
        r"p\s*value\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)"
    ],
    "K": [
        r"(?:available\s*potassium|potassium|available\s*k|k2o|potash|\bk\b)(?:\s*\([a-z0-9]+\))?\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:kg\/ha|ppm|mg\/kg)?",
        r"k\s*value\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)"
    ],
    "pH": [
        r"(?:soil\s*reaction|soil\s*ph|ph\s*\(1:2\.5\)|ph\s*value|\bph\b)(?:\s*\([a-z0-9:.]+\))?\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)",
        r"reaction\s*\(ph\)\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)"
    ],
    "organic_carbon": [
        r"(?:organic\s*carbon|o\.?c\.?|soc)(?:\s*\([a-z0-9%]+\))?\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)\s*%?",
        r"carbon\s*\(%\)\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)"
    ],
    "temperature": [
        r"(?:ambient\s*temperature|temperature|temp|ambient\s*temp)\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:°?c|deg\s*c)?",
    ],
    "humidity": [
        r"(?:relative\s*humidity|humidity|rh)\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)\s*%?",
    ],
    "rainfall": [
        r"(?:annual\s*rainfall|rainfall|precipitation|annual\s*rain)\s*[:=\-–]?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:mm)?",
    ]
}

DEFAULT_CLIMATE_FALLBACKS = {
    "temperature": 26.0,
    "humidity": 65.0,
    "rainfall": 120.0
}

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extracts raw text stream from PDF file bytes."""
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        text = ""
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text += t + "\n"
        return text
    except Exception as e:
        return f"Error reading PDF: {str(e)}"

def parse_soil_report_text(raw_text: str) -> Dict[str, Any]:
    """
    Scans text for soil parameters using multi-tier regex matching.
    Returns extracted parameters, extraction confidence, and matched lines.
    """
    extracted_data = {}
    matched_logs = []
    
    text_lower = raw_text.lower()
    
    for param, patterns in REGEX_PATTERNS.items():
        found = False
        for pattern in patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                try:
                    val = float(match.group(1))
                    extracted_data[param] = val
                    matched_logs.append(f"{param}: {val} (matched: '{match.group(0).strip()}')")
                    found = True
                    break
                except (ValueError, IndexError):
                    pass
        if not found and param in DEFAULT_CLIMATE_FALLBACKS:
            extracted_data[param] = DEFAULT_CLIMATE_FALLBACKS[param]
            matched_logs.append(f"{param}: default climatic estimate {DEFAULT_CLIMATE_FALLBACKS[param]}")
            
    is_success = all(k in extracted_data for k in ["N", "P", "K", "pH"])
    
    if "organic_carbon" not in extracted_data:
        extracted_data["organic_carbon"] = 0.65
        matched_logs.append("organic_carbon: defaulted to regional average 0.65%")

    return {
        "success": is_success,
        "extracted_parameters": extracted_data,
        "matched_logs": matched_logs,
        "raw_text_length": len(raw_text),
        "raw_preview": raw_text[:400] + ("..." if len(raw_text) > 400 else "")
    }
