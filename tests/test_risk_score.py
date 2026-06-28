"""
Tests for composite risk scoring logic.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from api.risk_score import compute_composite_score, compute_weather_score, compute_demographic_exposure


def test_high_flood_zone_gives_high_score():
    flood = {"flood_zone": "AE", "flood_risk_score": 90}
    weather = {"avg_wind_mph": 5, "precip_probability": 0.1}
    demographics = {"population": 1000, "median_income": 80000}
    result = compute_composite_score(flood, weather, demographics)
    assert result["composite_score"] >= 40
    assert result["risk_tier"] in ("HIGH", "CRITICAL", "MODERATE")


def test_low_risk_zone():
    flood = {"flood_zone": "X", "flood_risk_score": 10}
    weather = {"avg_wind_mph": 5, "precip_probability": 0.1}
    demographics = {"population": 1000, "median_income": 80000}
    result = compute_composite_score(flood, weather, demographics)
    assert result["composite_score"] < 40
    assert result["risk_tier"] == "LOW"


def test_composite_score_in_range():
    flood = {"flood_zone": "V", "flood_risk_score": 95}
    weather = {"avg_wind_mph": 80, "precip_probability": 0.9}
    demographics = {"population": 50000, "median_income": 25000}
    result = compute_composite_score(flood, weather, demographics)
    assert 0 <= result["composite_score"] <= 100


def test_risk_tiers():
    tiers_seen = set()
    test_cases = [
        (10, 5, 0.05, 100000),
        (55, 20, 0.4, 60000),
        (80, 40, 0.7, 35000),
        (95, 80, 0.95, 20000),
    ]
    for flood_score, wind, precip, income in test_cases:
        flood = {"flood_risk_score": flood_score}
        weather = {"avg_wind_mph": wind, "precip_probability": precip}
        demographics = {"population": 10000, "median_income": income}
        result = compute_composite_score(flood, weather, demographics)
        tiers_seen.add(result["risk_tier"])

    assert len(tiers_seen) >= 2


def test_weather_score_capped_at_100():
    weather = {"avg_wind_mph": 500, "precip_probability": 1.0}
    score = compute_weather_score(weather)
    assert score <= 100
