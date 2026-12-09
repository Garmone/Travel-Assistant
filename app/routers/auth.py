from fastapi import APIRouter, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import DbSession
from app.errors import ApiError
from app.models import User
from app.schemas import LoginIn, RegisterIn, UserOut
from app.security import (
    CurrentUser,
    clear_session_cookie,
    hash_password,
    set_session_cookie,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_TAKEN = ApiError(409, "email_taken", "An account with this email already exists.")


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def register(body: RegisterIn, response: Response, db: DbSession) -> User:
    """Create an account and log it in."""
    if db.scalar(select(User).where(User.email == body.email)) is not None:
        raise EMAIL_TAKEN
    user = User(email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Two registrations with the same email at the same moment.
        db.rollback()
        raise EMAIL_TAKEN from None
    set_session_cookie(response, user.id)
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: DbSession) -> User:
    """Check the credentials and set the session cookie."""
    user = db.scalar(select(User).where(User.email == body.email))
    if not verify_password(body.password, user.password_hash if user else None):
        raise ApiError(401, "invalid_credentials", "Wrong email or password.")
    set_session_cookie(response, user.id)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """Clear the session cookie. Works even if the session has already expired."""
    clear_session_cookie(response)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    """The logged-in user."""
    return user
