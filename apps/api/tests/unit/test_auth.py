from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pydantic import SecretStr

from reqai.infrastructure.settings import Settings
from reqai.infrastructure.supabase_jwt import (
    AuthenticationUnavailable,
    InvalidToken,
    SupabaseJwtVerifier,
)

TEST_SECRET = "test-only-signing-secret-that-is-not-used-outside-tests"
ISSUER = "https://reqai-test.supabase.co/auth/v1"


def configured_verifier() -> SupabaseJwtVerifier:
    settings = Settings(
        _env_file=None,
        supabase_jwt_issuer=ISSUER,
        supabase_jwt_audience="authenticated",
        supabase_jwt_algorithms="HS256",
        supabase_jwt_secret=SecretStr(TEST_SECRET),
    )
    return SupabaseJwtVerifier(settings)


def make_token(**overrides: object) -> str:
    now = datetime.now(UTC)
    claims: dict[str, object] = {
        "sub": "user-123",
        "email": "  TEST@EXAMPLE.COM ",
        "iss": ISSUER,
        "aud": "authenticated",
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    claims.update(overrides)
    return jwt.encode(claims, TEST_SECRET, algorithm="HS256")


def test_verifies_identity_and_normalizes_email() -> None:
    identity = configured_verifier().verify(make_token())

    assert identity.subject == "user-123"
    assert identity.email_normalized == "test@example.com"


@pytest.mark.parametrize(
    "overrides",
    [
        {"exp": datetime.now(UTC) - timedelta(minutes=1)},
        {"iss": "https://wrong.example/auth/v1"},
        {"aud": "other"},
        {"email": " "},
    ],
)
def test_rejects_invalid_claims(overrides: dict[str, object]) -> None:
    with pytest.raises(InvalidToken):
        configured_verifier().verify(make_token(**overrides))


def test_rejects_invalid_signature() -> None:
    token = jwt.encode(
        {
            "sub": "user-123",
            "email": "test@example.com",
            "iss": ISSUER,
            "aud": "authenticated",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        "wrong-test-signing-secret-that-is-long-enough",
        algorithm="HS256",
    )

    with pytest.raises(InvalidToken):
        configured_verifier().verify(token)


def test_rejects_algorithm_outside_allowlist() -> None:
    token = jwt.encode(
        {
            "sub": "user-123",
            "email": "test@example.com",
            "iss": ISSUER,
            "aud": "authenticated",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        TEST_SECRET,
        algorithm="HS384",
    )

    with pytest.raises(InvalidToken):
        configured_verifier().verify(token)


def test_reports_unavailable_when_issuer_is_not_configured() -> None:
    verifier = SupabaseJwtVerifier(Settings(_env_file=None))

    with pytest.raises(AuthenticationUnavailable, match="issuer is not configured"):
        verifier.verify("not-a-jwt")

