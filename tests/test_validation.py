"""
Tests for data validation logic.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from validation.validator import (
    validate_coordinates,
    validate_weather_record,
    validate_flood_record,
    validate_demographics_record,
    run_all_validations,
)


def test_valid_coordinates():
    result = validate_coordinates(41.76, -72.68)
    assert result.passed


def test_invalid_latitude():
    result = validate_coordinates(95.0, -72.68)
    assert not result.passed
    assert any("Latitude" in e for e in result.errors)


def test_invalid_longitude():
    result = validate_coordinates(41.76, 200.0)
    assert not result.passed
    assert any("Longitude" in e for e in result.errors)


def test_outside_us_warns():
    result = validate_coordinates(51.5, -0.12)  # London
    assert result.passed
    assert len(result.warnings) > 0


def test_valid_weather_record():
    record = {"lat": 41.76, "lon": -72.68, "avg_wind_mph": 12.5, "precip_probability": 0.3, "forecast_office": "BOX"}
    result = validate_weather_record(record)
    assert result.passed


def test_invalid_precip_probability():
    record = {"lat": 41.76, "lon": -72.68, "avg_wind_mph": 12.5, "precip_probability": 1.5}
    result = validate_weather_record(record)
    assert not result.passed


def test_negative_wind_fails():
    record = {"lat": 41.76, "lon": -72.68, "avg_wind_mph": -5, "precip_probability": 0.2}
    result = validate_weather_record(record)
    assert not result.passed


def test_valid_flood_record():
    record = {"lat": 41.76, "lon": -72.68, "flood_zone": "X", "flood_risk_score": 10}
    result = validate_flood_record(record)
    assert result.passed


def test_flood_risk_score_out_of_range():
    record = {"lat": 41.76, "lon": -72.68, "flood_zone": "AE", "flood_risk_score": 120}
    result = validate_flood_record(record)
    assert not result.passed


def test_missing_required_field():
    record = {"lat": 41.76, "lon": -72.68, "flood_zone": "AE"}
    result = validate_flood_record(record)
    assert not result.passed
    assert any("flood_risk_score" in e for e in result.errors)


def test_run_all_validations_passes():
    weather = {"lat": 41.76, "lon": -72.68, "avg_wind_mph": 10, "precip_probability": 0.2, "forecast_office": "BOX"}
    flood = {"lat": 41.76, "lon": -72.68, "flood_zone": "X", "flood_risk_score": 10}
    demographics = {"lat": 41.76, "lon": -72.68, "population": 50000, "median_income": 65000, "avg_household_size": 2.5}
    result = run_all_validations(41.76, -72.68, weather, flood, demographics)
    assert result["overall_passed"]
