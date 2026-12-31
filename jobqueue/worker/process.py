import logging
import time
from datetime import timedelta

from jobqueue.core.job_cache import invalidate_job
from jobqueue.db.connection import connect
from jobqueue.worker.backoff import retry_delay
from jobqueue.worker.claim import claim_next_job
from jobqueue.worker.heartbeat import HEARTBEAT_SECONDS, keep_alive
from jobqueue.worker.metrics import JOBS_PROCESSED

logger = logging.getLogger(__name__)


def execute(kind, payload):
    time.sleep(payload["seconds"])
    if kind == "fail":
        raise RuntimeError("Job asked to fail")


def finish_job(job_id, status, claim_token):
    with connect() as conn:
        row = conn.execute(
            "UPDATE jobs SET status = %s, updated_at = now() "
            "WHERE id = %s AND status = 'running' AND claim_token = %s "
            "RETURNING user_id",
            (status, job_id, claim_token),
        ).fetchone()
    if row is None:
        JOBS_PROCESSED.labels(outcome="stale").inc()
        logger.warning("stale_result_ignored", extra={"job_id": job_id})
        return
    invalidate_job(row["user_id"], job_id)
    JOBS_PROCESSED.labels(outcome=status).inc()
    logger.info("job_finished", extra={"job_id": job_id, "status": status})


def fail_job(job_id, claim_token, attempts):
    delay = timedelta(seconds=retry_delay(attempts))
    with connect() as conn:
        row = conn.execute(
            "UPDATE jobs SET status = CASE "
            "WHEN attempts < max_attempts THEN 'retrying' ELSE 'dead' END, "
            "run_at = now() + %s, updated_at = now() "
            "WHERE id = %s AND status = 'running' AND claim_token = %s "
            "RETURNING user_id, status",
            (delay, job_id, claim_token),
        ).fetchone()
    if row is None:
        JOBS_PROCESSED.labels(outcome="stale").inc()
        logger.warning("stale_result_ignored", extra={"job_id": job_id})
        return
    invalidate_job(row["user_id"], job_id)
    JOBS_PROCESSED.labels(outcome=row["status"]).inc()
    logger.warning(
        "job_failed",
        extra={"job_id": job_id, "status": row["status"]},
        exc_info=True,
    )


def process_next_job(heartbeat_seconds=HEARTBEAT_SECONDS):
    job = claim_next_job()
    if job is None:
        return False
    logger.info(
        "job_claimed",
        extra={"job_id": job["id"], "attempts": job["attempts"]},
    )
    try:
        with keep_alive(job["id"], job["claim_token"], heartbeat_seconds):
            execute(job["kind"], job["payload"])
    except Exception:
        fail_job(job["id"], job["claim_token"], job["attempts"])
    else:
        finish_job(job["id"], "succeeded", job["claim_token"])
    return True
