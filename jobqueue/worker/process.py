import os
import time

from jobqueue.db.connection import connect
from jobqueue.worker.claim import claim_next_job


def execute(kind, payload):
    time.sleep(payload["seconds"])
    if kind == "fail":
        raise RuntimeError("Job asked to fail")


def finish_job(job_id, status):
    with connect() as conn:
        conn.execute(
            "UPDATE jobs SET status = %s, updated_at = now() "
            "WHERE id = %s AND status = 'running'",
            (status, job_id),
        )


def process_next_job():
    job = claim_next_job()
    if job is None:
        return False
    print(f"worker {os.getpid()} claimed job {job['id']}", flush=True)
    try:
        execute(job["kind"], job["payload"])
    except Exception:
        finish_job(job["id"], "failed")
    else:
        finish_job(job["id"], "succeeded")
    return True
