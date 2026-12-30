import json
import os

from redis.exceptions import RedisError
from jobqueue.core.redis_client import redis_client

CACHE_TTL_SECONDS = 30


def job_cache_key(user_id, job_id) -> str:
    return f"jobcache:{os.environ['POSTGRES_DB']}:{user_id}:{job_id}"


def get_cached_job(user_id, job_id) -> dict | None:
    try:
        value = redis_client.get(job_cache_key(user_id, job_id))
    except RedisError as error:
        print(f"cache read failed for job {job_id}: {error}", flush=True)
        return None
    return None if value is None else json.loads(value)


def cache_job(user_id, job_id, job: dict) -> None:
    key = job_cache_key(user_id, job_id)
    try:
        redis_client.set(key, json.dumps(job), ex=CACHE_TTL_SECONDS)
    except RedisError as error:
        print(f"cache write failed for job {job_id}: {error}", flush=True)


def invalidate_job(user_id, job_id) -> None:
    try:
        redis_client.delete(job_cache_key(user_id, job_id))
    except RedisError as error:
        print(f"cache invalidation failed for job {job_id}: {error}", flush=True)
