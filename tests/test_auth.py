from sqlalchemy import select

from app.models import User
from app.security import COOKIE_NAME
from tests.conftest import PASSWORD, register


def assert_error(response, status_code: int, code: str) -> dict:
    assert response.status_code == status_code
    error = response.json()["error"]
    assert error["code"] == code
    assert error["message"]
    return error


def test_register_logs_the_user_in(client):
    response = register(client)

    assert response.status_code == 201
    assert response.json()["email"] == "ana@example.com"
    assert "password_hash" not in response.json()
    assert client.get("/api/auth/me").json()["email"] == "ana@example.com"


def test_session_cookie_is_http_only_and_lasts_seven_days(client):
    response = register(client)

    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{COOKIE_NAME}=")
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Max-Age=604800" in cookie


def test_password_is_stored_as_argon2_hash(client, session_factory):
    register(client)

    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == "ana@example.com"))
    assert user.password_hash.startswith("$argon2")
    assert PASSWORD not in user.password_hash


def test_register_twice_with_same_email_is_a_conflict(client):
    register(client)

    response = register(client, email="ANA@example.com")

    assert_error(response, 409, "email_taken")


def test_register_validates_input(client):
    response = register(client, email="not-an-email", password="short")

    error = assert_error(response, 422, "validation_error")
    assert {field["field"] for field in error["fields"]} == {"email", "password"}


def test_login_with_correct_password(make_client, client):
    register(client)
    other = make_client()

    response = other.post(
        "/api/auth/login", json={"email": "Ana@Example.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    assert other.get("/api/auth/me").status_code == 200


def test_login_with_wrong_password_or_unknown_email_gives_same_error(client):
    register(client)

    wrong_password = client.post(
        "/api/auth/login", json={"email": "ana@example.com", "password": "wrong-password"}
    )
    unknown_email = client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD}
    )

    assert assert_error(wrong_password, 401, "invalid_credentials") == assert_error(
        unknown_email, 401, "invalid_credentials"
    )


def test_me_without_session_is_unauthorised(client):
    assert_error(client.get("/api/auth/me"), 401, "not_authenticated")


def test_me_with_tampered_token_is_unauthorised(client):
    client.cookies.set(COOKIE_NAME, "not.a.jwt")

    assert_error(client.get("/api/auth/me"), 401, "not_authenticated")


def test_logout_ends_the_session(client):
    register(client)

    response = client.post("/api/auth/logout")

    assert response.status_code == 204
    assert_error(client.get("/api/auth/me"), 401, "not_authenticated")


def test_logout_works_without_a_session(client):
    assert client.post("/api/auth/logout").status_code == 204
