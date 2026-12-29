from uuid import uuid4

from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect
from jobqueue.worker.claim import claim_next_job
from jobqueue.worker.process import finish_job

client = TestClient(app)


def add_job(headers):
    response = client.post(
        "/jobs", json={"kind": "sleep", "seconds": 0}, headers=headers
    )
    assert response.status_code == 201
    return response.json()["id"]


def read_job(job_id):
    with connect() as conn:
        return conn.execute(
            "SELECT status, attempts, heartbeat_at, claim_token "
            "FROM jobs WHERE id = %s",
            (job_id,),
        ).fetchone()


def test_claim_records_token_attempt_and_heartbeat(login_headers):
    job_id = add_job(login_headers("worker@example.com"))

    job = claim_next_job()

    row = read_job(job_id)
    assert row["attempts"] == 1
    assert row["heartbeat_at"] is not None
    assert row["claim_token"] is not None
    assert job["claim_token"] == row["claim_token"]


def test_only_the_current_claim_can_finish(login_headers):
    job_id = add_job(login_headers("worker@example.com"))
    job = claim_next_job()

    finish_job(job_id, "failed", uuid4())
    assert read_job(job_id)["status"] == "running"

    finish_job(job_id, "succeeded", job["claim_token"])
    assert read_job(job_id)["status"] == "succeeded"
