# Week 11 � Lubbock weather

Use Python 3.12 and the Week 10 virtual environment. The pipeline reads
SUPABASE_URL, SUPABASE_KEY and OPENAI_API_KEY from the environment or a
local .env file. Keep credentials out of Git. Use the same Supabase project
as Week 9 because each table uses the date as its only conflict key.

## Run in PowerShell

From assignments_11, open two terminals. In the first, start the server.

```powershell
..\.venv\Scripts\prefect.exe server start --host 127.0.0.1 --port 4211
```

Wait for the [dashboard](http://127.0.0.1:4211) to load. In the second, run

```powershell
$env:PREFECT_API_URL = 'http://127.0.0.1:4211/api'
..\.venv\Scripts\python.exe etl_pipeline.py
```

Run each statement in verify_11.sql separately in the Supabase SQL Editor.
A full 2023 extract has 365 dates. The extra test record sits outside 2023.
Existing dates need no new OpenAI calls. Keep the saved rows in place.

## Four-minute walkthrough

- **0:00-1:00** Start the pipeline in the terminal. Explain how Open-Meteo
  returns a column for each measurement and how extract builds one row per
  Lubbock day. Point out the final counts.
- **1:00-2:00** In Prefect, open the latest weather-pipeline run. Show the
  states of extract, load_raw, transform and load_enriched. Open transform's
  logs and explain how matching dates avoid duplicate API charges.
- **2:00-3:00** Open weather_enriched in Supabase. Show date, good_for_running,
  confidence and llm_summary. Compare January 1 and January 3. The model
  reports the probability of a good day. The recommendation puts the
  prediction into words.
- **3:00-4:00** Show the SQL results. Explain why the timestamps can stay
  unchanged on a rerun and why 366 rows appear for a 365-day extract.
  Finish with one change for daily scheduling.

Keep .env files and account settings off screen.
