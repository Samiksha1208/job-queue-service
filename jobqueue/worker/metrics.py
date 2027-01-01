from prometheus_client import Counter

JOBS_PROCESSED = Counter(
    "jobqueue_jobs_processed_total",
    "Job results handled by this worker",
    ["outcome"],
)


for outcome in ("succeeded", "retrying", "dead", "stale"):
    JOBS_PROCESSED.labels(outcome=outcome)
