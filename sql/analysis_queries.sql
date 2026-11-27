-- =====================================================================
--  The Rupee Gold Story - analysis queries (SQLite)
--  Run them all with:  python src/run_sql.py
--  Each block starts with "-- name: <id>" and is saved to outputs/tables/sql_<id>.csv
-- =====================================================================

-- name: data_coverage
-- How much data do we have for each series?
SELECT s.series,
       s.description,
       COUNT(*)      AS trading_days,
       MIN(p.date)   AS first_date,
       MAX(p.date)   AS last_date,
       ROUND(MIN(p.close), 2) AS min_close,
       ROUND(MAX(p.close), 2) AS max_close
FROM fact_prices p
JOIN dim_series s USING (series)
GROUP BY s.series, s.description
ORDER BY s.series;

-- name: yearly_gold_usd_vs_inr
-- Year-end gold price in dollars and in rupees, and the yearly % change of each.
WITH daily AS (
    SELECT date,
           CAST(strftime('%Y', date) AS INTEGER) AS yr,
           gold_usd,
           gold_inr_10g_no_duty AS gold_inr
    FROM v_daily_wide
    WHERE gold_usd IS NOT NULL AND usdinr IS NOT NULL
),
year_end AS (
    SELECT yr, gold_usd, gold_inr,
           ROW_NUMBER() OVER (PARTITION BY yr ORDER BY date DESC) AS rn
    FROM daily
)
SELECT yr AS year,
       ROUND(gold_usd, 1)  AS gold_usd_per_oz,
       ROUND(gold_inr, 0)  AS gold_inr_per_10g,
       ROUND(100.0 * (gold_usd / LAG(gold_usd) OVER (ORDER BY yr) - 1), 1) AS usd_return_pct,
       ROUND(100.0 * (gold_inr / LAG(gold_inr) OVER (ORDER BY yr) - 1), 1) AS inr_return_pct,
       ROUND(100.0 * (gold_inr / LAG(gold_inr) OVER (ORDER BY yr) - 1)
           - 100.0 * (gold_usd / LAG(gold_usd) OVER (ORDER BY yr) - 1), 1)  AS rupee_bonus_pct
FROM year_end
WHERE rn = 1
ORDER BY yr;

-- name: gold_inr_drawdowns
-- Worst peak-to-trough falls of gold in rupees (running max with a window function).
WITH px AS (
    SELECT date, gold_inr_10g_no_duty AS p
    FROM v_daily_wide
    WHERE gold_inr_10g_no_duty IS NOT NULL
),
dd AS (
    SELECT date, p,
           MAX(p) OVER (ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_peak
    FROM px
)
SELECT strftime('%Y', date) AS year,
       ROUND(MIN(100.0 * (p / running_peak - 1)), 1) AS worst_drawdown_pct
FROM dd
GROUP BY year
ORDER BY year;

-- name: duty_regimes
-- Average landed price and number of trading days under each import-duty regime.
SELECT duty_pct,
       MIN(date) AS from_date,
       MAX(date) AS to_date,
       COUNT(*)  AS trading_days,
       ROUND(AVG(gold_inr_10g_no_duty * (1 + duty_pct / 100.0)), 0) AS avg_landed_price_10g,
       ROUND(AVG(gold_inr_10g_no_duty * duty_pct / 100.0), 0)       AS avg_duty_paid_per_10g
FROM v_daily_wide
WHERE gold_inr_10g_no_duty IS NOT NULL
GROUP BY duty_pct, (SELECT COUNT(*) FROM dim_duty d WHERE d.effective_date <= v_daily_wide.date)
ORDER BY from_date;

-- name: indian_fy_summary
-- Indian financial-year summary: average rupees per dollar and average gold price.
SELECT indian_fy,
       ROUND(AVG(usdinr), 2)                AS avg_usdinr,
       ROUND(AVG(gold_usd), 1)              AS avg_gold_usd,
       ROUND(AVG(gold_inr_10g_no_duty), 0)  AS avg_gold_inr_10g,
       ROUND(AVG(duty_pct), 2)              AS avg_duty_pct
FROM v_daily_wide
WHERE indian_fy IS NOT NULL AND gold_usd IS NOT NULL AND usdinr IS NOT NULL
GROUP BY indian_fy
ORDER BY indian_fy;

-- name: festival_vs_normal_days
-- Average daily % move of gold (in rupees) inside festival buying windows vs other days.
WITH r AS (
    SELECT date, festival, is_wedding_season,
           100.0 * (gold_inr_10g_no_duty / LAG(gold_inr_10g_no_duty) OVER (ORDER BY date) - 1) AS ret_pct
    FROM v_daily_wide
    WHERE gold_inr_10g_no_duty IS NOT NULL
)
SELECT COALESCE(festival, CASE WHEN is_wedding_season = 1 THEN 'Wedding season (Nov-Feb)'
                               ELSE 'Normal days' END) AS period,
       COUNT(*)              AS days,
       ROUND(AVG(ret_pct), 3) AS avg_daily_return_pct,
       ROUND(100.0 * SUM(CASE WHEN ret_pct > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_up_days
FROM r
WHERE ret_pct IS NOT NULL
GROUP BY period
ORDER BY days DESC;

-- name: crisis_event_returns
-- 20-trading-day move of gold vs Nifty after each crisis date (self-join on row numbers).
WITH px AS (
    SELECT date, gold_inr_10g_no_duty AS gold_inr, nifty,
           ROW_NUMBER() OVER (ORDER BY date) AS rn
    FROM v_daily_wide
    WHERE gold_inr_10g_no_duty IS NOT NULL
),
start_pt AS (
    SELECT e.event, e.event_date,
           (SELECT MIN(rn) FROM px WHERE px.date >= e.event_date) AS rn0
    FROM dim_events e
)
SELECT s.event, s.event_date,
       ROUND(100.0 * (b.gold_inr / a.gold_inr - 1), 1) AS gold_inr_20d_pct,
       ROUND(100.0 * (b.nifty    / a.nifty    - 1), 1) AS nifty_20d_pct
FROM start_pt s
JOIN px a ON a.rn = s.rn0 - 1
JOIN px b ON b.rn = s.rn0 + 19
ORDER BY s.event_date;
