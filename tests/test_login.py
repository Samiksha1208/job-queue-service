import jwt
from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.core.settings import secret_key

client = TestClient(app)


def register():
    client.post("/users", json={"email": "sam@example.com", "password": "correct-horse"})


def login(email="sam@example.com", password="correct-horse"):
    return client.post("/login", json={"email": email, "password": password})


def test_login_returns_token_for_the_user():
    register()
    response = login()
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    claims = jwt.decode(
        response.json()["access_token"], secret_key(), algorithms=["HS256"]
    )
    assert claims["sub"] == "1"
    assert "exp" in claims


def test_login_ignores_email_case():
    register()
    assert login(email="SAM@example.com").status_code == 200


def test_wrong_password_returns_401():
    register()
    assert login(password="wrong-password").status_code == 401


def test_unknown_email_looks_like_wrong_password():
    register()
    unknown = login(email="nobody@example.com")
    wrong = login(password="wrong-password")
    assert unknown.status_code == 401
    assert unknown.json() == wrong.json()
