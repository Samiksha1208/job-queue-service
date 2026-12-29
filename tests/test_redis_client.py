from jobqueue.core.redis_client import redis_client


def test_redis_client_reaches_server():
    assert redis_client.ping() is True
