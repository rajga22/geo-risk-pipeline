"""
Fetches zip-code level demographic and regulatory data from the Census Bureau API.
Used to enrich location entities with population density and median income.
"""

import requests
import logging

CENSUS_URL = "https://api.census.gov/data/2020/acs/acs5"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mapping zip code to state FIPS is non-trivial; we use a simplified approach
# via the Census geocoder to resolve coordinates -> FIPS -> ACS data.
GEOCODER_URL = "https://geocoding.geo.census.gov/geocoder/geographies/coordinates"


def coords_to_fips(lat: float, lon: float) -> dict:
    params = {
        "x": lon, "y": lat,
        "benchmark": "Public_AR_Current",
        "vintage": "Current_Current",
        "format": "json",
    }
    resp = requests.get(GEOCODER_URL, params=params, timeout=10)
    resp.raise_for_status()
    result = resp.json()["result"]["geographies"]
    county = result.get("Counties", [{}])[0]
    tract = result.get("Census Tracts", [{}])[0]
    return {
        "state_fips": county.get("STATE", ""),
        "county_fips": county.get("COUNTY", ""),
        "tract": tract.get("TRACT", ""),
    }


def fetch_demographics(lat: float, lon: float) -> dict:
    logger.info(f"Fetching demographics for ({lat}, {lon})")
    try:
        fips = coords_to_fips(lat, lon)
        state = fips["state_fips"]
        county = fips["county_fips"]
        tract = fips["tract"]

        params = {
            "get": "B01003_001E,B19013_001E,B25010_001E",  # population, median income, avg HH size
            "for": f"tract:{tract}",
            "in": f"state:{state} county:{county}",
        }
        resp = requests.get(CENSUS_URL, params=params, timeout=10)
        resp.raise_for_status()
        headers, values = resp.json()
        data = dict(zip(headers, values))

        return {
            "lat": lat,
            "lon": lon,
            "population": int(data.get("B01003_001E", 0)),
            "median_income": int(data.get("B19013_001E", 0)),
            "avg_household_size": float(data.get("B25010_001E", 0)),
            "state_fips": state,
            "county_fips": county,
        }

    except Exception as e:
        logger.warning(f"Demographics fetch failed for ({lat}, {lon}): {e}")
        return {
            "lat": lat, "lon": lon,
            "population": 0, "median_income": 0,
            "avg_household_size": 0.0,
            "state_fips": "", "county_fips": "",
        }
