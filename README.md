# Job Queue Service

A reliable background job queue with a REST API, built from scratch to learn backend engineering.

## Status
Work in progress. The API has `GET /health`, `POST /jobs` and `GET /jobs/{id}`. Jobs are kept in memory, so they are lost on restart, and nothing runs them yet.

## Planned design
- The API stores each job in PostgreSQL and replies immediately with a job ID.
- Separate worker processes claim and run the jobs.
- Users check progress with GET /jobs/{id}.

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
- To use the variables from `.env` in your shell: `set -a; . ./.env; set +a`
- After a reboot the container is stopped. Start the existing container with `docker start jobqueue-db`. Do not run `docker run` again, because the name is already taken.

## Database migrations

With the database container running, the virtual environment active and
dependencies installed (`pip install -r requirements.txt`), run:

```bash
set -a; . ./.env; set +a
alembic upgrade head
```

Check the current revision with `alembic current`.

## Run the API

The database is not needed yet. First create the virtual environment and install the dependencies (step 1 of the local database section).

From the project folder, start the development server:

```bash
source .venv/bin/activate
fastapi dev jobqueue/api/main.py
```

In a second terminal, check that it responds:

```bash
curl -i http://127.0.0.1:8000/health
```

Expect `200 OK` and `{"status":"ok"}`. The generated API docs are at http://127.0.0.1:8000/docs. Press Ctrl+C to stop the server.

To create a job, send a request while the server is running:

```bash
curl -i -X POST http://127.0.0.1:8000/jobs -H "Content-Type: application/json" -d '{"kind":"sleep","seconds":5}'
```

`kind` must be `sleep` or `fail`. `seconds` is optional (default 1) and must be from 0 to 60. Invalid input returns `422`. Success returns `201` with the job and its `id`.

To fetch a job, use its `id`. For example, for job 1:

```bash
curl -i http://127.0.0.1:8000/jobs/1
```

An unknown `id` returns `404`.

## Run the tests

From the project folder, with the virtual environment activated:

```bash
python -m pytest
```

No running server or database is needed.
