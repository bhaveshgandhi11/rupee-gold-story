-- =====================================================================
--  The Rupee Gold Story - SQLite schema (star-schema style)
--  Built by src/build_database.py  ->  data/gold.db
-- =====================================================================

DROP VIEW  IF EXISTS v_daily_wide;
DROP TABLE IF EXISTS fact_prices;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_duty;
DROP TABLE IF EXISTS dim_events;
DROP TABLE IF EXISTS dim_series;

-- One row per series (what each ticker means)
CREATE TABLE dim_series (
    series       TEXT PRIMARY KEY,
    description  TEXT NOT NULL,
    unit         TEXT NOT NULL,
    source       TEXT NOT NULL
);

-- Long/tidy fact table: one row per (date, series)
CREATE TABLE fact_prices (
    date    TEXT NOT NULL,          -- ISO date YYYY-MM-DD
    series  TEXT NOT NULL REFERENCES dim_series(series),
    close   REAL NOT NULL,
    PRIMARY KEY (date, series)
);

-- Calendar dimension with Indian context
CREATE TABLE dim_date (
    date                TEXT PRIMARY KEY,
    year                INTEGER,
    month               INTEGER,
    quarter             INTEGER,
    indian_fy           TEXT,       -- e.g. FY2024-25 (April-March)
    day_of_week         INTEGER,    -- 0 = Monday
    festival            TEXT,       -- 'Dhanteras' / 'Akshaya Tritiya' window, else NULL
    is_festival_window  INTEGER,    -- 1 inside the buying window before the festival
    is_wedding_season   INTEGER     -- 1 for Nov-Feb (approximate peak wedding months)
);

-- India's total import duty on gold, as a step function
CREATE TABLE dim_duty (
    effective_date          TEXT PRIMARY KEY,
    total_import_duty_pct   REAL NOT NULL,
    note                    TEXT
);

-- Market crises for the safe-haven event study
CREATE TABLE dim_events (
    event_date  TEXT PRIMARY KEY,
    event       TEXT NOT NULL,
    scope       TEXT
);

CREATE INDEX idx_prices_series_date ON fact_prices(series, date);

-- Wide daily view: one row per date with every series as a column,
-- plus the import duty in force and the calculated "fair" landed price.
--   fair landed price (Rs / 10g) = XAUUSD x USDINR / 31.1034768 x 10 x (1 + duty)
CREATE VIEW v_daily_wide AS
WITH wide AS (
    SELECT
        date,
        MAX(CASE WHEN series = 'gold_usd'       THEN close END) AS gold_usd,
        MAX(CASE WHEN series = 'usdinr'         THEN close END) AS usdinr,
        MAX(CASE WHEN series = 'nifty'          THEN close END) AS nifty,
        MAX(CASE WHEN series = 'sp500'          THEN close END) AS sp500,
        MAX(CASE WHEN series = 'dxy'            THEN close END) AS dxy,
        MAX(CASE WHEN series = 'goldbees'       THEN close END) AS goldbees,
        MAX(CASE WHEN series = 'bitcoin'        THEN close END) AS bitcoin,
        MAX(CASE WHEN series = 'real_yield_10y' THEN close END) AS real_yield_10y,
        MAX(CASE WHEN series = 'india_gold_10g' THEN close END) AS india_gold_10g
    FROM fact_prices
    GROUP BY date
)
SELECT
    w.*,
    (SELECT d.total_import_duty_pct
       FROM dim_duty d
      WHERE d.effective_date <= w.date
      ORDER BY d.effective_date DESC
      LIMIT 1)                                           AS duty_pct,
    w.gold_usd * w.usdinr / 31.1034768 * 10              AS gold_inr_10g_no_duty,
    dd.festival,
    dd.is_festival_window,
    dd.is_wedding_season,
    dd.indian_fy
FROM wide w
LEFT JOIN dim_date dd ON dd.date = w.date;
