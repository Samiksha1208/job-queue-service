import pytest
from fastapi.testclient import TestClient

from jobqueue.api.main import app

client = TestClient(app)


def test_create_job_returns_input():
    response = client.post("/jobs", json={"kind": "sleep", "seconds": 5})

    assert response.status_code == 200
    assert response.json() == {"kind": "sleep", "seconds": 5}


def test_create_job_defaults_seconds():
    response = client.post("/jobs", json={"kind": "fail"})

    assert response.status_code == 200
    assert response.json() == {"kind": "fail", "seconds": 1}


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

    assert response.status_code == 200
    assert response.json()["seconds"] == seconds


def test_create_job_rejects_negative_seconds():
    response = client.post("/jobs", json={"kind": "sleep", "seconds": -1})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "seconds"]
