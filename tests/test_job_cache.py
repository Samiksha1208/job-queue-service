from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.core.job_cache import job_cache_key
from jobqueue.core.redis_client import redis_client
from jobqueue.db.connection import connect

client = TestClient(app)


def create_job(headers):
    body = {"kind": "sleep", "seconds": 0}
    return client.post("/jobs", json=body, headers=headers).json()["id"]


def test_second_read_comes_from_the_cache(login_headers):
    headers = login_headers("a@example.com")
    job_id = create_job(headers)
    first = client.get(f"/jobs/{job_id}", headers=headers).json()
    with connect() as conn:  # change the database behind the cache's back
        conn.execute("UPDATE jobs SET status = 'succeeded' WHERE id = %s", (job_id,))

    second = client.get(f"/jobs/{job_id}", headers=headers).json()

    assert second == first


def test_cached_job_has_an_expiry(login_headers):
    headers = login_headers("a@example.com")
    user_id = client.get("/users/me", headers=headers).json()["id"]
    job_id = create_job(headers)
    client.get(f"/jobs/{job_id}", headers=headers)

    assert 0 < redis_client.ttl(job_cache_key(user_id, job_id)) <= 30


def test_cache_does_not_leak_to_another_user(login_headers):
    owner = login_headers("a@example.com")
    other = login_headers("b@example.com")
    job_id = create_job(owner)
    client.get(f"/jobs/{job_id}", headers=owner)

    assert client.get(f"/jobs/{job_id}", headers=other).status_code == 404
