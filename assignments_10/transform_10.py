"""Week 10: double-transform weather pipeline, orchestrated with Prefect.

Video walkthrough: [paste your 3-4 minute video link here after recording]

Copy the Week 4 weather_model package and model into this folder before running.
Set SUPABASE_URL, SUPABASE_KEY, and OPENAI_API_KEY in this folder's .env file.
"""

import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from prefect import flow, task
from supabase import Client, create_client

from weather_model import WeatherClassifier


HERE = Path(__file__).resolve().parent
MODEL_PATH = HERE / "models" / "weather_classifier.pkl"
MODEL_NAME = "gpt-4o-mini"
FALLBACK_SUMMARY = "Recommendation unavailable."
SYSTEM_PROMPT = (
    "You write a one-sentence running recommendation for a daily weather "
    "summary app. You will receive weather conditions for one day and a "
    "machine-learning prediction about whether the day is good for running. "
    "Write exactly one sentence that is direct, practical, and specific to "
    "the conditions. Use the supplied prediction as the decision; do not "
    "override it. Do not use bullets, headers, or the phrase 'Based on the data'."
)


def get_supabase_client() -> Client:
    """Create a Supabase client from this assignment folder's .env."""
    load_dotenv(HERE / ".env")
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        raise RuntimeError(
            f"Add SUPABASE_URL and SUPABASE_KEY to {HERE / '.env'}."
        )
    return create_client(url, key)


def get_openai_client() -> OpenAI:
    """Create the OpenAI client without storing the API key in source code."""
    load_dotenv(HERE / ".env")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(f"Add OPENAI_API_KEY to {HERE / '.env'}.")
    return OpenAI(api_key=api_key)


def make_user_message(row: dict, good_for_running: bool, confidence: float) -> str:
    """Format the weather features and classifier result for one LLM call."""
    prediction_text = (
        "good for running" if good_for_running else "not ideal for running"
    )
    return (
        "Location: Lubbock, Texas\n"
        f"Date: {row['date']}\n"
        f"High: {row['temperature_2m_max']}°C; "
        f"low: {row['temperature_2m_min']}°C\n"
        f"Precipitation: {row['precipitation_sum']} mm\n"
        f"Maximum wind speed: {row['wind_speed_10m_max']} km/h\n"
        f"Classifier prediction: {prediction_text} "
        f"(confidence: {confidence:.0%})"
    )


def validate_summary(text: str | None) -> str | None:
    """Accept a non-empty single sentence; return None for unexpected output."""
    if not text:
        return None
    text = text.strip()
    sentences = [part for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
    if len(sentences) != 1:
        return None
    return text


@task(name="read_new_records")
def read_new_records() -> dict:
    """Fetch source rows and retain only dates without an enrichment row."""
    supabase = get_supabase_client()
    raw_rows = supabase.table("weather_raw").select("*").execute().data or []
    enriched_rows = (
        supabase.table("weather_enriched").select("date").execute().data or []
    )
    already_done = {row["date"] for row in enriched_rows}
    to_process = [row for row in raw_rows if row["date"] not in already_done]

    print(f"Raw weather records: {len(raw_rows)}")
    print(f"Already enriched: {len(already_done)}")
    print(f"To process this run: {len(to_process)}")
    return {"raw_rows": raw_rows, "to_process": to_process}


@task(name="classify_records")
def classify_records(records: list[dict]) -> list[dict]:
    """Run the packaged sklearn classifier and prepare enrichment rows."""
    if not records:
        print("No new records to classify.")
        return []

    classifier = WeatherClassifier(MODEL_PATH)
    predictions = classifier.predict(records)
    enrichment_records = [
        {
            "date": row["date"],
            "good_for_running": prediction.label == "good",
            "confidence": round(prediction.probability, 4),
            "llm_summary": None,
        }
        for row, prediction in zip(records, predictions)
    ]

    good_count = sum(row["good_for_running"] for row in enrichment_records)
    confidences = [row["confidence"] for row in enrichment_records]
    print(f"Predicted good days: {good_count} / {len(enrichment_records)}")
    print(
        "Confidence range: "
        f"{min(confidences):.2f}–{max(confidences):.2f}"
    )
    return enrichment_records


@task(name="enrich_with_llm")
def enrich_with_llm(
    enrichment_records: list[dict], raw_records: list[dict]
) -> list[dict]:
    """Add a short natural-language recommendation to each classifier result."""
    if not enrichment_records:
        print("No new records to send to the LLM.")
        return []

    openai_client = get_openai_client()
    raw_by_date = {row["date"]: row for row in raw_records}

    for index, record in enumerate(enrichment_records, start=1):
        raw = raw_by_date[record["date"]]
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": make_user_message(
                    raw,
                    record["good_for_running"],
                    record["confidence"],
                ),
            },
        ]
        try:
            response = openai_client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                max_tokens=100,
            )
            text = response.choices[0].message.content
            record["llm_summary"] = validate_summary(text) or FALLBACK_SUMMARY
        except Exception as error:
            print(f"LLM error for {record['date']}: {error}")
            record["llm_summary"] = FALLBACK_SUMMARY

        if index % 50 == 0 or index == len(enrichment_records):
            print(f"Enriched {index} / {len(enrichment_records)} records.")

    return enrichment_records


