from prefect import get_run_logger, task

# Prefect Orchestration
# Question 1
# A flow coordinates the steps of a job. A task is one step that Prefect
# can track and retry separately. I'd keep the Celsius conversion as a normal
# function. It's a quick calculation with no network or file access, so
# tracking each conversion would add overhead without a useful retry.

# Question 2 (decorator only)
# @task(name="call_api", retries=3, retry_delay_seconds=30)

# Question 3
# I'd open the failed flow run in Prefect, click transform in the graph,
# and check its logs and traceback. The last progress message can narrow
# down the batch. The exception type, message and line number show where
# the code stopped. The final load had no successful result to work with.

# Production Patterns
# Question 1
# raise_for_status() raises an HTTPError for a 4xx or 5xx response. On a 500,
# Prefect can retry extract and stop the sequential flow if retries run out.
# Printing an error alone lets execution continue, so later tasks could
# receive an error payload or fail somewhere less helpful.

# Question 2
# The first load already saved the dates before transform crashed. Upserting
# on date updates those rows and adds missing ones. A plain insert would hit
# the unique date constraint on rerun. Without that constraint it could
# create duplicate rows and inflate the counts.

# Question 3
@task
def load_enriched(enrichment_records: list):
    get_run_logger().info(f"Upserted {len(enrichment_records)} enrichment records.")


# Question 4
# Skipping completed dates makes a repeat run leave existing predictions and
# advice alone. Otherwise we'd repeat the model work and pay for 365 more
# API calls, slowing every run. Even if upserts prevent duplicates, new
# wording or a fallback could replace a useful summary. Corrected weather
# would need a separate rule to reprocess the affected dates.
