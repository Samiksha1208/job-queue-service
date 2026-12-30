from jobqueue.core.job_cache import invalidate_job
from jobqueue.db.connection import connect


def claim_next_job():
    with connect() as conn:
        job = conn.execute(
            "UPDATE jobs SET status = 'running', "
            "attempts = attempts + 1, "
            "claim_token = gen_random_uuid(), "
            "heartbeat_at = now(), "
            "updated_at = now() "
            "WHERE id = ("
            "SELECT id FROM jobs "
            "WHERE status IN ('queued', 'retrying') AND run_at <= now() "
            "ORDER BY run_at, id LIMIT 1 FOR UPDATE SKIP LOCKED"
            ") "
            "RETURNING id, user_id, kind, payload, claim_token, attempts"
        ).fetchone()
    if job is not None:
        invalidate_job(job["user_id"], job["id"])
    return job