@task(name="load_and_verify")
def load_and_verify(enrichment_records: list[dict]) -> int:
    """Upsert results and print the required database spot-check."""
    supabase = get_supabase_client()
    if enrichment_records:
        response = (
            supabase.table("weather_enriched")
            .upsert(enrichment_records, on_conflict="date")
            .execute()
        )
        upserted = len(response.data or [])
    else:
        upserted = 0
    print(f"Upserted {upserted} enrichment rows.")

    total_result = (
        supabase.table("weather_enriched")
        .select("date", count="exact")
        .execute()
    )
    total = total_result.count or 0
    good_result = (
        supabase.table("weather_enriched")
        .select("date", count="exact")
        .eq("good_for_running", True)
        .execute()
    )
    good_count = good_result.count or 0
    samples = (
        supabase.table("weather_enriched")
        .select("date,good_for_running,confidence,llm_summary")
        .order("date")
        .limit(5)
        .execute()
        .data
        or []
    )

    print(f"Total rows in weather_enriched: {total}")
    print(f"Good-for-running days: {good_count}")
    print("Five sample rows:")
    for row in samples:
        print(
            f"  {row['date']} | good={row['good_for_running']} | "
            f"confidence={row['confidence']} | summary={row['llm_summary']}"
        )
    return upserted


@flow(name="week_10_double_transform", log_prints=True)
def double_transform_flow() -> int:
    """Read, classify, enrich, load, and spot-check the weather records."""
    data = read_new_records()
    enrichment_records = classify_records(data["to_process"])
    enrichment_records = enrich_with_llm(
        enrichment_records,
        data["to_process"],
    )
    return load_and_verify(enrichment_records)


# LLM summary review:
# Strong example: The 2023-01-01 summary says it is a good day with mild
# temperatures and no precipitation, then flags the 23.0 km/h maximum wind.
# That is useful because it follows the model's positive prediction while still
# giving the runner a practical caution about a condition that could matter.
# Weaker example: The 2023-01-03 summary mentions "clear skies," but cloud cover
# was not one of the features passed to the LLM (only temperatures,
# precipitation, maximum wind, and the model prediction were supplied). That
# detail may be an unsupported assumption, showing that generated summaries
# should be checked against the actual input data.
#
# Reflection:
# The classifier was trained on Charlotte, North Carolina data, while Week 9
# collected weather for Lubbock, Texas. I should not assume that its predictions
# have the same accuracy in Lubbock, because seasonal patterns and the feature
# distribution can differ between the cities. The model's label and confidence
# are still useful outputs, but they need evaluation against labeled Lubbock
# examples before being treated as validated local predictions. The LLM receives
# the classifier's decision and explains it; the prompt asks it not to change the
# decision, so the LLM is an additive language layer rather than a second
# classifier. If its wording appears to disagree with the label, that is a
# quality issue to review, not an override of the stored boolean. At 50,000
# records, sequential API latency would be the main concern; batching or bounded
# concurrency could reduce runtime, while caching avoids paying for unchanged
# records again.


if __name__ == "__main__":
    double_transform_flow()
