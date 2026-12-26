from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from jobqueue.core.settings import secret_key

ALGORITHM = "HS256"
TOKEN_MINUTES = 30

_hasher = PasswordHash.recommended()
DUMMY_HASH = _hasher.hash("dummy-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _hasher.verify(password, password_hash)


def create_access_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires}, secret_key(), algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> int:
    claims = jwt.decode(
        token,
        secret_key(),
        algorithms=[ALGORITHM],
        options={"require": ["exp", "sub"]},
    )
    return int(claims["sub"])
