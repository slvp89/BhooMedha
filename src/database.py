"""
SQLite Database Module for Recommendation History and User Queries
Provides persistent storage, querying, and exporting of past soil tests and recommendations.
"""

import os
import sqlite3
from datetime import datetime
import pandas as pd

class HistoryDatabase:
    def __init__(self, db_path=None):
        if db_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(base_dir, "data", "recommendations_history.db")
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                sample_id TEXT,
                nitrogen REAL,
                phosphorus REAL,
                potassium REAL,
                ph REAL,
                organic_carbon REAL,
                temperature REAL,
                humidity REAL,
                rainfall REAL,
                is_anomalous INTEGER,
                anomaly_score REAL,
                recommended_crop TEXT,
                crop_confidence REAL,
                recommended_fertilizer TEXT,
                fertilizer_dosage_kg REAL,
                allocation_strategy TEXT,
                cost_estimate_inr REAL,
                carbon_emission_kg REAL,
                notes TEXT
            )
        """)
        conn.commit()
        conn.close()

    def insert_record(self, data: dict) -> int:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO recommendations (
                timestamp, sample_id, nitrogen, phosphorus, potassium, ph, organic_carbon,
                temperature, humidity, rainfall, is_anomalous, anomaly_score,
                recommended_crop, crop_confidence, recommended_fertilizer, fertilizer_dosage_kg,
                allocation_strategy, cost_estimate_inr, carbon_emission_kg, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            now_str,
            data.get("sample_id", f"SAMPLE-{int(datetime.now().timestamp())}"),
            float(data.get("N", 0)),
            float(data.get("P", 0)),
            float(data.get("K", 0)),
            float(data.get("pH", 7.0)),
            float(data.get("organic_carbon", 0.5)),
            float(data.get("temperature", 25.0)),
            float(data.get("humidity", 60.0)),
            float(data.get("rainfall", 100.0)),
            1 if data.get("is_anomalous", False) else 0,
            float(data.get("anomaly_score", 0.0)),
            data.get("recommended_crop", ""),
            float(data.get("crop_confidence", 0.0)),
            data.get("recommended_fertilizer", ""),
            float(data.get("fertilizer_dosage_kg", 0.0)),
            data.get("allocation_strategy", "Default"),
            float(data.get("cost_estimate_inr", 0.0)),
            float(data.get("carbon_emission_kg", 0.0)),
            data.get("notes", "")
        ))
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return record_id

    def get_all_records(self) -> pd.DataFrame:
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query("SELECT * FROM recommendations ORDER BY id DESC", conn)
        conn.close()
        return df

    def clear_records(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM recommendations")
        conn.commit()
        conn.close()

