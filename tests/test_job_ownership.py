from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect
import pytest
from psycopg.errors import NotNullViolation
from psycopg.types.json import Jsonb

client = TestClient(app)


def test_create_job_requires_login():
    response = client.post("/jobs", json={"kind": "sleep"})
    assert response.status_code == 401


def test_created_job_belongs_to_logged_in_user(login_headers):
    headers = login_headers("owner@example.com")
    response = client.post("/jobs", json={"kind": "sleep"}, headers=headers)
    with connect() as conn:
        row = conn.execute(
            "SELECT users.email FROM jobs "
            "JOIN users ON users.id = jobs.user_id "
            "WHERE jobs.id = %s",
            (response.json()["id"],),
        ).fetchone()
    assert row == {"email": "owner@example.com"}

def test_get_job_requires_login():
    response = client.get("/jobs/1")
    assert response.status_code == 401


def test_owner_can_read_own_job(login_headers):
    headers = login_headers("owner@example.com")
    job = client.post("/jobs", json={"kind": "sleep"}, headers=headers).json()
    response = client.get(f"/jobs/{job['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json() == job


def test_other_user_cannot_read_job(login_headers):
    owner = login_headers("owner@example.com")
    other = login_headers("other@example.com")
    job = client.post("/jobs", json={"kind": "sleep"}, headers=owner).json()
    response = client.get(f"/jobs/{job['id']}", headers=other)
    assert response.status_code == 404
    assert response.json() == {"detail": "Job not found"}


def test_database_rejects_job_without_owner():
    with pytest.raises(NotNullViolation):
        with connect() as conn:
            conn.execute(
                "INSERT INTO jobs (kind, payload) VALUES (%s, %s)",
                ("sleep", Jsonb({"seconds": 1})),
            )
