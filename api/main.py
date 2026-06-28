"""
Geo Risk Pipeline — REST API
FastAPI app exposing location-based risk scoring endpoints.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, field_validator
import logging

from ingestion.fetch_weather import fetch_weather_risk
from ingestion.fetch_flood_zones import fetch_flood_zone
from ingestion.fetch_demographics import fetch_demographics
from validation.validator import run_all_validations
from api.risk_score import compute_composite_score
from database.db import (
    init_db, upsert_location, insert_weather, insert_flood,
    insert_demographics, insert_risk_score, insert_validation_log,
    get_latest_risk_score,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Geo Risk Pipeline API",
    description="Location-based risk scoring using FEMA flood zones, NOAA weather, and Census demographics.",
    version="1.0.0",
)


@app.on_event("startup")
def startup():
    init_db()
    logger.info("Database initialized")


class RiskResponse(BaseModel):
    lat: float
    lon: float
    flood_zone: str
    flood_score: float
    weather_score: float
    demographic_score: float
    composite_score: float
    risk_tier: str
    validation_passed: bool
    validation_warnings: int


@app.get("/health")
def health():
    return {"status": "ok", "service": "geo-risk-pipeline"}


@app.get("/risk", response_model=RiskResponse)
def get_risk_score(
    lat: float = Query(..., description="Latitude", ge=-90, le=90),
    lon: float = Query(..., description="Longitude", ge=-180, le=180),
    use_cache: bool = Query(True, description="Return cached score if available"),
):
    """
    Returns a composite geo-risk score for a given lat/lon.
    Pulls live data from NOAA, FEMA, and Census Bureau APIs,
    runs validation checks, and returns a 0–100 risk score with tier label.
    """
    if use_cache:
        cached = get_latest_risk_score(lat, lon)
        if cached:
            logger.info(f"Returning cached score for ({lat}, {lon})")
            return RiskResponse(
                lat=lat, lon=lon,
                flood_zone="CACHED",
                flood_score=cached["flood_score"],
                weather_score=cached["weather_score"],
                demographic_score=0,
                composite_score=cached["composite_score"],
                risk_tier=cached["risk_tier"],
                validation_passed=True,
                validation_warnings=0,
            )

    # Fetch all data sources
    weather = fetch_weather_risk(lat, lon)
    flood = fetch_flood_zone(lat, lon)
    demographics = fetch_demographics(lat, lon)

    # Validate all records
    validation = run_all_validations(lat, lon, weather, flood, demographics)
    if not validation["overall_passed"]:
        raise HTTPException(
            status_code=422,
            detail={"message": "Data validation failed", "errors": validation}
        )

    # Compute composite risk score
    scores = compute_composite_score(flood, weather, demographics)

    # Persist to database
    location_id = upsert_location(lat, lon)
    insert_weather(location_id, weather)
    insert_flood(location_id, flood)
    insert_demographics(location_id, demographics)
    insert_risk_score(
        location_id,
        scores["flood_score"],
        scores["weather_score"],
        scores["composite_score"],
        scores["risk_tier"],
    )
    insert_validation_log(location_id, validation)

    return RiskResponse(
        lat=lat,
        lon=lon,
        flood_zone=flood["flood_zone"],
        flood_score=scores["flood_score"],
        weather_score=scores["weather_score"],
        demographic_score=scores["demographic_score"],
        composite_score=scores["composite_score"],
        risk_tier=scores["risk_tier"],
        validation_passed=validation["overall_passed"],
        validation_warnings=validation["total_warnings"],
    )


@app.get("/risk/batch")
def get_batch_risk(
    locations: str = Query(..., description="Comma-separated lat:lon pairs, e.g. 41.76:-72.68,29.76:-95.36")
):
    """
    Returns risk scores for multiple locations in one call.
    Format: lat:lon,lat:lon,...
    """
    results = []
    for pair in locations.split(","):
        try:
            lat_str, lon_str = pair.strip().split(":")
            lat, lon = float(lat_str), float(lon_str)
            result = get_risk_score(lat=lat, lon=lon, use_cache=True)
            results.append(result)
        except Exception as e:
            results.append({"error": str(e), "input": pair})
    return {"count": len(results), "results": results}
