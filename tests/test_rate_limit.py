import threading
import time
import uuid

from jobqueue.core.rate_limit import take_token


def new_key():
    return f"test:bucket:{uuid.uuid4()}"


def test_rejects_after_capacity_is_used():
    key = new_key()
    for _ in range(3):
        assert take_token(key, 3, 0.01) == (True, 0)
    allowed, retry_after = take_token(key, 3, 0.01)
    assert allowed is False
    assert 1 <= retry_after <= 100


def test_refills_over_time():
    key = new_key()
    assert take_token(key, 1, 2)[0] is True
    assert take_token(key, 1, 2)[0] is False
    time.sleep(0.6)
    assert take_token(key, 1, 2)[0] is True


def test_concurrent_requests_do_not_exceed_capacity():
    key = new_key()
    results = []
    start = threading.Barrier(20)

    def one_request():
        start.wait()
        results.append(take_token(key, 5, 0.01)[0])

    threads = [threading.Thread(target=one_request) for _ in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(results) == 20
    assert sum(results) == 5
