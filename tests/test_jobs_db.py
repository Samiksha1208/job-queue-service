from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect

client = TestClient(app)


def test_created_job_is_stored_in_database():
    response = client.post("/jobs", json={"kind": "sleep", "seconds": 5})

    with connect() as conn:
        row = conn.execute(
            "SELECT kind, payload FROM jobs WHERE id = %s",
            (response.json()["id"],),
        ).fetchone()

    assert row == {"kind": "sleep", "payload": {"seconds": 5}}