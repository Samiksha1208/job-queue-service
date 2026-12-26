from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect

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
