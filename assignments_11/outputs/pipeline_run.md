# Lubbock weather pipeline

My first attempt timed out before extraction, so I started the local Prefect server and set the API address to http://127.0.0.1:4211/api.
Prefect showed all four tasks as Completed for the ordinary-parakeet run, and each task ran once without a retry.
The pipeline fetched and upserted 365 days of Lubbock weather, then skipped all 365 dates because they already had summaries.
That explains why the last task had nothing new to load even though both Supabase tables contained 366 rows, including the test record.
Of the four summaries I checked, January 1 stood out because it recommended a run while warning about the 23 km/h wind.
The January 3 summary mentioned clear skies, but the weather data didn't include cloud cover.
For a daily run, I would calculate yesterday's date in Lubbock time each morning and fetch just that day, keeping the date check to avoid paying twice for a recommendation.
