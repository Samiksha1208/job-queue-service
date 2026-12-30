import json
import logging
import os

from redis.exceptions import RedisError

from jobqueue.core.redis_client import redis_client

CACHE_TTL_SECONDS = 30

logger = logging.getLogger(__name__)


def job_cache_key(user_id, job_id) -> str:
    return f"jobcache:{os.environ['POSTGRES_DB']}:{user_id}:{job_id}"


def log_cache_failure(event, user_id, job_id) -> None:
    logger.warning(
        event, extra={"user_id": user_id, "job_id": job_id}, exc_info=True
    )


def get_cached_job(user_id, job_id) -> dict | None:
    try:
        value = redis_client.get(job_cache_key(user_id, job_id))
    except RedisError:
        log_cache_failure("cache_read_failed", user_id, job_id)
        return None
    return None if value is None else json.loads(value)


def cache_job(user_id, job_id, job: dict) -> None:
    key = job_cache_key(user_id, job_id)
    try:
        redis_client.set(key, json.dumps(job), ex=CACHE_TTL_SECONDS)
    except RedisError:
        log_cache_failure("cache_write_failed", user_id, job_id)


def invalidate_job(user_id, job_id) -> None:
    try:
        redis_client.delete(job_cache_key(user_id, job_id))
    except RedisError:
        log_cache_failure("cache_invalidation_failed", user_id, job_id)
