"""Sign in with Google: OpenID Connect with state, nonce and PKCE.

https://developers.google.com/identity/openid-connect/openid-connect
"""

import logging
from base64 import urlsafe_b64encode
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx2
import jwt

from app.core.settings import get_settings

logger = logging.getLogger(__name__)

AUTHORIZATION_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105  (an address)
KEYS_URL = "https://www.googleapis.com/oauth2/v3/certs"
ISSUERS = ("https://accounts.google.com", "accounts.google.com")
SCOPES = "openid email profile"
ALGORITHM = "RS256"
TIMEOUT_SECONDS = 10
# Our clock and Google's are never exactly equal: a token issued "in a second" is still valid.
CLOCK_SKEW_SECONDS = 60


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str
    email: str
    email_verified: bool
    name: str


class GoogleError(Exception):
    """The sign-in could not be completed or could not be trusted."""


class SigningKeys(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> Any: ...


class GoogleClient:
    def __init__(
        self, client_id: str, client_secret: str, redirect_uri: str, keys: SigningKeys
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._redirect_uri = redirect_uri
        self._keys = keys

    def authorization_url(self, *, state: str, nonce: str, code_verifier: str) -> str:
        challenge = urlsafe_b64encode(sha256(code_verifier.encode()).digest()).rstrip(b"=")
        query = urlencode(
            {
                "client_id": self._client_id,
                "redirect_uri": self._redirect_uri,
                "response_type": "code",
                "scope": SCOPES,
                "state": state,
                "nonce": nonce,
                "code_challenge": challenge.decode(),
                "code_challenge_method": "S256",
            }
        )
        return f"{AUTHORIZATION_URL}?{query}"

    def exchange(self, *, code: str, code_verifier: str, nonce: str) -> GoogleIdentity:
        try:
            response = httpx2.post(
                TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "code_verifier": code_verifier,
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "redirect_uri": self._redirect_uri,
                },
                timeout=TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            id_token = response.json()["id_token"]
        except (httpx2.HTTPError, KeyError, ValueError) as error:
            logger.warning("Google code exchange failed: %s", type(error).__name__)
            raise GoogleError from error
        return self.verify(id_token, nonce=nonce)

    def verify(self, id_token: str, *, nonce: str) -> GoogleIdentity:
        """Checks signature, issuer, audience, expiry and nonce."""
        try:
            key = self._keys.get_signing_key_from_jwt(id_token)
            claims = jwt.decode(
                id_token,
                key.key,
                algorithms=[ALGORITHM],
                audience=self._client_id,
                leeway=CLOCK_SKEW_SECONDS,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except jwt.PyJWTError as error:
            logger.warning("Google ID token rejected: %s", type(error).__name__)
            raise GoogleError from error
        if claims["iss"] not in ISSUERS or claims.get("nonce") != nonce or "email" not in claims:
            logger.warning("Google ID token rejected: unexpected claims")
            raise GoogleError
        return GoogleIdentity(
            subject=claims["sub"],
            email=claims["email"],
            email_verified=claims.get("email_verified") is True,
            name=claims.get("name", ""),
        )


@lru_cache
def get_google_client() -> GoogleClient | None:
    """None while the credentials are not configured: the button is then not offered."""
    settings = get_settings()
    secret = settings.google_client_secret.get_secret_value()
    if not settings.google_client_id or not secret:
        return None
    return GoogleClient(
        settings.google_client_id,
        secret,
        f"{str(settings.site_url).rstrip('/')}/ingresar/google/callback",
        jwt.PyJWKClient(KEYS_URL, timeout=TIMEOUT_SECONDS),
    )
