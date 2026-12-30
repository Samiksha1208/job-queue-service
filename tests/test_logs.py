import io
import json
import logging

from jobqueue.core.logs import JsonFormatter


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
