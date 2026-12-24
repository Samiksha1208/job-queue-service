from typing import Literal

from fastapi import FastAPI, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from jobqueue.db.connection import connect

app = FastAPI(title="Job Queue Service", version="0.1.0")


class JobRequest(BaseModel):
    kind: Literal["sleep", "fail"]
    seconds: int = Field(default=1, ge=0, le=60)


def to_response(row: dict) -> dict:
    return {
        "id": row["id"],
        "status": row["status"],
        "kind": row["kind"],
        "seconds": row["payload"]["seconds"],
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/jobs", status_code=201)
def create_job(job: JobRequest):
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO jobs (kind, payload) VALUES (%s, %s) "
            "RETURNING id, status, kind, payload",
            (job.kind, Jsonb({"seconds": job.seconds})),
        ).fetchone()
    return to_response(row)


@app.get("/jobs/{job_id}")
def get_job(job_id: int):
    with connect() as conn:
        row = conn.execute(
            "SELECT id, status, kind, payload FROM jobs WHERE id = %s",
            (job_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return to_response(row)