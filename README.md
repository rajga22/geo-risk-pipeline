# Geo Risk Pipeline

A location-based risk scoring pipeline that ingests multi-source geospatial data, runs automated validation checks, and serves composite risk scores via a REST API — inspired by data engineering work at Munich Re.

## What It Does

Given a latitude and longitude, the pipeline:

1. **Ingests** live data from 3 public sources in parallel:
   - NOAA Weather API — wind speed, precipitation probability
   - FEMA National Flood Hazard Layer — flood zone classification
   - US Census Bureau ACS — population density, median income

2. **Validates** all records automatically — checking for missing fields, out-of-range values, schema consistency, and geographic applicability

3. **Scores** each location on a 0–100 composite risk scale with a tier label (LOW / MODERATE / HIGH / CRITICAL)

4. **Persists** results to a SQL database and returns them via a REST API with caching

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Service health check |
| `GET /risk?lat=&lon=` | Risk score for a single location |
| `GET /risk/batch?locations=lat:lon,lat:lon` | Risk scores for multiple locations |

### Example

```bash
curl "http://localhost:8000/risk?lat=29.76&lon=-95.36"
```

```json
{
  "lat": 29.76,
  "lon": -95.36,
  "flood_zone": "AE",
  "flood_score": 90.0,
  "weather_score": 42.3,
  "demographic_score": 61.0,
  "composite_score": 73.8,
  "risk_tier": "HIGH",
  "validation_passed": true,
  "validation_warnings": 0
}
```

## Project Structure

```
geo-risk-pipeline/
├── ingestion/
│   ├── fetch_weather.py       ← NOAA weather data
│   ├── fetch_flood_zones.py   ← FEMA flood zone data
│   └── fetch_demographics.py  ← Census Bureau demographics
├── validation/
│   └── validator.py           ← Automated data quality checks
├── database/
│   ├── schema.sql             ← SQL schema (mirrors AWS RDS structure)
│   └── db.py                  ← DB connection and queries
├── api/
│   ├── main.py                ← FastAPI app
│   └── risk_score.py          ← Composite scoring logic
├── tests/
│   ├── test_validation.py
│   └── test_risk_score.py
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Run Locally

```bash
# Install dependencies
pip install -r requirements.txt

# Start the API
uvicorn api.main:app --reload

# Visit the interactive docs
open http://localhost:8000/docs
```

## Run with Docker

```bash
docker-compose up --build
```

## Run Tests

```bash
pytest tests/
```

## Tech Stack

- **Python** — FastAPI, Pydantic, requests
- **SQL** — SQLite locally (schema mirrors AWS RDS PostgreSQL)
- **Docker** — containerized for cloud deployment
- **Public APIs** — NOAA, FEMA NFHL, US Census Bureau ACS

## Cloud Deployment Notes

This project is structured for AWS deployment:
- `Dockerfile` → deploy to **AWS ECS** or **App Runner**
- `schema.sql` → mirrors **AWS RDS PostgreSQL** schema
- Replace `sqlite3` in `db.py` with `psycopg2` + RDS endpoint for production
- Add **AWS CloudWatch** logging by setting the log handler to CloudWatch
