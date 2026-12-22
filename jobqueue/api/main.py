from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class JobRequest(BaseModel):
    kind: Literal["sleep", "fail"]
    seconds: int = Field(default=1, ge=0, le=60)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/jobs")
async def create_job(job: JobRequest):
    return job
