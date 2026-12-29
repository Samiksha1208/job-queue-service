from fastapi.testclient import TestClient

from jobqueue.api import dependencies
from jobqueue.api.main import app

client = TestClient(app)
JOB = {"kind": "sleep", "seconds": 0}


def test_too_many_job_posts_get_429(login_headers, monkeypatch):
    monkeypatch.setattr(dependencies, "JOB_RATE_CAPACITY", 2)
    monkeypatch.setattr(dependencies, "JOB_RATE_PER_SECOND", 0.01)
    headers = login_headers("a@example.com")
    for _ in range(2):
        assert client.post("/jobs", json=JOB, headers=headers).status_code == 201

    response = client.post("/jobs", json=JOB, headers=headers)

    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) >= 1


def test_each_user_has_their_own_bucket(login_headers, monkeypatch):
    monkeypatch.setattr(dependencies, "JOB_RATE_CAPACITY", 1)
    monkeypatch.setattr(dependencies, "JOB_RATE_PER_SECOND", 0.01)
    first = login_headers("a@example.com")
    second = login_headers("b@example.com")

    assert client.post("/jobs", json=JOB, headers=first).status_code == 201
    assert client.post("/jobs", json=JOB, headers=first).status_code == 429
    assert client.post("/jobs", json=JOB, headers=second).status_code == 201
