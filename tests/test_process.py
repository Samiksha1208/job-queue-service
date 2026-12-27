from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.worker.process import process_next_job

client = TestClient(app)


def run_one(headers, kind):
    body = {"kind": kind, "seconds": 0}
    job_id = client.post("/jobs", json=body, headers=headers).json()["id"]
    assert process_next_job() is True
    return client.get(f"/jobs/{job_id}", headers=headers).json()["status"]


def test_nothing_to_process():
    assert process_next_job() is False


def test_sleep_job_succeeds(login_headers):
    headers = login_headers("worker@example.com")
    assert run_one(headers, "sleep") == "succeeded"


def test_fail_job_is_marked_failed_and_not_run_again(login_headers):
    headers = login_headers("worker@example.com")
    assert run_one(headers, "fail") == "failed"
    assert process_next_job() is False
