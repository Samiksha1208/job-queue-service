from itertools import count
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Job Queue Service", version="0.1.0")
jobs = {}
job_ids = count(1)


class JobRequest(BaseModel):
    kind: Literal["sleep", "fail"]
    seconds: int = Field(default=1, ge=0, le=60)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/jobs", status_code=201)
async def create_job(job: JobRequest):
    job_id = next(job_ids)
    jobs[job_id] = {"id": job_id, "status": "queued", **job.model_dump()}
    return jobs[job_id]


@app.get("/jobs/{job_id}")
async def get_job(job_id: int):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs[job_id]
