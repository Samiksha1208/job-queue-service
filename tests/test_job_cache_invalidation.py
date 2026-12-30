from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError

from jobqueue.api.main import app
from jobqueue.core.redis_client import redis_client
from jobqueue.db.connection import connect
from jobqueue.worker.claim import claim_next_job
from jobqueue.worker.process import fail_job, finish_job, process_next_job
from jobqueue.worker.recovery import requeue_stale_jobs

client = TestClient(app)


def create_job(headers):
    body = {"kind": "sleep", "seconds": 0}
    return client.post("/jobs", json=body, headers=headers).json()["id"]


def read_status(job_id, headers):
    return client.get(f"/jobs/{job_id}", headers=headers).json()["status"]


def test_claim_invalidates(login_headers):
    headers = login_headers("a@example.com")
    job_id = create_job(headers)
    assert read_status(job_id, headers) == "queued"

    claim_next_job()

    assert read_status(job_id, headers) == "running"


def test_finish_invalidates(login_headers):
    headers = login_headers("a@example.com")
    job_id = create_job(headers)
    job = claim_next_job()
    assert read_status(job_id, headers) == "running"

    finish_job(job["id"], "succeeded", job["claim_token"])

    assert read_status(job_id, headers) == "succeeded"


def test_fail_invalidates(login_headers):
    headers = login_headers("a@example.com")
    job_id = create_job(headers)
    job = claim_next_job()
    assert read_status(job_id, headers) == "running"

    fail_job(job["id"], job["claim_token"], job["attempts"])

    assert read_status(job_id, headers) == "retrying"


def test_recovery_invalidates(login_headers):
    headers = login_headers("a@example.com")
    job_id = create_job(headers)
    claim_next_job()
    assert read_status(job_id, headers) == "running"
    with connect() as conn:
        conn.execute("UPDATE jobs SET heartbeat_at = now() - interval '1 hour'")

    requeue_stale_jobs()

    assert read_status(job_id, headers) == "retrying"


def test_worker_survives_redis_being_down(login_headers, monkeypatch):
    headers = login_headers("a@example.com")
    job_id = create_job(headers)

    def broken_delete(*keys):
        raise RedisConnectionError("Redis is down")

    monkeypatch.setattr(redis_client, "delete", broken_delete)

    assert process_next_job() is True
    assert read_status(job_id, headers) == "succeeded"
