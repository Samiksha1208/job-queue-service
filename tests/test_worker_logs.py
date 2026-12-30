import io
import json
import logging

from jobqueue.core.logs import JsonFormatter
from jobqueue.worker import main as worker_main


def test_recovered_job_is_logged_as_json(monkeypatch):
    monkeypatch.setattr(worker_main, "requeue_stale_jobs", lambda: [7])
    monkeypatch.setattr(worker_main, "process_next_job", lambda: False)
    stops = iter([False, True])
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("jobqueue.worker.main")
    old_level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        worker_main.run(lambda: next(stops), idle_seconds=0)
    finally:
        logger.removeHandler(handler)
        logger.setLevel(old_level)

    line = json.loads(stream.getvalue())
    assert line["event"] == "stale_job_recovered"
    assert line["job_id"] == 7
