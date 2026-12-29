import pytest

from jobqueue.worker.backoff import retry_delay


@pytest.mark.parametrize(
    "attempts, longest", [(1, 10), (2, 20), (3, 40), (10, 300)]
)
def test_delay_grows_and_is_capped(attempts, longest):
    for _ in range(100):
        delay = retry_delay(attempts)
        assert longest / 2 <= delay <= longest


def test_delay_is_jittered():
    delays = {retry_delay(3) for _ in range(20)}
    assert len(delays) > 1