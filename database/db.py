"""
Database connection and helper functions.
Uses SQLite locally — schema mirrors AWS RDS PostgreSQL production structure.
"""

import sqlite3
import json
import os

DB_PATH = os.environ.get("DB_PATH", "geo_risk.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path) as f:
        schema = f.read()
    with get_connection() as conn:
        conn.executescript(schema)


def upsert_location(lat: float, lon: float) -> int:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO locations (lat, lon) VALUES (?, ?)", (lat, lon)
        )
        row = conn.execute(
            "SELECT id FROM locations WHERE lat=? AND lon=?", (lat, lon)
        ).fetchone()
        return row["id"]


def insert_weather(location_id: int, data: dict):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO weather_data (location_id, avg_wind_mph, precip_probability, forecast_office)
               VALUES (?, ?, ?, ?)""",
            (location_id, data["avg_wind_mph"], data["precip_probability"], data.get("forecast_office", "")),
        )


def insert_flood(location_id: int, data: dict):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO flood_data (location_id, flood_zone, flood_risk_score, dfirm_id)
               VALUES (?, ?, ?, ?)""",
            (location_id, data["flood_zone"], data["flood_risk_score"], data.get("dfirm_id", "")),
        )


def insert_demographics(location_id: int, data: dict):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO demographic_data (location_id, population, median_income, avg_household_size, state_fips, county_fips)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (location_id, data["population"], data["median_income"],
             data["avg_household_size"], data["state_fips"], data["county_fips"]),
        )


def insert_risk_score(location_id: int, flood_score: float, weather_score: float, composite: float, tier: str):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO risk_scores (location_id, flood_score, weather_score, composite_score, risk_tier)
               VALUES (?, ?, ?, ?, ?)""",
            (location_id, flood_score, weather_score, composite, tier),
        )


def insert_validation_log(location_id: int, result: dict):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO validation_log (location_id, overall_passed, total_errors, total_warnings, details)
               VALUES (?, ?, ?, ?, ?)""",
            (location_id, result["overall_passed"], result["total_errors"],
             result["total_warnings"], json.dumps(result)),
        )


def get_latest_risk_score(lat: float, lon: float) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            """SELECT r.*, l.lat, l.lon
               FROM risk_scores r
               JOIN locations l ON r.location_id = l.id
               WHERE l.lat=? AND l.lon=?
               ORDER BY r.scored_at DESC LIMIT 1""",
            (lat, lon),
        ).fetchone()
        return dict(row) if row else None
