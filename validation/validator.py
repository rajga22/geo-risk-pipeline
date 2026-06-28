"""
Automated data validation and consistency checks for ingested location records.
Mirrors production-grade validation logic used in mobile data pipelines.
"""

import logging
from dataclasses import dataclass, field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    passed: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings,
        }


def validate_coordinates(lat: float, lon: float) -> ValidationResult:
    errors, warnings = [], []

    if not (-90 <= lat <= 90):
        errors.append(f"Latitude {lat} out of range [-90, 90]")
    if not (-180 <= lon <= 180):
        errors.append(f"Longitude {lon} out of range [-180, 180]")

    # Warn if outside continental US (common for insurance use cases)
    if not (24.5 <= lat <= 49.5) or not (-125 <= lon <= -66):
        warnings.append("Coordinates outside continental US — verify region applicability")

    return ValidationResult(passed=len(errors) == 0, errors=errors, warnings=warnings)


def validate_weather_record(record: dict) -> ValidationResult:
    errors, warnings = [], []
    required = ["lat", "lon", "avg_wind_mph", "precip_probability"]

    for key in required:
        if key not in record:
            errors.append(f"Missing required field: {key}")

    if "avg_wind_mph" in record:
        if record["avg_wind_mph"] < 0:
            errors.append("avg_wind_mph cannot be negative")
        if record["avg_wind_mph"] > 250:
            warnings.append(f"Unusually high wind speed: {record['avg_wind_mph']} mph")

    if "precip_probability" in record:
        if not (0 <= record["precip_probability"] <= 1):
            errors.append(f"precip_probability must be in [0, 1], got {record['precip_probability']}")

    if record.get("forecast_office") == "UNAVAILABLE":
        warnings.append("Weather data unavailable — using fallback values")

    return ValidationResult(passed=len(errors) == 0, errors=errors, warnings=warnings)


def validate_flood_record(record: dict) -> ValidationResult:
    errors, warnings = [], []
    required = ["lat", "lon", "flood_zone", "flood_risk_score"]
    valid_zones = {"A", "AE", "AH", "AO", "AR", "A99", "V", "VE", "B", "C", "X", "D", "UNKNOWN"}

    for key in required:
        if key not in record:
            errors.append(f"Missing required field: {key}")

    if "flood_zone" in record and record["flood_zone"] not in valid_zones:
        warnings.append(f"Unrecognized flood zone code: {record['flood_zone']}")

    if "flood_risk_score" in record:
        if not (0 <= record["flood_risk_score"] <= 100):
            errors.append(f"flood_risk_score must be in [0, 100], got {record['flood_risk_score']}")

    if record.get("flood_zone") == "UNKNOWN":
        warnings.append("Flood zone data unavailable — using default risk score")

    return ValidationResult(passed=len(errors) == 0, errors=errors, warnings=warnings)


def validate_demographics_record(record: dict) -> ValidationResult:
    errors, warnings = [], []
    required = ["lat", "lon", "population", "median_income"]

    for key in required:
        if key not in record:
            errors.append(f"Missing required field: {key}")

    if "population" in record and record["population"] < 0:
        errors.append("population cannot be negative")

    if "median_income" in record:
        if record["median_income"] < 0:
            errors.append("median_income cannot be negative")
        if record["median_income"] == 0:
            warnings.append("median_income is 0 — data may be missing or unavailable")

    return ValidationResult(passed=len(errors) == 0, errors=errors, warnings=warnings)


def run_all_validations(lat: float, lon: float, weather: dict, flood: dict, demographics: dict) -> dict:
    results = {
        "coordinates": validate_coordinates(lat, lon).to_dict(),
        "weather": validate_weather_record(weather).to_dict(),
        "flood": validate_flood_record(flood).to_dict(),
        "demographics": validate_demographics_record(demographics).to_dict(),
    }

    total_errors = sum(r["error_count"] for r in results.values())
    total_warnings = sum(r["warning_count"] for r in results.values())
    overall_pass = total_errors == 0

    if overall_pass:
        logger.info(f"Validation passed for ({lat}, {lon}) with {total_warnings} warning(s)")
    else:
        logger.error(f"Validation FAILED for ({lat}, {lon}): {total_errors} error(s)")

    return {
        "overall_passed": overall_pass,
        "total_errors": total_errors,
        "total_warnings": total_warnings,
        "checks": results,
    }
