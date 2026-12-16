SELECT COUNT(*) AS raw_count, MAX(loaded_at) AS latest_load
FROM weather_raw;
-- raw_count | latest_load
-- 366       | 2026-12-01 07:12:01.744896+00

SELECT COUNT(*) AS enriched_count,
       MAX(enriched_at) AS latest_enrichment,
       ROUND(100.0 * (SELECT COUNT(*) FROM weather_enriched
                      WHERE good_for_running = TRUE)
             / NULLIF(COUNT(*), 0), 1) AS good_pct
FROM weather_enriched;
-- enriched_count | latest_enrichment             | good_pct
-- 366            | 2026-12-08 08:39:16.122544+00 | 48.4

-- Both timestamps predate Week 11. DEFAULT now() supplies the timestamp
-- on insertion. Updating weather fields on a date conflict does not reset
-- loaded_at. All 365 dates from 2023 already have recommendations, so
-- the incremental check leaves their enriched_at values alone.
-- About half the rows being good seems reasonable for Lubbock. Dry days
-- help, but hot afternoons and strong winds can make running harder.
-- The percentage includes the extra test row as well as the 2023 dates.
