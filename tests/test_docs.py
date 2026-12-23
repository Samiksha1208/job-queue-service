from fastapi.testclient import TestClient

from jobqueue.api.main import app

client = TestClient(app)


def test_openapi_shows_title_and_version():
    info = client.get("/openapi.json").json()["info"]

    assert info["title"] == "Job Queue Service"
    assert info["version"] == "0.1.0"
