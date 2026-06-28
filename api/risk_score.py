"""
Composite risk scoring logic.
Combines flood zone risk, weather risk, and demographic exposure
into a single 0-100 score with a risk tier label.
"""

WEIGHTS = {
    "flood": 0.50,
    "weather": 0.35,
    "demographics": 0.15,
}

TIER_THRESHOLDS = {
    "CRITICAL": 75,
    "HIGH": 55,
    "MODERATE": 35,
    "LOW": 0,
}


def compute_weather_score(weather: dict) -> float:
    wind_score = min(weather.get("avg_wind_mph", 0) / 80 * 100, 100)
    precip_score = weather.get("precip_probability", 0) * 100
    return round(wind_score * 0.5 + precip_score * 0.5, 2)


def compute_demographic_exposure(demographics: dict) -> float:
    # Higher population density and lower income = higher exposure risk
    pop = min(demographics.get("population", 0) / 50000 * 100, 100)
    income = demographics.get("median_income", 50000)
    income_risk = max(0, (1 - income / 150000) * 100)
    return round(pop * 0.4 + income_risk * 0.6, 2)


def compute_composite_score(flood: dict, weather: dict, demographics: dict) -> dict:
    flood_score = float(flood.get("flood_risk_score", 50))
    weather_score = compute_weather_score(weather)
    demo_score = compute_demographic_exposure(demographics)

    composite = (
        flood_score * WEIGHTS["flood"]
        + weather_score * WEIGHTS["weather"]
        + demo_score * WEIGHTS["demographics"]
    )
    composite = round(min(composite, 100), 2)

    tier = "LOW"
    for label, threshold in TIER_THRESHOLDS.items():
        if composite >= threshold:
            tier = label
            break

    return {
        "flood_score": flood_score,
        "weather_score": weather_score,
        "demographic_score": demo_score,
        "composite_score": composite,
        "risk_tier": tier,
        "weights_used": WEIGHTS,
    }
