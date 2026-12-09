"""Week 10 warmup: ML and LLM transforms in a weather pipeline."""

# ---------------------------------------------------------------------------
# ML vs. LLM Question 1
# ---------------------------------------------------------------------------
# The trained ML classifier produces a reproducible binary "good"/"skip"
# prediction and a confidence score from four numeric weather features.
# The LLM uses language generation to turn those features and the prediction
# into a short practical recommendation. Swapping them would make the binary
# classification slower, more costly, and less repeatable if done with an LLM;
# the sklearn model cannot generate a human-readable explanation, so it cannot
# replace the LLM's recommendation step.

# ---------------------------------------------------------------------------
# ML vs. LLM Question 2
# ---------------------------------------------------------------------------
# 1. Convert "2023-07-04" to a weekday: deterministic code, because date
#    arithmetic has an exact answer and standard libraries handle it reliably.
# 2. Classify a freeform job posting by seniority: an LLM, because it must
#    understand variable natural-language descriptions.
# 3. Predict churn from 15 numeric features and labeled examples: a trained ML
#    model, because this is structured supervised prediction.
# 4. Normalize NYC / New York City / New York, NY: deterministic mappings for
#    known aliases, with an LLM only if the input is ambiguous or novel.
# 5. Sum revenue figures: deterministic code, because arithmetic should be exact.

# ---------------------------------------------------------------------------
# ML vs. LLM Question 3
# ---------------------------------------------------------------------------
# Incremental processing means handling only source dates that do not yet have
# an output row. It avoids repeating classifier and LLM work for completed
# dates. Reprocessing all 365 dates each run would multiply API cost and latency;
# careless inserts could also create duplicate rows or overwrite corrected
# results, while an upsert would preserve one row per date but still waste calls.

# ---------------------------------------------------------------------------
# Prompt Question 1
# ---------------------------------------------------------------------------
TWO_SENTENCE_SYSTEM_PROMPT = (
    "You write running recommendations for a daily weather summary app. "
    "You will receive one day's weather conditions and a machine-learning "
    "prediction about whether the day is good for running. Write exactly two "
    "sentences: the first must state the model's prediction; the second must "
    "explain it using the supplied weather conditions and confidence. Be direct "
    "and practical. Do not use bullets, headers, or claim that the model's "
    "prediction is different from the one provided."
)

# To validate this format, require exactly two non-empty sentences rather than
# at most one. A production validator should account for punctuation in
# abbreviations and reject empty or malformed model responses.

# ---------------------------------------------------------------------------
# Prompt Question 2
# ---------------------------------------------------------------------------
import time


def call_with_retry(client, messages, max_retries=3):
    """Call the chat completion API again after a temporary failure."""
    for attempt in range(max_retries):
        try:
            return client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_tokens=100,
            )
        except Exception:
            if attempt + 1 >= max_retries:
                return None
            time.sleep(2)


# A production pipeline should retry transient timeouts, rate limits, or
# temporary service errors. It should log failures and avoid retrying permanent
# request errors indefinitely; Week 11 adds orchestration-level retries.
