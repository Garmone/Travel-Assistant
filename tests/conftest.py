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

from app.db import Base, get_db, get_session_factory, make_engine  # noqa: E402
from app.llm import get_llm_client  # noqa: E402
from app.llm.fake import FakeClient  # noqa: E402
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
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    app.dependency_overrides[get_llm_client] = lambda: FakeClient(delay=0)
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


TRIP = {
    "title": "Lisbon long weekend",
    "destination": "Lisbon, Portugal",
    "start_date": "2027-03-12",
    "end_date": "2027-03-15",
}


@pytest.fixture
def ana(client):
    register(client, email="ana@example.com")
    return client


@pytest.fixture
def ben(make_client):
    other = make_client()
    register(other, email="ben@example.com")
    return other


def create_trip(client, **changes):
    response = client.post("/api/trips", json=TRIP | changes)
    assert response.status_code == 201, response.json()
    return response.json()
