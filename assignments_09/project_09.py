"""Week 9 Extract + Load pipeline: Open-Meteo historical data to Supabase."""

# Video walkthrough: add the public video URL here after recording it.

from datetime import date, timedelta
import os
from pathlib import Path

import requests
from dotenv import load_dotenv
from supabase import Client, create_client


LATITUDE = 33.5779  # Lubbock, Texas
LONGITUDE = -101.8552
TIMEZONE = "America/Chicago"
START_DATE = "2023-01-01"
END_DATE = "2023-12-31"
DAILY_FIELDS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
]
OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"


def get_client() -> Client:
    """Load credentials from this folder's .env and create the client."""
    env_path = Path(__file__).with_name(".env")
    load_dotenv(dotenv_path=env_path)
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    missing = [
        name
        for name, value in (("SUPABASE_URL", url), ("SUPABASE_KEY", key))
        if not value
    ]
    if missing:
        raise RuntimeError(
            f"Missing {', '.join(missing)}. Add them to {env_path} or set them "
            "as environment variables."
        )
    return create_client(url, key)


def extract_weather() -> dict:
    """Fetch one year of daily historical weather data for Lubbock."""
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "daily": DAILY_FIELDS,
        "timezone": TIMEZONE,
    }
    response = requests.get(OPEN_METEO_URL, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()
    daily = payload["daily"]
    print(
        "Fetched Open-Meteo daily data for Lubbock, TX: "
        f"{len(daily['time'])} dates, {START_DATE} through {END_DATE}."
    )
    return daily


def transform_weather(daily: dict) -> list[dict]:
    """Reshape Open-Meteo's parallel lists into one dictionary per date."""
    dates = daily["time"]
    records = [
        {
            "date": dates[index],
            "temperature_2m_max": daily["temperature_2m_max"][index],
            "temperature_2m_min": daily["temperature_2m_min"][index],
            "precipitation_sum": daily["precipitation_sum"][index],
            "wind_speed_10m_max": daily["wind_speed_10m_max"][index],
        }
        for index in range(len(dates))
    ]

    expected = 365  # 2023 was not a leap year.
    print(f"Transformed {len(records)} records; a full 2023 year has {expected} days.")
    if records:
        print("First record:", records[0])
        print("Last record: ", records[-1])
    # Expected: 365 records. Actual: len(records), reported above. A different
    # count could mean the API omitted dates or returned an incomplete range.
    return records


def count_weather_rows(supabase: Client) -> int:
    """Return an exact row count from weather_raw."""
    response = supabase.table("weather_raw").select("date", count="exact").execute()
    return response.count or 0


def load_weather(supabase: Client, records: list[dict]) -> int:
    """Upsert all records and return the number returned by Supabase."""
    if not records:
        print("No records to load.")
        return 0
    response = (
        supabase.table("weather_raw")
        .upsert(records, on_conflict="date")
        .execute()
    )
    count = len(response.data or [])
    print(f"Upserted {count} weather rows into weather_raw.")
    return count


def nearest_holiday_record(supabase: Client) -> dict | None:
    """Return July 4, 2023, or the closest row if that date is absent."""
    target = date(2023, 7, 4)
    exact = (
        supabase.table("weather_raw")
        .select("*")
        .eq("date", target.isoformat())
        .limit(1)
        .execute()
        .data
    )
    if exact:
        return exact[0]

    before = (
        supabase.table("weather_raw")
        .select("*")
        .lte("date", target.isoformat())
        .order("date", desc=True)
        .limit(1)
        .execute()
        .data
    )
    after = (
        supabase.table("weather_raw")
        .select("*")
        .gte("date", target.isoformat())
        .order("date")
        .limit(1)
        .execute()
        .data
    )
    candidates = [row for rows in (before, after) for row in rows]
    if not candidates:
        return None
    return min(
        candidates,
        key=lambda row: abs((date.fromisoformat(row["date"]) - target).days),
    )


def verify_weather(supabase: Client) -> dict:
    """Print the count, date range, and July 4 (or nearest) record."""
    total = count_weather_rows(supabase)
    earliest = (
        supabase.table("weather_raw")
        .select("date")
        .order("date")
        .limit(1)
        .execute()
        .data
    )
    latest = (
        supabase.table("weather_raw")
        .select("date")
        .order("date", desc=True)
        .limit(1)
        .execute()
        .data
    )
    sample = nearest_holiday_record(supabase)
    summary = {
        "total_rows": total,
        "earliest_date": earliest[0]["date"] if earliest else None,
        "latest_date": latest[0]["date"] if latest else None,
        "july_4_or_nearest": sample,
    }
    print("Verification:", summary)
    return summary


def main() -> None:
    supabase = get_client()
    daily = extract_weather()
    records = transform_weather(daily)

    count_before = count_weather_rows(supabase)
    print(f"Rows before load: {count_before}")
    load_weather(supabase, records)
    count_after = count_weather_rows(supabase)
    print(f"Rows after load:  {count_after}")

    # Run this script a second time. The row count should stay the same because
    # upsert on the primary key date updates the same 2023 rows. This is the
    # pipeline's idempotency check. Today's separate warmup row may make the
    # total 366, and the latest date may therefore be today rather than 2023.
    verify_weather(supabase)


if __name__ == "__main__":
    main()
