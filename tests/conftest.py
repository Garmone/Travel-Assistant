import os

# Set before the app is imported, so tests never read a developer's .env values.
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256-signing"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["COOKIE_SECURE"] = "false"
os.environ["LLM_PROVIDER"] = "fake"

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.db import Base, get_db, make_engine  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "correct-horse-battery"


@pytest.fixture
def session_factory() -> Iterator[sessionmaker[Session]]:
    # One in-memory database per test; StaticPool keeps it alive across connections.
    engine = make_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    def get_test_db() -> Iterator[Session]:
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_client(client: TestClient) -> Iterator:
    """Extra clients with their own cookie jar, sharing the same database."""
    extra = []

    def factory() -> TestClient:
        new_client = TestClient(app)
        extra.append(new_client)
        return new_client

    yield factory
    for extra_client in extra:
        extra_client.close()


def register(client: TestClient, email: str = "ana@example.com", password: str = PASSWORD):
    return client.post("/api/auth/register", json={"email": email, "password": password})
