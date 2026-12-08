from typing import Any

import jwt
from jwt import PyJWKClient
from jwt.exceptions import InvalidTokenError, PyJWKClientConnectionError, PyJWKClientError

from reqai.domain.identity import VerifiedIdentity
from reqai.infrastructure.settings import Settings


class InvalidToken(Exception):
    """The supplied bearer token could not be verified."""


class AuthenticationUnavailable(Exception):
    """The verification provider is not configured or cannot be reached."""


class SupabaseJwtVerifier:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._jwks_client = (
            PyJWKClient(settings.supabase_jwks_url, cache_jwk_set=True)
            if settings.supabase_jwks_url
            else None
        )

    def verify(self, token: str) -> VerifiedIdentity:
        if not self.settings.supabase_jwt_issuer:
            raise AuthenticationUnavailable("JWT issuer is not configured")

        try:
            header = jwt.get_unverified_header(token)
            algorithm = header.get("alg")
            if algorithm not in self.settings.allowed_jwt_algorithms:
                raise InvalidToken("Unsupported JWT algorithm")

            if algorithm == "HS256":
                secret = self.settings.supabase_jwt_secret
                if secret is None:
                    raise AuthenticationUnavailable("HS256 verification key is not configured")
                key: Any = secret.get_secret_value()
            else:
                if self._jwks_client is None:
                    raise AuthenticationUnavailable("Supabase JWKS URL is not configured")
                key = self._jwks_client.get_signing_key_from_jwt(token).key

            claims = jwt.decode(
                token,
                key,
                algorithms=[algorithm],
                audience=self.settings.supabase_jwt_audience,
                issuer=self.settings.supabase_jwt_issuer,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except AuthenticationUnavailable:
            raise
        except PyJWKClientConnectionError as exc:
            raise AuthenticationUnavailable("Supabase signing keys are unavailable") from exc
        except (InvalidTokenError, PyJWKClientError, ValueError, TypeError) as exc:
            raise InvalidToken("Token verification failed") from exc

        subject = claims.get("sub")
        email = claims.get("email")
        if (
            not isinstance(subject, str)
            or not subject
            or not isinstance(email, str)
            or not email.strip()
        ):
            raise InvalidToken("Required identity claims are missing")
        return VerifiedIdentity(subject=subject, email_normalized=email.strip().casefold())

