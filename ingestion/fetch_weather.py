"""
Fetches weather risk data from NOAA public API for a given lat/lon.
Returns storm frequency, wind speed, and precipitation averages.
"""

import requests
import logging

NOAA_BASE = "https://api.weather.gov"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_grid_point(lat: float, lon: float) -> dict:
    url = f"{NOAA_BASE}/points/{lat},{lon}"
    resp = requests.get(url, timeout=10, headers={"User-Agent": "geo-risk-pipeline"})
    resp.raise_for_status()
    return resp.json()["properties"]


def get_forecast(grid_url: str) -> list[dict]:
    resp = requests.get(grid_url, timeout=10, headers={"User-Agent": "geo-risk-pipeline"})
    resp.raise_for_status()
    return resp.json()["properties"]["periods"]


def fetch_weather_risk(lat: float, lon: float) -> dict:
    logger.info(f"Fetching weather data for ({lat}, {lon})")
    try:
        props = get_grid_point(lat, lon)
        forecast = get_forecast(props["forecast"])

        wind_speeds = []
        precip_flags = 0

        for period in forecast[:14]:
            detail = period.get("detailedForecast", "").lower()
            wind = period.get("windSpeed", "0 mph").split()[0]
            try:
                wind_speeds.append(int(wind))
            except ValueError:
                pass
            if any(w in detail for w in ["rain", "snow", "storm", "thunder", "shower"]):
                precip_flags += 1

        avg_wind = sum(wind_speeds) / len(wind_speeds) if wind_speeds else 0
        precip_ratio = precip_flags / 14

        return {
            "lat": lat,
            "lon": lon,
            "avg_wind_mph": round(avg_wind, 2),
            "precip_probability": round(precip_ratio, 2),
            "forecast_office": props.get("cwa", "UNKNOWN"),
            "grid_id": props.get("gridId", ""),
        }

    except Exception as e:
        logger.warning(f"Weather fetch failed for ({lat}, {lon}): {e}")
        return {
            "lat": lat,
            "lon": lon,
            "avg_wind_mph": 0.0,
            "precip_probability": 0.0,
            "forecast_office": "UNAVAILABLE",
            "grid_id": "",
        }
