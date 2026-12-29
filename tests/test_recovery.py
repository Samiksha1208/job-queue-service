from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect
from jobqueue.worker.claim import claim_next_job
from jobqueue.worker.process import finish_job
from jobqueue.worker.recovery import requeue_stale_jobs

client = TestClient(app)


def claim_job(headers):
    response = client.post(
        "/jobs", json={"kind": "sleep", "seconds": 0}, headers=headers
    )
    assert response.status_code == 201
    return claim_next_job()


def change_job(sql, job_id):
    with connect() as conn:
        conn.execute(sql, (job_id,))


def make_stale(job_id):
    change_job(
        "UPDATE jobs SET heartbeat_at = now() - interval '1 hour' "
        "WHERE id = %s",
        job_id,
    )


def read_job(job_id):
    with connect() as conn:
        return conn.execute(
            "SELECT status, claim_token FROM jobs WHERE id = %s", (job_id,)
        ).fetchone()


def test_stale_job_is_requeued_for_another_claim(login_headers):
    first = claim_job(login_headers("worker@example.com"))
    make_stale(first["id"])

    assert requeue_stale_jobs() == [first["id"]]
    assert read_job(first["id"]) == {"status": "retrying", "claim_token": None}

    second = claim_next_job()
    assert second["id"] == first["id"]
    assert second["attempts"] == 2

    finish_job(first["id"], "succeeded", first["claim_token"])
    assert read_job(first["id"])["status"] == "running"


def test_job_with_a_fresh_heartbeat_is_left_alone(login_headers):
    job = claim_job(login_headers("worker@example.com"))

    assert requeue_stale_jobs() == []
    assert read_job(job["id"])["status"] == "running"


def test_stale_job_on_its_last_attempt_is_dead(login_headers):
    job = claim_job(login_headers("worker@example.com"))
    change_job("UPDATE jobs SET max_attempts = 1 WHERE id = %s", job["id"])
    make_stale(job["id"])

    requeue_stale_jobs()

    assert read_job(job["id"])["status"] == "dead"
    assert claim_next_job() is None
