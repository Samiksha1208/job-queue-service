# Job Queue Service

A reliable background job queue with a REST API, built from scratch to learn backend engineering.

## Status
Work in progress. The API has `GET /health`, `POST /users`, `POST /login`, `GET /users/me`, `POST /jobs`, `GET /jobs` and `GET /jobs/{id}`. Users can register and log in. The job endpoints require a token, and users can see only their own jobs. Users and jobs are stored in PostgreSQL. `POST /jobs` is rate limited per user using Redis. Job status reads are cached in Redis. Separate worker processes run the jobs, retry failures and recover jobs from workers that stop responding. The API and workers write their own log messages as JSON.

## Design
- The API stores each job in PostgreSQL and replies immediately with a job ID.
- Separate worker processes claim and run the jobs.
- Users check progress with `GET /jobs/{id}`.
- The API and workers never call each other. PostgreSQL is the source of truth for jobs. Redis holds only disposable data: rate limits and cached job status.

## Planned tech
Python, FastAPI, PostgreSQL, Redis, Docker.

## Local database (development)

Requires Docker Engine and Python 3 (developed on 3.10). If your user is not in the `docker` group, put `sudo` before each `docker` command.

1. Create the virtual environment and install the dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

   If creating the virtual environment fails with an `ensurepip` error, install the venv package that the error message names, then run the command again.

2. Create your private settings file from the template and set a strong password in it. `.env` is ignored by Git and must never be committed:

   ```bash
   cp .env.example .env
   chmod 600 .env
   ```

   Set `SECRET_KEY` in `.env` to your own random value. This command prints one:

   ```bash
   python3 -c "import secrets; print(secrets.token_hex(32))"
   ```

3. Start PostgreSQL. The port is published on `127.0.0.1` only, so the database is reachable from this machine and not from the network. Data is kept in the named volume `jobqueue_pgdata`:

   ```bash
   docker run -d --name jobqueue-db \
     --env-file .env \
     -p 127.0.0.1:5432:5432 \
     -v jobqueue_pgdata:/var/lib/postgresql \
     postgres:18
   ```

4. Check that it accepts connections:

   ```bash
   docker exec jobqueue-db pg_isready -U jobqueue -d jobqueue
   ```

   Right after starting the container, this may print "no response" for a moment while PostgreSQL starts. Wait a few seconds and run it again.

Notes:
- The settings in `.env` are applied only the first time the volume is empty. Changing the password later does not change an existing database.
- Removing the container keeps the data. Running `docker volume rm jobqueue_pgdata` deletes the database permanently.
- After a reboot the container is stopped. Start the existing container with `docker start jobqueue-db`. Do not run `docker run` again, because the name is already taken.

## Database migrations

With the database container running and the virtual environment active:

```bash
set -a; . ./.env; set +a
alembic upgrade head
```

Check the current revision with `alembic current`.

Upgrading a database that already has jobs without an owner: run `alembic upgrade 0a39099fc2fa` first, set `user_id` on those jobs, then run `alembic upgrade head`. A new, empty database needs only `alembic upgrade head`.

## Run the API

The database must be running and migrated. From the project folder:

```bash
source .venv/bin/activate
set -a; . ./.env; set +a
fastapi dev jobqueue/api/main.py
```

In a second terminal, check that it responds:

```bash
curl -i http://127.0.0.1:8000/health
```

Expect `200 OK` and `{"status":"ok"}`. This does not check the database. The generated API docs are at http://127.0.0.1:8000/docs. Press Ctrl+C to stop the server.

To register a user:

```
curl -i -X POST http://127.0.0.1:8000/users -H "Content-Type: application/json" -d '{"email":"sam@example.com","password":"choose-your-own"}'
```

The password must be 8 to 128 characters and is stored only as an Argon2 hash. Success returns `201` with the `id` and `email`. A taken email (ignoring case) returns `409`, and invalid input returns `422`. Validation errors do not repeat the submitted values.

To log in (tokens last 30 minutes):

```bash
curl -i -X POST http://127.0.0.1:8000/login -H "Content-Type: application/json" -d '{"email":"sam@example.com","password":"choose-your-own"}'
```

