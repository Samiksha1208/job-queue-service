from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect
from jobqueue.worker.process import process_next_job

client = TestClient(app)


def add_failing_job(headers):
    response = client.post(
        "/jobs", json={"kind": "fail", "seconds": 0}, headers=headers
    )
    assert response.status_code == 201
    return response.json()["id"]


def read_job(job_id):
    with connect() as conn:
        return conn.execute(
            "SELECT status, attempts, run_at > now() AS waiting "
            "FROM jobs WHERE id = %s",
            (job_id,),
        ).fetchone()


def make_due(job_id):
    with connect() as conn:
        conn.execute("UPDATE jobs SET run_at = now() WHERE id = %s", (job_id,))


def test_failed_job_waits_for_a_retry(login_headers):
    job_id = add_failing_job(login_headers("worker@example.com"))

    assert process_next_job() is True

    row = read_job(job_id)
    assert row["status"] == "retrying"
    assert row["attempts"] == 1
    assert row["waiting"] is True
    assert process_next_job() is False


def test_job_is_dead_after_last_attempt(login_headers):
    job_id = add_failing_job(login_headers("worker@example.com"))

    for _ in range(3):
        make_due(job_id)
        assert process_next_job() is True

    row = read_job(job_id)
    assert row["status"] == "dead"
    assert row["attempts"] == 3
    make_due(job_id)
    assert process_next_job() is False
