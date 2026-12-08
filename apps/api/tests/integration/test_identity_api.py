import os
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from reqai.api.dependencies import get_session
from reqai.infrastructure.database import Base
from reqai.infrastructure.settings import Settings
from reqai.main import create_app

pytestmark = pytest.mark.integration
TEST_SECRET = "integration-only-signing-secret-not-for-production"
ISSUER = "https://reqai-test.supabase.co/auth/v1"


@pytest.fixture
def client():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.fail("TEST_DATABASE_URL must point to an isolated PostgreSQL database")
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    settings = Settings(
        _env_file=None,
        database_url=database_url,
        supabase_jwt_issuer=ISSUER,
        supabase_jwt_audience="authenticated",
        supabase_jwt_algorithms="HS256",
        supabase_jwt_secret=TEST_SECRET,
    )
    app = create_app(settings)

    def override_session():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(engine)
    engine.dispose()


def make_token(email: str = "member@example.com", *, expired: bool = False) -> str:
    now = datetime.now(UTC)
    expires_at = now - timedelta(minutes=1) if expired else now + timedelta(minutes=5)
    return jwt.encode(
        {
            "sub": "integration-user-1",
            "email": email,
            "iss": ISSUER,
            "aud": "authenticated",
            "iat": now,
            "exp": expires_at,
        },
        TEST_SECRET,
        algorithm="HS256",
    )


def test_me_requires_token_and_returns_verified_profile(client: TestClient) -> None:
    unauthenticated = client.get("/v1/me")
    assert unauthenticated.status_code == 401
    assert unauthenticated.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"

    for token in ("not-a-jwt", make_token(expired=True)):
        rejected = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})
        assert rejected.status_code == 401
        assert rejected.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"

    response = client.get(
        "/v1/me",
        headers={"Authorization": f"Bearer {make_token('USER@example.com')}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == "integration-user-1"
    assert response.json()["email"] == "user@example.com"


def test_me_reuses_user_record_and_updates_verified_email(client: TestClient) -> None:
    first = client.get("/v1/me", headers={"Authorization": f"Bearer {make_token()}"})
    second = client.get(
        "/v1/me",
        headers={"Authorization": f"Bearer {make_token('updated@example.com')}"},
    )

    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert second.json()["email"] == "updated@example.com"


def test_health_and_readiness(client: TestClient) -> None:
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json() == {"status": "ready"}

