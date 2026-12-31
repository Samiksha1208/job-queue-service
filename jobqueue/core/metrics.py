from prometheus_client import Counter, Gauge

JOB_STATUSES = ("queued", "running", "succeeded", "retrying", "failed", "dead")

JOBS_SUBMITTED = Counter(
    "jobqueue_jobs_submitted_total",
    "Jobs newly created through the API",
    ["kind"],
)

JOBS_BY_STATUS = Gauge(
    "jobqueue_jobs",
    "Jobs in the database by status",
    ["status"],
)


def set_job_counts(rows) -> None:
    counts = {row["status"]: row["count"] for row in rows}
    for status in JOB_STATUSES:
        JOBS_BY_STATUS.labels(status=status).set(counts.get(status, 0))


def clear_job_counts() -> None:
    JOBS_BY_STATUS.clear()
