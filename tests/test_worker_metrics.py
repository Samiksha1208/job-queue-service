from prometheus_client import REGISTRY

from jobqueue.worker import process


class FakeConnection:
    def __init__(self, row):
        self.row = row

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params):
        return self

    def fetchone(self):
        return self.row


def fake_database(monkeypatch, row):
    monkeypatch.setattr(process, "connect", lambda: FakeConnection(row))
    monkeypatch.setattr(process, "invalidate_job", lambda *args: None)


def processed(outcome):
    value = REGISTRY.get_sample_value(
        "jobqueue_jobs_processed_total", {"outcome": outcome}
    )
    return value or 0


def test_success_is_counted(monkeypatch):
    fake_database(monkeypatch, {"user_id": 1})
    before = processed("succeeded")

    process.finish_job(5, "succeeded", "t")

    assert processed("succeeded") == before + 1


def test_failure_is_counted_by_new_status(monkeypatch):
    fake_database(monkeypatch, {"user_id": 1, "status": "retrying"})
    before = processed("retrying")

    process.fail_job(5, "t", 1)

    assert processed("retrying") == before + 1


def test_stale_result_is_counted(monkeypatch):
    fake_database(monkeypatch, None)
    before = processed("stale")

    process.finish_job(5, "succeeded", "t")

    assert processed("stale") == before + 1
