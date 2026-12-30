import io
import json
import logging
import time
from contextlib import contextmanager

from jobqueue.core.logs import JsonFormatter
from jobqueue.worker import heartbeat, process
from jobqueue.worker import main as worker_main


@contextmanager
def captured_logs(name):
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger(name)
    old_level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        yield stream
    finally:
        logger.removeHandler(handler)
        logger.setLevel(old_level)


def first_line(stream):
    return json.loads(stream.getvalue().splitlines()[0])


def test_recovered_job_is_logged_as_json(monkeypatch):
    monkeypatch.setattr(worker_main, "requeue_stale_jobs", lambda: [7])
    monkeypatch.setattr(worker_main, "process_next_job", lambda: False)
    stops = iter([False, True])

    with captured_logs("jobqueue.worker.main") as stream:
        worker_main.run(lambda: next(stops), idle_seconds=0)

    line = first_line(stream)
    assert line["event"] == "stale_job_recovered"
    assert line["job_id"] == 7


def test_claimed_job_is_logged(monkeypatch):
    job = {"id": 5, "claim_token": "t", "kind": "sleep",
           "payload": {"seconds": 0}, "attempts": 1}
    monkeypatch.setattr(process, "claim_next_job", lambda: job)
    monkeypatch.setattr(process, "finish_job", lambda *args: None)

    with captured_logs("jobqueue.worker.process") as stream:
        process.process_next_job()

    line = first_line(stream)
    assert line["event"] == "job_claimed"
    assert line["job_id"] == 5
    assert line["attempts"] == 1


def test_heartbeat_failure_logs_only_the_error_type(monkeypatch):
    def broken(job_id, claim_token):
        raise RuntimeError("fake-secret")

    monkeypatch.setattr(heartbeat, "send_heartbeat", broken)

    with captured_logs("jobqueue.worker.heartbeat") as stream:
        with heartbeat.keep_alive(1, "t", 0.01):
            time.sleep(0.2)

    line = first_line(stream)
    assert line["event"] == "heartbeat_failed"
    assert line["job_id"] == 1
    assert line["error_type"] == "RuntimeError"
    assert "fake-secret" not in stream.getvalue()
