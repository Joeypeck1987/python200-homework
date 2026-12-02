-- Query 1: Row count and date range
SELECT
    COUNT(*) AS total_rows,
    MIN(date) AS earliest_date,
    MAX(date) AS latest_date
FROM weather_raw;

-- Observed result in the Supabase project: 366 | 2023-01-01 | 2026-12-01

-- Query 2: Rows with at least one missing weather value
SELECT COUNT(*) AS rows_with_missing_weather
FROM weather_raw
WHERE temperature_2m_max IS NULL
   OR temperature_2m_min IS NULL
   OR precipitation_sum IS NULL
   OR wind_speed_10m_max IS NULL;

-- Observed result in the Supabase project: 0

-- Comparison: project_09.py loaded the 365 dates in 2023. The total of 366
-- includes the separate warmup test row for 2026-12-01. All 366 rows have
-- values for the four weather fields checked above.
