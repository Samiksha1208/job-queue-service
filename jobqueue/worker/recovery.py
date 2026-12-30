from datetime import timedelta

from jobqueue.core.job_cache import invalidate_job
from jobqueue.db.connection import connect

VISIBILITY_TIMEOUT_SECONDS = 30


def requeue_stale_jobs(timeout_seconds=VISIBILITY_TIMEOUT_SECONDS):
    with connect() as conn:
        rows = conn.execute(
            "UPDATE jobs SET status = CASE "
            "WHEN attempts < max_attempts THEN 'retrying' ELSE 'dead' END, "
            "claim_token = NULL, run_at = now(), updated_at = now() "
            "WHERE status = 'running' "
            "AND (heartbeat_at IS NULL OR heartbeat_at < now() - %s) "
            "RETURNING id, user_id",
            (timedelta(seconds=timeout_seconds),),
        ).fetchall()
    for row in rows:
        invalidate_job(row["user_id"], row["id"])
    return [row["id"] for row in rows]
