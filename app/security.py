from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, Response
from fastapi.security import APIKeyCookie
from pwdlib import PasswordHash

from app.config import get_settings
from app.db import DbSession
from app.errors import ApiError
from app.models import User

COOKIE_NAME = "session"
JWT_ALGORITHM = "HS256"

password_hasher = PasswordHash.recommended()  # Argon2
# Checked against when the email doesn't exist, so a login takes the same time
# whether or not the account exists.
DUMMY_HASH = password_hasher.hash("not-a-real-password")

session_cookie = APIKeyCookie(name=COOKIE_NAME, auto_error=False)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    return password_hasher.verify(password, password_hash or DUMMY_HASH) and bool(password_hash)


def create_token(user_id: int) -> str:
    settings = get_settings()
    expires = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": str(user_id), "exp": expires}
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def set_session_cookie(response: Response, user_id: int) -> None:
    settings = get_settings()
    response.set_cookie(
        COOKIE_NAME,
        create_token(user_id),
        max_age=settings.jwt_expire_minutes * 60,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        COOKIE_NAME, path="/", httponly=True, samesite="lax", secure=settings.cookie_secure
    )


def get_current_user(db: DbSession, token: Annotated[str | None, Depends(session_cookie)]) -> User:
    not_logged_in = ApiError(401, "not_authenticated", "Please log in.")
    if not token:
        raise not_logged_in
    try:
        payload = jwt.decode(token, get_settings().jwt_secret, algorithms=[JWT_ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise not_logged_in from None
    user = db.get(User, user_id)
    if user is None:
        raise not_logged_in
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
