-- Query 1: Dates in weather_raw that do not yet have an enrichment.
SELECT r.date
FROM weather_raw AS r
LEFT JOIN weather_enriched AS e
    ON r.date = e.date
WHERE e.date IS NULL
ORDER BY r.date;

-- BEFORE transform_10.py (actual summary result):
-- Rows returned: 366
-- First date: 2023-01-01
-- Last date: 2026-12-01
-- The SQL Editor limited the displayed date rows to 100; a summary query
-- using the same LEFT JOIN confirmed the full count and date range.

-- AFTER transform_10.py (actual result):
-- Rows returned: 0
-- First date: none
-- Last date: none

-- Query 2: Number of good and not-good days.
SELECT good_for_running, COUNT(*) AS day_count
FROM weather_enriched
GROUP BY good_for_running
ORDER BY good_for_running;

-- Actual Query 2 result:
-- good_for_running = false | day_count = 189
-- good_for_running = true  | day_count = 177

-- Reflection:
-- Query 1 changed from 366 unmatched dates to 0. This shows that the
-- incremental processing step classified and enriched all source dates.
-- Query 2's good-day count matches the Python output: both report 177 good
-- days, while the remaining 189 days were classified as not good.
