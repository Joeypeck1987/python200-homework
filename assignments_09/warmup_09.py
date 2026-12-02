"""Week 9 warmup: connect to Supabase and practice basic CRUD operations."""

from datetime import date, timedelta
import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import Client, create_client


# --- Supabase Connection ---
# Q1
# supabase-py needs the Project URL and an API key. In the Supabase dashboard,
# the URL is under Project Settings > API, and the API keys are shown in the
# same section. They should not be hardcoded because source files can be
# committed, shared, or exposed; a leaked key could let someone access the
# project. Keep the values in a local .env file and keep that file out of Git.


def get_client() -> Client:
    """Load the local credentials and return a configured Supabase client."""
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


# Q2: get_client() above loads both credentials, reports missing values clearly,
# and returns the client used by the rest of this file.


# Q3
# Row Level Security (RLS) is a PostgreSQL feature that applies policies to
# control which rows a user can read or change. It is disabled for this course
# so the practice scripts can work without building policies first. In a real
# multi-user app, I would keep RLS enabled and use policies so each user can
# access only their own records.


# --- supabase-py CRUD ---
# Q1
def insert_test_record(supabase: Client) -> dict:
    """Insert today's test row, or reuse it if it already exists."""
    record = {
        "date": date.today().isoformat(),
        "temperature_2m_max": 13.0,
        "temperature_2m_min": -1.5,
        "precipitation_sum": 0.0,
        "wind_speed_10m_max": 24.5,
    }
    existing = (
        supabase.table("weather_raw")
        .select("*")
        .eq("date", record["date"])
        .execute()
    )
    if existing.data:
        print(f"Test row already exists for {record['date']}; reusing it.")
        return existing.data[0]

    response = supabase.table("weather_raw").insert(record).execute()
    print(f"Inserted test record: {response.data}")
    return record


# The date is the primary key, so the function checks for today's test row
# before inserting. This keeps the warmup safe to rerun without overwriting an
# existing weather record for the same date.


# Q2
def get_records_by_date_range(supabase: Client, start: str, end: str) -> list[dict]:
    """Return weather rows whose dates are between start and end, inclusive."""
    response = (
        supabase.table("weather_raw")
        .select("*")
        .gte("date", start)
        .lte("date", end)
        .order("date")
        .execute()
    )
    return response.data


# Q3
# insert adds a new row and fails if its primary key already exists. I would
# use insert for a one-time event that must be unique, such as recording a
# first-time signup. upsert inserts a new row or updates the existing row when
# the conflict key matches. I would use upsert for a daily weather pipeline
# that may be rerun after a timeout, using date as the conflict key.
def safe_upsert(supabase: Client, records: list[dict]) -> int:
    """Insert or update weather rows, using date as the conflict key."""
    if not records:
        print("Upserted 0 rows into weather_raw.")
        return 0
    response = (
        supabase.table("weather_raw")
        .upsert(records, on_conflict="date")
        .execute()
    )
    affected = len(response.data or [])
    print(f"Upserted {affected} rows into weather_raw.")
    return affected


# --- Idempotency ---
# Q1
# Idempotency means repeating an operation leaves the same final result as
# running it once. It matters because pipelines can fail and need to be safely
# restarted. For example, if a pipeline inserts 200 rows and crashes before it
# finishes, restarting with plain insert may duplicate rows or stop on a
# primary-key error; upserting on a stable key lets it resume without duplicate
# records.


def main() -> None:
    supabase = get_client()
    today = date.today()
    test_record = insert_test_record(supabase)

    start = (today - timedelta(days=1)).isoformat()
    end = (today + timedelta(days=1)).isoformat()
    matches = get_records_by_date_range(supabase, start, end)
    print(f"Rows from {start} through {end}: {matches}")

    # Demonstrate the safe repeatable version after the initial insert.
    safe_upsert(supabase, [test_record])


if __name__ == "__main__":
    main()

