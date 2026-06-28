-- Geo Risk Pipeline — Database Schema
-- Structured to mirror AWS RDS PostgreSQL production schema

CREATE TABLE IF NOT EXISTS locations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    lat             REAL NOT NULL,
    lon             REAL NOT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(lat, lon)
);

CREATE TABLE IF NOT EXISTS weather_data (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id         INTEGER REFERENCES locations(id),
    avg_wind_mph        REAL,
    precip_probability  REAL,
    forecast_office     TEXT,
    fetched_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS flood_data (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id         INTEGER REFERENCES locations(id),
    flood_zone          TEXT,
    flood_risk_score    INTEGER,
    dfirm_id            TEXT,
    fetched_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS demographic_data (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id         INTEGER REFERENCES locations(id),
    population          INTEGER,
    median_income       INTEGER,
    avg_household_size  REAL,
    state_fips          TEXT,
    county_fips         TEXT,
    fetched_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS risk_scores (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id         INTEGER REFERENCES locations(id),
    flood_score         REAL,
    weather_score       REAL,
    composite_score     REAL,
    risk_tier           TEXT,   -- LOW, MODERATE, HIGH, CRITICAL
    scored_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS validation_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id     INTEGER REFERENCES locations(id),
    overall_passed  BOOLEAN,
    total_errors    INTEGER,
    total_warnings  INTEGER,
    details         TEXT,   -- JSON blob of full validation result
    logged_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for fast geo lookups
CREATE INDEX IF NOT EXISTS idx_locations_lat_lon ON locations(lat, lon);
CREATE INDEX IF NOT EXISTS idx_risk_scores_tier ON risk_scores(risk_tier);
CREATE INDEX IF NOT EXISTS idx_risk_scores_composite ON risk_scores(composite_score DESC);
