import signal
import time

from jobqueue.worker.process import process_next_job
from jobqueue.worker.recovery import requeue_stale_jobs

stopping = False


def request_stop(signum, frame):
    global stopping
    stopping = True
    print("Stop requested; will exit after any current job", flush=True)


def run(should_stop, idle_seconds=1.0, recovery_seconds=10.0):
    next_recovery = time.monotonic()
    while not should_stop():
        if time.monotonic() >= next_recovery:
            for job_id in requeue_stale_jobs():
                print(f"recovered stale job {job_id}", flush=True)
            next_recovery = time.monotonic() + recovery_seconds
        if not process_next_job():
            time.sleep(idle_seconds)


def main():
    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    print("Worker started", flush=True)
    run(lambda: stopping)
    print("Worker stopped", flush=True)


if __name__ == "__main__":
    main()