A wrong email or password returns `401`. Success returns an `access_token`. Send it to see the current user, replacing `TOKEN`:

```bash
curl -i http://127.0.0.1:8000/users/me -H "Authorization: Bearer TOKEN"
```

The job endpoints require a token from `/login`. Without one they return `401`. Replace `TOKEN` in the commands below.

To create a job:

```bash
curl -i -X POST http://127.0.0.1:8000/jobs -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" -d '{"kind":"sleep","seconds":5}'
```

`kind` must be `sleep` or `fail`. `seconds` is optional (default 1) and must be from 0 to 60. Invalid input returns `422`. Success returns `201` with the job and its `id`.

To make retries safe, send an `Idempotency-Key` header. Create a new random value (1 to 255 characters) for each job you intend to create, and reuse it on every retry of that job:

```bash
curl -i -X POST http://127.0.0.1:8000/jobs -H "Authorization: Bearer TOKEN" -H "Idempotency-Key: REPLACE-WITH-RANDOM-VALUE" -H "Content-Type: application/json" -d '{"kind":"sleep","seconds":5}'
```

Repeating a key with the same job returns the existing job with `201` and its current status. Reusing it for a different job returns `422`. The header is optional, keys are separate for each user, and a key lasts as long as its job.

To fetch a job, use its `id`. For example, for job 1:

```bash
curl -i http://127.0.0.1:8000/jobs/1 -H "Authorization: Bearer TOKEN"
```

An unknown `id`, or a job that belongs to another user, returns `404`.

To list your jobs, newest first:

```bash
curl -i "http://127.0.0.1:8000/jobs?limit=20" -H "Authorization: Bearer TOKEN"
```

The response has `items` and `next_cursor`. To get the next page, repeat the request with `&cursor=` set to that value. When `next_cursor` is `null`, there are no more jobs. `limit` is optional (default 20) and must be from 1 to 100.

## Run a worker

With the database running, migrated and `.env` loaded, start a worker from the project folder:

```bash
python -m jobqueue.worker.main
```

You can run several workers at once. A worker claims the job that has been due longest, using `FOR UPDATE SKIP LOCKED` so two workers do not claim the same waiting job.

| Status | Meaning |
|---|---|
| `queued` | Waiting for its first run |
| `running` | Claimed by a worker |
| `succeeded` | Finished successfully |
| `retrying` | Waiting to run again after a failure or a lost worker |
| `dead` | All attempts used up; kept for inspection |

`failed` is allowed by the database but not currently used.

**Retries.** A job gets 3 attempts by default. After a failure it waits before the next one, using exponential backoff with jitter: a random delay between half the limit and the limit, where the limit starts at 10 seconds, doubles each time and is capped at 300 seconds.

**Recovery.** A worker sends a heartbeat every 5 seconds while running a job. If a job has no heartbeat for 30 seconds, a worker moves it to `retrying`, or to `dead` if it has no attempts left. Workers check for this when they start and then about every 10 seconds, between jobs.

**Delivery guarantee.** Delivery is at-least-once: a job can run more than once, for example if a worker dies after doing the work but before recording it. Real jobs must therefore be safe to repeat.

On Ctrl+C or `SIGTERM`, a worker finishes its current job and then exits.

Current limitations:

- The failure reason is not stored.
- A heartbeat shows that the worker process is alive, not that the job is progressing.
- Recovery waits while every worker is busy with a job.
- There is no handling for database outages.

## Redis: rate limiting and caching

Redis holds the rate-limit buckets and cached job status. Create the container once:

```
docker run -d --name jobqueue-redis -p 127.0.0.1:6379:6379 redis:8.12-alpine
```

After a reboot, start it with `docker start jobqueue-redis`.
The tests need Redis running too.

**Rate limiting.** `POST /jobs` is limited per user with a token bucket: a
burst of 10, refilling 1 token per second. Over the limit, the API returns 429
with a `Retry-After` header. A Lua script updates the bucket atomically.

**Caching.** `GET /jobs/{id}` results are cached per user for up to 30 seconds.
Workers delete the cached entry after committing a status change.

**If Redis is unreachable.** Job creation is allowed without rate limiting,
reads go to PostgreSQL, and warnings are logged.

