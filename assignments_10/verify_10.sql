-- Query 1: Dates in weather_raw that do not yet have an enrichment.
SELECT r.date
FROM weather_raw AS r
LEFT JOIN weather_enriched AS e
    ON r.date = e.date
WHERE e.date IS NULL
ORDER BY r.date;

-- BEFORE transform_10.py (run and paste the actual result here):
-- Rows returned: [paste result]
-- First date: [paste result]
-- Last date: [paste result]
-- If the transform ran before this query, write the expected result and say
-- that it could not be observed because the table had already been enriched.

-- AFTER transform_10.py (run and paste the actual result here):
-- Rows returned: [paste result]
-- First date: [paste result or none]
-- Last date: [paste result or none]

-- Query 2: Number of good and not-good days.
SELECT good_for_running, COUNT(*) AS day_count
FROM weather_enriched
GROUP BY good_for_running
ORDER BY good_for_running;

-- Paste the actual Query 2 result here:
-- [paste one row for each boolean result]

-- Reflection (complete after running both queries):
-- Query 1 changed from [before count] to [after count]. This shows that
-- incremental processing [explain what happened].
-- Query 2's good-day count [does / does not] match the Python count because
-- [explain].
