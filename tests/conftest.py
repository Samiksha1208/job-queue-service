import pytest

from jobqueue.db.connection import connect


@pytest.fixture(autouse=True)
def clean_test_database(monkeypatch):
    monkeypatch.setenv("POSTGRES_DB", "jobqueue_test")
    with connect() as conn:
        row = conn.execute("SELECT current_database() AS name").fetchone()
        assert row["name"].endswith("_test")
        conn.execute("TRUNCATE jobs, users RESTART IDENTITY")