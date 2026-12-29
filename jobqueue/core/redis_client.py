import redis
from redis.backoff import NoBackoff
from redis.retry import Retry

redis_client = redis.Redis(
    host="127.0.0.1",
    port=6379,
    decode_responses=True,
    socket_connect_timeout=1.0,
    socket_timeout=1.0,
    retry=Retry(NoBackoff(), 0),  # 0 retries: fail fast
)
