import pytest
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb

from jobqueue.db.connection import connect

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
