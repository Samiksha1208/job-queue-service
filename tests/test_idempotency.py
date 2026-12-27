import pytest
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb
import time
from concurrent.futures import ThreadPoolExecutor
from jobqueue.db.connection import connect
from fastapi.testclient import TestClient

from jobqueue.api.main import app

client = TestClient(app)

INSERT = (
    "INSERT INTO jobs (kind, payload, user_id, idempotency_key) "
    "VALUES (%s, %s, %s, %s)"
)


def new_user_id(login_headers) -> int:
    login_headers("owner@example.com")
    with connect() as conn:
        return conn.execute("SELECT id FROM users").fetchone()["id"]


def test_database_rejects_repeated_key(login_headers):
    values = ("sleep", Jsonb({"seconds": 1}), new_user_id(login_headers), "key-1")
    with pytest.raises(UniqueViolation):
        with connect() as conn:
            conn.execute(INSERT, values)
            conn.execute(INSERT, values)


def test_database_allows_many_jobs_without_key(login_headers):
    values = ("sleep", Jsonb({"seconds": 1}), new_user_id(login_headers), None)
    with connect() as conn:
        conn.execute(INSERT, values)
        conn.execute(INSERT, values)
        row = conn.execute("SELECT count(*) AS total FROM jobs").fetchone()
    assert row["total"] == 2

def submit(headers, key, body):
    return client.post("/jobs", json=body, headers={**headers, "Idempotency-Key": key})


def test_retry_with_same_key_returns_same_job(login_headers):
    headers = login_headers("owner@example.com")
    first = submit(headers, "key-1", {"kind": "sleep"})
    second = submit(headers, "key-1", {"kind": "sleep"})
    assert first.status_code == second.status_code == 201
    assert second.json() == first.json()


def test_same_key_with_different_body_is_rejected(login_headers):
    headers = login_headers("owner@example.com")
    submit(headers, "key-1", {"kind": "sleep"})
    response = submit(headers, "key-1", {"kind": "fail"})
    assert response.status_code == 422


def test_users_can_use_the_same_key(login_headers):
    first = submit(login_headers("a@example.com"), "key-1", {"kind": "sleep"})
    second = submit(login_headers("b@example.com"), "key-1", {"kind": "sleep"})
    assert first.json()["id"] != second.json()["id"]


def test_too_long_key_is_rejected(login_headers):
    headers = login_headers("owner@example.com")
    response = submit(headers, "x" * 256, {"kind": "sleep"})
    assert response.status_code == 422

def test_request_waits_for_uncommitted_insert(login_headers):
    headers = login_headers("owner@example.com")
    with connect() as conn:
        user_id = conn.execute("SELECT id FROM users").fetchone()["id"]

    first = connect()
    try:
        values = ("sleep", Jsonb({"seconds": 1}), user_id, "key-1")
        first_id = first.execute(INSERT + " RETURNING id", values).fetchone()["id"]
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(submit, headers, "key-1", {"kind": "sleep"})
            time.sleep(1)
            was_waiting = not future.done()
            first.commit()
            response = future.result(timeout=10)
    finally:
        first.close()

    assert was_waiting
    assert response.status_code == 201
    assert response.json()["id"] == first_id
