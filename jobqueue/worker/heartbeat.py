import logging
import threading
from contextlib import contextmanager

from jobqueue.db.connection import connect

HEARTBEAT_SECONDS = 5.0

logger = logging.getLogger(__name__)


def send_heartbeat(job_id, claim_token):
    with connect() as conn:
        cursor = conn.execute(
            "UPDATE jobs SET heartbeat_at = now(), updated_at = now() "
            "WHERE id = %s AND status = 'running' AND claim_token = %s",
            (job_id, claim_token),
        )
        return cursor.rowcount == 1


@contextmanager
def keep_alive(job_id, claim_token, interval=HEARTBEAT_SECONDS):
    done = threading.Event()

    def beat():
        while not done.wait(interval):
            try:
                send_heartbeat(job_id, claim_token)
            except Exception:
                logger.warning(
                    "heartbeat_failed",
                    extra={"job_id": job_id},
                    exc_info=True,
                )

    thread = threading.Thread(target=beat, daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()
