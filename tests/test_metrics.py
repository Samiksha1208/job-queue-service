from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from jobqueue.api.main import app
from psycopg import OperationalError

from jobqueue.api import main as api_main

client = TestClient(app)


def submitted(kind):
    value = REGISTRY.get_sample_value(
        "jobqueue_jobs_submitted_total", {"kind": kind}
    )
    return value or 0


def test_metrics_endpoint_returns_text():
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")


def test_new_job_is_counted_once(login_headers):
    headers = {**login_headers("a@example.com"), "Idempotency-Key": "metrics-key"}
    body = {"kind": "sleep", "seconds": 0}
    before = submitted("sleep")

    assert client.post("/jobs", json=body, headers=headers).status_code == 201
    assert client.post("/jobs", json=body, headers=headers).status_code == 201

    assert submitted("sleep") == before + 1
    assert "jobqueue_jobs_submitted_total" in client.get("/metrics").text


def queued_jobs():
    client.get("/metrics")
    return REGISTRY.get_sample_value("jobqueue_jobs", {"status": "queued"})


def test_job_counts_come_from_the_database(login_headers):
    headers = login_headers("a@example.com")
    assert queued_jobs() == 0

    client.post("/jobs", json={"kind": "sleep", "seconds": 0}, headers=headers)

    assert queued_jobs() == 1


def test_metrics_survive_a_database_outage(monkeypatch):
    client.get("/metrics")

    def broken():
        raise OperationalError("fake-secret")

    monkeypatch.setattr(api_main, "connect", broken)
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "jobqueue_jobs{" not in response.text
    assert "python_info" in response.text
