# Lubbock weather pipeline

The first live attempt timed out connecting to Prefect before extraction began.
There was no completed flow to inspect in the dashboard, so I could not confirm task retries.
In an offline test with the saved classifier and simulated services, the transform processed 51 new dates and skipped all 365 on a repeat pass.
In Supabase, all 365 days of 2023 already had summaries, and both tables contained 366 rows including the test record.
Of the first four summaries, January 1 was useful because it mentioned the 23 km/h wind even though the model recommended running.
January 3 mentioned clear skies, which the four measurements could not establish.
For a daily schedule, I would calculate yesterday's date in Lubbock time and fetch just that day, keeping the date check so a retry would avoid repeat charges.
