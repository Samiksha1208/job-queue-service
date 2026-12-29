import time
from uuid import uuid4

from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect
from jobqueue.worker import process
from jobqueue.worker.claim import claim_next_job
from jobqueue.worker.heartbeat import keep_alive, send_heartbeat

client = TestClient(app)


def claim_stale_job(headers):
    response = client.post(
        "/jobs", json={"kind": "sleep", "seconds": 0}, headers=headers
    )
    assert response.status_code == 201
    job = claim_next_job()
    with connect() as conn:
        conn.execute(
            "UPDATE jobs SET heartbeat_at = now() - interval '1 hour' "
            "WHERE id = %s",
            (job["id"],),
        )
    return job


def is_fresh(job_id):
    with connect() as conn:
        row = conn.execute(
            "SELECT heartbeat_at > now() - interval '1 minute' AS fresh "
            "FROM jobs WHERE id = %s",
            (job_id,),
        ).fetchone()
    return row["fresh"]


def test_current_claim_can_send_a_heartbeat(login_headers):
    job = claim_stale_job(login_headers("worker@example.com"))

    assert send_heartbeat(job["id"], job["claim_token"]) is True
    assert is_fresh(job["id"])


def test_other_claim_cannot_send_a_heartbeat(login_headers):
    job = claim_stale_job(login_headers("worker@example.com"))

    assert send_heartbeat(job["id"], uuid4()) is False
    assert not is_fresh(job["id"])


def test_keep_alive_beats_while_the_block_runs(login_headers):
    job = claim_stale_job(login_headers("worker@example.com"))

    with keep_alive(job["id"], job["claim_token"], interval=0.05):
        deadline = time.monotonic() + 5
        while not is_fresh(job["id"]) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert is_fresh(job["id"])


def test_worker_heartbeats_while_the_job_runs(login_headers, monkeypatch):
    headers = login_headers("worker@example.com")
    client.post("/jobs", json={"kind": "sleep", "seconds": 0}, headers=headers)
    seen = []

    def slow_execute(kind, payload):
        with connect() as conn:
            job_id = conn.execute(
                "UPDATE jobs SET heartbeat_at = now() - interval '1 hour' "
                "WHERE status = 'running' RETURNING id"
            ).fetchone()["id"]
        deadline = time.monotonic() + 5
        while not is_fresh(job_id) and time.monotonic() < deadline:
            time.sleep(0.05)
        seen.append(is_fresh(job_id))

    monkeypatch.setattr(process, "execute", slow_execute)

    assert process.process_next_job(heartbeat_seconds=0.05) is True
    assert seen == [True]
