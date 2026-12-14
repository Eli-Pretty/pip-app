"""Authentication: verify Clerk session tokens, then find (or create) the user.

Clerk handles sign-up and sign-in. The frontend sends the session token as
`Authorization: Bearer <token>`. We never see passwords; we only check the
token's signature against Clerk's public keys and read who it belongs to.
"""

from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import services
from app.config import get_settings
from app.db import get_session
from app.models import User


class AuthError(Exception):
    """The token is missing, expired, forged or not meant for this app."""


class TokenVerifier:
    def __init__(
        self,
        jwks_url: str | None = None,
        issuer: str | None = None,
        authorized_parties: tuple[str, ...] = (),
        jwk_client=None,
    ):
        # PyJWKClient downloads Clerk's public keys and caches them.
        # Tests pass in a stand-in client so no network is needed.
        self._jwk_client = jwk_client or jwt.PyJWKClient(jwks_url)
        self._issuer = issuer
        self._authorized_parties = authorized_parties

    def verify(self, token: str) -> dict:
        """Return the token's claims, or raise AuthError."""
        try:
            signing_key = self._jwk_client.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],  # pin the algorithm: never trust the header
                issuer=self._issuer,  # None means "do not check"
                options={"require": ["exp", "sub"]},
                leeway=10,  # tolerate a few seconds of clock drift
            )
        except jwt.PyJWTError as exc:
            raise AuthError(str(exc)) from exc

        # "azp" is the origin that requested the token. Clerk's docs say to
        # check it against your known origins when it is present.
        azp = claims.get("azp")
        if azp and self._authorized_parties and azp not in self._authorized_parties:
            raise AuthError("Token was issued to an unauthorized party")
        return claims


@lru_cache
def _build_verifier() -> TokenVerifier:
    settings = get_settings()
    if not settings.clerk_jwks_url:
        raise RuntimeError("CLERK_JWKS_URL is not configured")
    return TokenVerifier(
        jwks_url=settings.clerk_jwks_url,
        issuer=settings.clerk_issuer,
        authorized_parties=tuple(settings.clerk_authorized_parties),
    )


def get_verifier() -> TokenVerifier:
    """FastAPI dependency (tests replace it with a fake)."""
    try:
        return _build_verifier()
    except RuntimeError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Authentication is not configured"
        ) from exc


_bearer = HTTPBearer(auto_error=False)
_UNAUTHORIZED = {"WWW-Authenticate": "Bearer"}


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    verifier: TokenVerifier = Depends(get_verifier),
    session: Session = Depends(get_session),
) -> User:
    """FastAPI dependency: the signed-in user for this request."""
    if credentials is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Missing bearer token", _UNAUTHORIZED
        )
    try:
        claims = verifier.verify(credentials.credentials)
    except AuthError as exc:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Invalid token", _UNAUTHORIZED
        ) from exc
    return services.get_or_create_user(session, claims["sub"])
