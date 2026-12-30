from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError

from jobqueue.api.main import app
from jobqueue.core.redis_client import redis_client

client = TestClient(app)


def test_jobs_work_without_redis(login_headers, monkeypatch):
    headers = login_headers("a@example.com")

    def fail(*args, **kwargs):
        raise RedisConnectionError("Redis is down")

    monkeypatch.setattr(redis_client, "execute_command", fail)

    body = {"kind": "sleep", "seconds": 0}
    created = client.post("/jobs", json=body, headers=headers)
    assert created.status_code == 201
    job_id = created.json()["id"]
    assert client.get(f"/jobs/{job_id}", headers=headers).status_code == 200
