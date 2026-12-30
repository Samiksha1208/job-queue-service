from typing import Annotated
import os
import logging

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from jobqueue.core.rate_limit import take_token
from jobqueue.core.security import decode_access_token
from jobqueue.db.connection import connect

from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

bearer = HTTPBearer()


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
) -> dict:
    try:
        user_id = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise unauthorized()
    with connect() as conn:
        row = conn.execute(
            "SELECT id, email FROM users WHERE id = %s", (user_id,)
        ).fetchone()
    if row is None:
        raise unauthorized()
    return row


JOB_RATE_CAPACITY = 10
JOB_RATE_PER_SECOND = 1


def limit_job_creation(user: Annotated[dict, Depends(get_current_user)]) -> dict:
    key = f"ratelimit:{os.environ['POSTGRES_DB']}:jobs:{user['id']}"
    try:
        allowed, retry_after = take_token(key, JOB_RATE_CAPACITY, JOB_RATE_PER_SECOND)
    except RedisError:
        logger.warning(
            "rate_limiter_unavailable",
            extra={"user_id": user["id"]},
            exc_info=True,
        )
        return user
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests",
            headers={"Retry-After": str(retry_after)},
        )
    return user
