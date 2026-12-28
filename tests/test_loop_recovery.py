from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect
from jobqueue.worker.claim import claim_next_job
from jobqueue.worker.main import run

client = TestClient(app)


def test_worker_loop_recovers_a_stale_job(login_headers):
    headers = login_headers("worker@example.com")
    client.post("/jobs", json={"kind": "sleep", "seconds": 0}, headers=headers)
    job = claim_next_job()
    with connect() as conn:
        conn.execute(
            "UPDATE jobs SET heartbeat_at = now() - interval '1 hour' "
            "WHERE id = %s",
            (job["id"],),
        )
    turns = iter([False, True])

    run(lambda: next(turns), idle_seconds=0)

    with connect() as conn:
        row = conn.execute(
            "SELECT status, attempts FROM jobs WHERE id = %s", (job["id"],)
        ).fetchone()
    assert row == {"status": "succeeded", "attempts": 2}
