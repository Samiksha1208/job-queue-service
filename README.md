# Job Queue Service

A reliable background job queue with a REST API, built from scratch to learn backend engineering.

## Status
Work in progress. Setup only, no application code yet.

## Planned design
- The API stores each job in PostgreSQL and replies immediately with a job ID.
- Separate worker processes claim and run the jobs.
- Users check progress with GET /jobs/{id}.

## Planned tech
Python, FastAPI, PostgreSQL, Redis, Docker.
