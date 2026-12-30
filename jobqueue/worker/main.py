import logging
import signal
import time

from jobqueue.core.logs import configure_logging
from jobqueue.worker.process import process_next_job
from jobqueue.worker.recovery import requeue_stale_jobs

logger = logging.getLogger("jobqueue.worker.main")

stopping = False


def request_stop(signum, frame):
    # Only set the flag: logging is not safe inside a signal handler.
    global stopping
    stopping = True


def run(should_stop, idle_seconds=1.0, recovery_seconds=10.0):
    next_recovery = time.monotonic()
    while not should_stop():
        if time.monotonic() >= next_recovery:
            for job_id in requeue_stale_jobs():
                logger.info("stale_job_recovered", extra={"job_id": job_id})
            next_recovery = time.monotonic() + recovery_seconds
        if not process_next_job():
            time.sleep(idle_seconds)


def main():
    configure_logging()
    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    logger.info("worker_started")
    run(lambda: stopping)
    logger.info("worker_stopped")


if __name__ == "__main__":
    main()
