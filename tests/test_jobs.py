import pytest
from fastapi.testclient import TestClient

from jobqueue.api.main import app

@pytest.fixture(autouse=True)
def logged_in(login_headers):
    client.headers.update(login_headers("user@example.com"))

client = TestClient(app)


def test_create_job_returns_input():
    response = client.post("/jobs", json={"kind": "sleep", "seconds": 5})

    assert response.status_code == 201
    body = response.json()
    assert body["kind"] == "sleep"
    assert body["seconds"] == 5
    assert body["status"] == "queued"


def test_create_job_defaults_seconds():
    response = client.post("/jobs", json={"kind": "fail"})

    assert response.status_code == 201
    assert response.json()["seconds"] == 1


def test_create_job_rejects_unknown_kind():
    response = client.post("/jobs", json={"kind": "dance"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "kind"]


def test_create_job_rejects_too_many_seconds():
    response = client.post("/jobs", json={"kind": "sleep", "seconds": 61})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "seconds"]


@pytest.mark.parametrize("seconds", [0, 60])
def test_create_job_accepts_boundary_seconds(seconds):
    response = client.post("/jobs", json={"kind": "sleep", "seconds": seconds})

    assert response.status_code == 201
    assert response.json()["seconds"] == seconds


def test_create_job_rejects_negative_seconds():
    response = client.post("/jobs", json={"kind": "sleep", "seconds": -1})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "seconds"]


def test_get_job_returns_created_job():
    created = client.post("/jobs", json={"kind": "sleep"}).json()

    response = client.get(f"/jobs/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_missing_job_returns_404():
    response = client.get("/jobs/999999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Job not found"}


def test_get_job_rejects_non_integer_id():
    response = client.get("/jobs/abc")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "job_id"]
