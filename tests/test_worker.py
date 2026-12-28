from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect
from jobqueue.worker.claim import claim_next_job

client = TestClient(app)


def add_job(headers):
    response = client.post("/jobs", json={"kind": "sleep"}, headers=headers)
    return response.json()["id"]


def test_empty_queue_gives_nothing():
    assert claim_next_job() is None


def test_claims_oldest_first_and_marks_it_running(login_headers):
    headers = login_headers("worker@example.com")
    first = add_job(headers)
    second = add_job(headers)

    assert claim_next_job()["id"] == first
    status = client.get(f"/jobs/{first}", headers=headers).json()["status"]
    assert status == "running"
    assert claim_next_job()["id"] == second
    assert claim_next_job() is None


def test_skips_a_job_locked_by_someone_else(login_headers):
    headers = login_headers("worker@example.com")
    first = add_job(headers)
    second = add_job(headers)

    with connect() as other:
        other.execute("SELECT id FROM jobs WHERE id = %s FOR UPDATE", (first,))
        assert claim_next_job()["id"] == second
