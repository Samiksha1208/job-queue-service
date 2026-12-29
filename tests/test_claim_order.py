from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect
from jobqueue.worker.claim import claim_next_job

client = TestClient(app)


def add_job(headers):
    response = client.post(
        "/jobs", json={"kind": "sleep", "seconds": 0}, headers=headers
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_job_due_longest_is_claimed_first(login_headers):
    headers = login_headers("worker@example.com")
    old_id = add_job(headers)
    new_id = add_job(headers)
    with connect() as conn:
        conn.execute(
            "UPDATE jobs SET status = 'retrying', run_at = now() WHERE id = %s",
            (old_id,),
        )

    assert claim_next_job()["id"] == new_id
    assert claim_next_job()["id"] == old_id
