from prometheus_client import Counter

JOBS_PROCESSED = Counter(
    "jobqueue_jobs_processed_total",
    "Job results handled by this worker",
    ["outcome"],
)
