import pytest
from fastapi.testclient import TestClient

from jobqueue.api.main import app

client = TestClient(app)


def create_jobs(headers, count):
    return [
        client.post("/jobs", json={"kind": "sleep"}, headers=headers).json()["id"]
        for _ in range(count)
    ]


def get_page(headers, **params):
    body = client.get("/jobs", params=params, headers=headers).json()
    return [job["id"] for job in body["items"]], body["next_cursor"]


def test_list_requires_login():
    assert client.get("/jobs").status_code == 401


def test_list_pages_newest_first(login_headers):
    headers = login_headers("owner@example.com")
    ids = create_jobs(headers, 5)
    assert get_page(headers, limit=2) == ([ids[4], ids[3]], ids[3])
    assert get_page(headers, limit=2, cursor=ids[3]) == ([ids[2], ids[1]], ids[1])
    assert get_page(headers, limit=2, cursor=ids[1]) == ([ids[0]], None)


def test_list_shows_only_own_jobs(login_headers):
    owner = login_headers("owner@example.com")
    other = login_headers("other@example.com")
    mine = create_jobs(owner, 2)
    create_jobs(other, 1)
    assert get_page(owner) == ([mine[1], mine[0]], None)


def test_full_last_page_has_no_next_cursor(login_headers):
    headers = login_headers("owner@example.com")
    ids = create_jobs(headers, 2)
    assert get_page(headers, limit=2) == ([ids[1], ids[0]], None)


@pytest.mark.parametrize("limit", [0, 101])
def test_list_rejects_bad_limit(login_headers, limit):
    headers = login_headers("owner@example.com")
    response = client.get("/jobs", params={"limit": limit}, headers=headers)
    assert response.status_code == 422
