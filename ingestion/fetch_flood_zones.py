"""
Fetches FEMA flood zone data for a given lat/lon using the FEMA NFHL public API.
Flood zone codes: A/AE = high risk, X = minimal risk, etc.
"""

import requests
import logging

FEMA_URL = (
    "https://hazards.fema.gov/gis/nfhl/rest/services/public/NFHL/MapServer/28/query"
)

FLOOD_ZONE_RISK = {
    "A": 90, "AE": 90, "AH": 85, "AO": 85, "AR": 80,
    "A99": 75, "V": 95, "VE": 95,
    "B": 30, "C": 10, "X": 10,
    "D": 50,
}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def fetch_flood_zone(lat: float, lon: float) -> dict:
    logger.info(f"Fetching flood zone for ({lat}, {lon})")
    params = {
        "geometry": f"{lon},{lat}",
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "FLD_ZONE,ZONE_SUBTY,DFIRM_ID",
        "returnGeometry": "false",
        "f": "json",
    }
    try:
        resp = requests.get(FEMA_URL, params=params, timeout=10)
        resp.raise_for_status()
        features = resp.json().get("features", [])

        if not features:
            return {"lat": lat, "lon": lon, "flood_zone": "X", "flood_risk_score": 10}

        zone = features[0]["attributes"].get("FLD_ZONE", "X")
        risk = FLOOD_ZONE_RISK.get(zone, 50)

        return {
            "lat": lat,
            "lon": lon,
            "flood_zone": zone,
            "flood_risk_score": risk,
            "dfirm_id": features[0]["attributes"].get("DFIRM_ID", ""),
        }

    except Exception as e:
        logger.warning(f"Flood zone fetch failed for ({lat}, {lon}): {e}")
        return {"lat": lat, "lon": lon, "flood_zone": "UNKNOWN", "flood_risk_score": 50}