Limitations:
- `/users` and `/login` are not limited.
- Repeats with the same `Idempotency-Key` also use tokens.
- A cached status can be stale for up to 30 seconds, because of a race or a failed delete.
- A hanging Redis, as opposed to a refused connection, has not been tested.
- Redis has no password and is for local use only.

## Logs

The API and the workers write their own log messages to stderr, one JSON
object per line. Every line has `ts` (UTC), `level`, `logger`, `event` and
`pid`.

| Event | Extra fields |
| --- | --- |
| `worker_started`, `worker_stopped`, `metrics_server_started` | none |
| `job_claimed` | `job_id`, `attempts` |
| `job_finished` | `job_id`, `status` |
| `job_failed` | `job_id`, `status`, `error_type` |
| `stale_result_ignored`, `stale_job_recovered` | `job_id` |
| `heartbeat_failed` | `job_id`, `error_type` |
| `cache_read_failed`, `cache_write_failed`, `cache_invalidation_failed` | `job_id`, `user_id`, `error_type` |
| `rate_limiter_unavailable` | `user_id`, `error_type` |
| `job_counts_unavailable` | `error_type` |

Limitations:

- Uvicorn's own request lines and uncaught tracebacks are still plain text.
- Only the error type is logged, not the message or traceback.
- Repeated failures are not rate limited, so an outage can flood the logs.
- There is no request ID, and logs are not collected or stored centrally.
- After Ctrl+C, the worker logs nothing until any current job has finished.

## Metrics

The API exposes Prometheus metrics at `GET /metrics`. A worker serves its own
when `WORKER_METRICS_PORT` is set, on `127.0.0.1` only:

```bash
WORKER_METRICS_PORT=9101 python -m jobqueue.worker.main
```

Give each worker a different port.

| Metric | Source | Meaning |
| --- | --- | --- |
| `jobqueue_jobs_submitted_total` | API | Jobs newly created, by `kind` |
| `jobqueue_jobs` | API | Jobs in PostgreSQL, by `status` |
| `jobqueue_jobs_processed_total` | Worker | Results handled, by `outcome` |

If PostgreSQL cannot be reached, the API leaves out the job counts and still
serves its other metrics.

Limitations:

- The endpoints have no authentication and must not be public.
- Counters reset when a process restarts.
- Jobs moved by stale-job recovery are not counted in `jobqueue_jobs_processed_total`.
- The job count query runs on every API scrape and its cost is not measured.
- A database that hangs, instead of refusing connections, is not tested.

### Run Prometheus

Prometheus collects the metrics every 5 seconds and keeps their history. Its
targets are listed in `monitoring/prometheus.yml`: the API on port 8000 and
workers on ports 9101 and 9102.

Create the container once, from the project folder:

```bash
docker run -d --name jobqueue-prometheus --network host \
  -v "$PWD/monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro" \
  -v jobqueue_promdata:/prometheus \
  prom/prometheus:v3.13.7 \
  --config.file=/etc/prometheus/prometheus.yml \
  --storage.tsdb.path=/prometheus \
  --web.listen-address=127.0.0.1:9090
```

Open http://127.0.0.1:9090/targets. A target is DOWN when nothing is listening
on its port. The query `up` shows 1 or 0 for each target.

After a reboot, start it with `docker start jobqueue-prometheus`. History is
kept in the volume `jobqueue_promdata`, for 15 days by default.

Limitations:

- This setup uses host networking and was run only with Docker Engine on Linux.
- The container can reach every service listening on this machine.
- No login is configured, so keep it listening on `127.0.0.1`.
- No alerts are configured.

## Run the tests

The tests use a separate database, `jobqueue_test`, and **delete all jobs and users in it**. The database and Redis containers must be running.

Create the test database once:

```bash
docker exec jobqueue-db psql -U jobqueue -d jobqueue -c "CREATE DATABASE jobqueue_test;"
```

Then, with the virtual environment active, apply the migrations and run the tests:

```bash
set -a; . ./.env; set +a
POSTGRES_DB=jobqueue_test alembic upgrade head
python -m pytest
```

Run the migration command again whenever a new migration is added. No running API server is needed.
