from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.db.connection import connect

client = TestClient(app)


def register(email="sam@example.com", password="correct-horse"):
    return client.post("/users", json={"email": email, "password": password})


def test_register_returns_id_and_email_only():
    response = register()
    assert response.status_code == 201
    assert response.json() == {"id": 1, "email": "sam@example.com"}


def test_password_is_stored_hashed():
    register()
    with connect() as conn:
        row = conn.execute("SELECT password_hash FROM users").fetchone()
    assert row["password_hash"].startswith("$argon2id$")


def test_duplicate_email_in_other_case_returns_409():
    register("sam@example.com")
    response = register("SAM@example.com")
    assert response.status_code == 409


def test_short_password_returns_422():
    assert register(password="short").status_code == 422


def test_invalid_email_returns_422():
    assert register(email="not-an-email").status_code == 422

def test_validation_error_does_not_echo_password():
    response = client.post("/users", json={"password": "secret-value-123"})
    assert response.status_code == 422
    assert "secret-value-123" not in response.text
