import io
import json
import logging
from contextlib import contextmanager

from redis.exceptions import ConnectionError as RedisConnectionError

import jobqueue.api.main  # noqa: F401
from jobqueue.api import dependencies
from jobqueue.core import job_cache
from jobqueue.core.logs import JsonFormatter


@contextmanager
def captured_logs(name):
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger(name)
    logger.addHandler(handler)
    try:
        yield stream
    finally:
        logger.removeHandler(handler)


def fail(*args, **kwargs):
    raise RedisConnectionError("fake-secret")


def test_api_configures_json_logging():
    handlers = logging.getLogger("jobqueue").handlers
    assert any(isinstance(h.formatter, JsonFormatter) for h in handlers)


def test_cache_failures_are_logged(monkeypatch):
    monkeypatch.setattr(job_cache.redis_client, "execute_command", fail)

    with captured_logs("jobqueue.core.job_cache") as stream:
        job_cache.get_cached_job(1, 5)
        job_cache.cache_job(1, 5, {})
        job_cache.invalidate_job(1, 5)

    lines = [json.loads(text) for text in stream.getvalue().splitlines()]
    assert [line["event"] for line in lines] == [
        "cache_read_failed",
        "cache_write_failed",
        "cache_invalidation_failed",
    ]
    assert all(line["job_id"] == 5 for line in lines)
    assert all(line["error_type"] == "ConnectionError" for line in lines)
    assert "fake-secret" not in stream.getvalue()


def test_rate_limiter_failure_is_logged(monkeypatch):
    monkeypatch.setattr(dependencies, "take_token", fail)

    with captured_logs("jobqueue.api.dependencies") as stream:
        assert dependencies.limit_job_creation({"id": 3}) == {"id": 3}

    line = json.loads(stream.getvalue())
    assert line["event"] == "rate_limiter_unavailable"
    assert line["user_id"] == 3
    assert "fake-secret" not in stream.getvalue()
