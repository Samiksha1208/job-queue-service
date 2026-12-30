import pytest
from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.core.redis_client import redis_client
from jobqueue.db.connection import connect


@pytest.fixture(autouse=True)
def clean_test_database(monkeypatch):
    monkeypatch.setenv("POSTGRES_DB", "jobqueue_test")
    with connect() as conn:
        row = conn.execute("SELECT current_database() AS name").fetchone()
        assert row["name"].endswith("_test")
        conn.execute("TRUNCATE jobs, users RESTART IDENTITY")
    for prefix in ("ratelimit", "jobcache"):
        for key in redis_client.scan_iter(f"{prefix}:{row['name']}:*"):
            redis_client.delete(key)


@pytest.fixture
def login_headers():
    client = TestClient(app)

    def make_headers(email: str) -> dict:
        credentials = {"email": email, "password": "a-test-password"}
        client.post("/users", json=credentials)
        token = client.post("/login", json=credentials).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return make_headers
