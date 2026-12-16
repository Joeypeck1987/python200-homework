# Video walkthrough: https://youtu.be/91lk1e-7MCM
"""Run the 2023 Lubbock weather pipeline with Prefect."""

import os
import re
from datetime import date, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from prefect import flow, task
from supabase import create_client

from weather_model import FEATURES, WeatherClassifier

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")
load_dotenv(HERE.parent / ".env")
load_dotenv(HERE.parent / "assignments_10" / ".env")
MODEL = HERE / "models" / "weather_classifier.pkl"
FALLBACK = "Recommendation unavailable."


def database():
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


@task(retries=2, retry_delay_seconds=10)
def extract():
    response = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": 33.5779,
            "longitude": -101.8552,
            "timezone": "America/Chicago",
            "start_date": "2023-01-01",
            "end_date": "2023-12-31",
            "daily": ",".join(FEATURES),
        },
        timeout=45,
    )
    response.raise_for_status()
    daily = response.json()["daily"]
    expected = [(date(2023, 1, 1) + timedelta(days=i)).isoformat() for i in range(365)]
    if daily["time"] != expected:
        raise ValueError("Expected one date per day in 2023, in order.")
    rows = []
    columns = [daily[field] for field in FEATURES]
    for day, *values in zip(daily["time"], *columns, strict=True):
        if None in values:
            raise ValueError(f"Missing weather measurement on {day}")
        rows.append({"date": day, **dict(zip(FEATURES, values))})
    print(f"Extracted {len(rows)} daily records for Lubbock.")
    return rows


@task(retries=2, retry_delay_seconds=5)
def load_raw(records):
    result = database().table("weather_raw").upsert(records, on_conflict="date").execute()
    print(f"Upserted {len(result.data)} raw records.")


def recommend(client, row, label):
    prompt = (
        f"Lubbock on {row['date']}: high {row['temperature_2m_max']} C, "
        f"low {row['temperature_2m_min']} C, rain/snow total {row['precipitation_sum']} mm, "
        f"maximum wind {row['wind_speed_10m_max']} km/h. Decision: {label}."
    )
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": (
                    "Give one short sentence advising a runner to run for good or "
                    "skip for skip. Cite one measurement. Use only supplied facts."
                )},
                {"role": "user", "content": prompt},
            ],
            max_tokens=100,
        )
        text = (response.choices[0].message.content or "").strip()
        if text and not re.search(r"[.!?]\s+", text):
            return text
    except (OpenAIError, IndexError) as error:
        print(f"Recommendation failed on {row['date']} ({type(error).__name__}).")
    return FALLBACK


@task
def transform(records):
    existing = database().table("weather_enriched").select("date").execute().data
    done = {row["date"] for row in existing}
    pending = [row for row in records if row["date"] not in done]
    print(f"Skipped {len(records) - len(pending)} existing dates. New dates: {len(pending)}.")
    if not pending:
        return []

    predictions = WeatherClassifier(MODEL).predict(pending)
    client = OpenAI(timeout=30, max_retries=1)
    enriched = []
    for row, prediction in zip(pending, predictions, strict=True):
        enriched.append({
            "date": row["date"],
            "good_for_running": prediction.label == "good",
            "confidence": float(prediction.probability),
            "llm_summary": recommend(client, row, prediction.label),
        })
        if len(enriched) % 50 == 0 or len(enriched) == len(pending):
            print(f"Processed {len(enriched)} of {len(pending)} dates.")
    return enriched


@task(retries=2, retry_delay_seconds=5)
def load_enriched(enrichment_records):
    if not enrichment_records:
        print("No new enrichment records to load.")
        return
    result = (
        database().table("weather_enriched")
        .upsert(enrichment_records, on_conflict="date").execute()
    )
    print(f"Upserted {len(result.data)} enrichment records.")


@flow(log_prints=True)
def weather_pipeline():
    records = extract()
    load_raw(records)
    enriched = transform(records)
    load_enriched(enriched)
    print(f"Pipeline complete. {len(records)} dates checked, {len(enriched)} newly enriched.")


if __name__ == "__main__":
    weather_pipeline()
