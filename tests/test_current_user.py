from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.core.settings import secret_key

client = TestClient(app)


def make_token(sub="1", minutes=5, key=None):
    exp = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({"sub": sub, "exp": exp}, key or secret_key(), algorithm="HS256")


def register():
    client.post("/users", json={"email": "sam@example.com", "password": "correct-horse"})


def get_me(token):
    return client.get("/users/me", headers={"Authorization": f"Bearer {token}"})


def test_me_returns_logged_in_user():
    register()
    response = client.post(
        "/login", json={"email": "sam@example.com", "password": "correct-horse"}
    )
    me = get_me(response.json()["access_token"])
    assert me.status_code == 200
    assert me.json() == {"id": 1, "email": "sam@example.com"}


def test_me_without_token_returns_401():
    assert client.get("/users/me").status_code == 401


def test_me_with_garbage_token_returns_401():
    assert get_me("not-a-token").status_code == 401


def test_me_with_expired_token_returns_401():
    register()
    assert get_me(make_token(minutes=-1)).status_code == 401


def test_me_with_other_key_returns_401():
    register()
    assert get_me(make_token(key="x" * 64)).status_code == 401


def test_me_with_no_expiry_returns_401():
    register()
    token = jwt.encode({"sub": "1"}, secret_key(), algorithm="HS256")
    assert get_me(token).status_code == 401


def test_me_for_unknown_user_returns_401():
    assert get_me(make_token(sub="999")).status_code == 401
