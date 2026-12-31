from typing import Annotated, Literal
from fastapi import FastAPI, HTTPException, Request,Depends,Header,Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb
from pydantic import BaseModel, EmailStr, Field
from jobqueue.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from jobqueue.core.logs import configure_logging
from jobqueue.core.job_cache import cache_job, get_cached_job
from jobqueue.api.dependencies import get_current_user, limit_job_creation
from jobqueue.db.connection import connect
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from jobqueue.core.metrics import JOBS_SUBMITTED, clear_job_counts, set_job_counts
import logging
from psycopg import OperationalError

configure_logging()

logger = logging.getLogger(__name__)

app = FastAPI(title="Job Queue Service", version="0.1.0")

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"type": e["type"], "loc": e["loc"], "msg": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})

class JobRequest(BaseModel):
    kind: Literal["sleep", "fail"]
    seconds: int = Field(default=1, ge=0, le=60)


class UserRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)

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


@app.get("/metrics", include_in_schema=False)
def metrics():
    try:
        with connect() as conn:
            rows = conn.execute(
                "SELECT status, count(*) FROM jobs GROUP BY status"
            ).fetchall()
    except OperationalError:
        logger.warning("job_counts_unavailable", exc_info=True)
        clear_job_counts()
    else:
        set_job_counts(rows)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/users", status_code=201)
def create_user(user: UserRequest):
    password_hash = hash_password(user.password)
    try:
        with connect() as conn:
            row = conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (%s, %s) "
                "RETURNING id, email",
                (user.email, password_hash),
            ).fetchone()
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="Email already registered")
    return row


@app.post("/login")
def login(credentials: LoginRequest):
    with connect() as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE lower(email) = lower(%s)",
            (credentials.email,),
        ).fetchone()
    stored_hash = row["password_hash"] if row else DUMMY_HASH
    valid = verify_password(credentials.password, stored_hash)
    if row is None or not valid:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"access_token": create_access_token(row["id"]), "token_type": "bearer"}


@app.get("/users/me")
def read_current_user(user: Annotated[dict, Depends(get_current_user)]):
    return user


@app.post("/jobs", status_code=201, responses={429: {"description": "Too many requests"}})
def create_job(
    job: JobRequest,
    user: Annotated[dict, Depends(limit_job_creation)],
    idempotency_key: Annotated[str | None, Header(min_length=1, max_length=255)] = None,
):
    payload = {"seconds": job.seconds}
    try:
        with connect() as conn:
            row = conn.execute(
                "INSERT INTO jobs (kind, payload, user_id, idempotency_key) "
                "VALUES (%s, %s, %s, %s) "
                "RETURNING id, status, kind, payload",
                (job.kind, Jsonb(payload), user["id"], idempotency_key),
            ).fetchone()
    except UniqueViolation:
        with connect() as conn:
            row = conn.execute(
                "SELECT id, status, kind, payload FROM jobs "
                "WHERE user_id = %s AND idempotency_key = %s",
                (user["id"], idempotency_key),
            ).fetchone()
        if row["kind"] != job.kind or row["payload"] != payload:
            raise HTTPException(
                status_code=422,
                detail="Idempotency-Key was already used with a different request",
            )
        else:
            JOBS_SUBMITTED.labels(kind=job.kind).inc()
    return to_response(row)


@app.get("/jobs")
def list_jobs(
    user: Annotated[dict, Depends(get_current_user)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[int | None, Query(ge=1)] = None,
):
    sql = "SELECT id, status, kind, payload FROM jobs WHERE user_id = %s "
    params = [user["id"]]
    if cursor is not None:
        sql += "AND id < %s "
        params.append(cursor)
    sql += "ORDER BY id DESC LIMIT %s"
    params.append(limit + 1)

    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()

    page = rows[:limit]
    next_cursor = page[-1]["id"] if len(rows) > limit else None
    return {"items": [to_response(row) for row in page], "next_cursor": next_cursor}


@app.get("/jobs/{job_id}")
def get_job(job_id: int, user: Annotated[dict, Depends(get_current_user)]):
    cached = get_cached_job(user["id"], job_id)
    if cached is not None:
        return cached
    with connect() as conn:
        row = conn.execute(
            "SELECT id, status, kind, payload FROM jobs "
            "WHERE id = %s AND user_id = %s",
            (job_id, user["id"]),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job = to_response(row)
    cache_job(user["id"], job_id, job)
    return job
