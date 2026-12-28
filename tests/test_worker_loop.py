from fastapi.testclient import TestClient

from jobqueue.api.main import app
from jobqueue.worker import main as worker

client = TestClient(app)


def test_processes_jobs_until_told_to_stop(login_headers):
    headers = login_headers("worker@example.com")
    body = {"kind": "sleep", "seconds": 0}
    ids = [client.post("/jobs", json=body, headers=headers).json()["id"]
           for _ in range(3)]
    answers = iter([False, False, True])

    worker.run(lambda: next(answers), idle_seconds=0)

    statuses = [client.get(f"/jobs/{i}", headers=headers).json()["status"]
                for i in ids]
    assert statuses == ["succeeded", "succeeded", "queued"]


def test_waits_when_the_queue_is_empty(monkeypatch):
    naps = []
    monkeypatch.setattr(worker.time, "sleep", naps.append)
    answers = iter([False, True])

    worker.run(lambda: next(answers), idle_seconds=0.5)

    assert naps == [0.5]
