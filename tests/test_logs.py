import io
import json
import logging

from jobqueue.core.logs import JsonFormatter, configure_logging


def test_log_line_is_json_with_only_allowed_fields():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("test_logs")
    logger.addHandler(handler)
    try:
        logger.warning("job_claimed", extra={"job_id": 7, "password": "fake-secret"})
    finally:
        logger.removeHandler(handler)

    line = json.loads(stream.getvalue())
    assert line["event"] == "job_claimed"
    assert line["level"] == "WARNING"
    assert line["job_id"] == 7
    assert "ts" in line
    assert "password" not in line


def test_configure_logging_writes_info_once_even_if_called_twice():
    logger = logging.getLogger("jobqueue")
    old_handlers = logger.handlers[:]
    old_level = logger.level
    old_propagate = logger.propagate
    stream = io.StringIO()
    try:
        configure_logging(stream)
        configure_logging(stream)
        logging.getLogger("jobqueue.worker").info("worker_started")
        lines = stream.getvalue().splitlines()
    finally:
        logger.handlers[:] = old_handlers
        logger.setLevel(old_level)
        logger.propagate = old_propagate

    assert len(lines) == 1
    assert json.loads(lines[0])["logger"] == "jobqueue.worker"
