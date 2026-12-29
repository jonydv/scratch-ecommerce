"""Google sign-in. The ID token checks use real signatures with a local key."""

from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from types import SimpleNamespace
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.integrations.google import GoogleClient, GoogleError, GoogleIdentity
from app.main import API_PREFIX
from app.modules.auth import google
from tests.helpers import EMAIL, PASSWORD, Outbox, log_in, me, post, register, verified_session

CLIENT_ID = "client-id"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class LocalKeys:
    def get_signing_key_from_jwt(self, token: str) -> Any:
        return SimpleNamespace(key=KEY.public_key())


def real_client() -> GoogleClient:
    return GoogleClient(CLIENT_ID, "secret", "http://localhost/callback", LocalKeys())


def id_token(key: rsa.RSAPrivateKey = KEY, **changes: object) -> str:
    now = datetime.now(UTC)
    claims = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": "1234",
        "email": EMAIL,
        "email_verified": True,
        "nonce": "nonce",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        **changes,
    }
    return jwt.encode(claims, key, algorithm="RS256")


def test_a_small_clock_difference_is_tolerated() -> None:
    ahead = datetime.now(UTC) + timedelta(seconds=30)

    assert real_client().verify(id_token(iat=ahead, nbf=ahead), nonce="nonce")


def test_a_genuine_id_token_is_accepted() -> None:
    identity = real_client().verify(id_token(), nonce="nonce")

    assert (identity.subject, identity.email, identity.email_verified) == ("1234", EMAIL, True)


@pytest.mark.parametrize(
    "token",
    [
        id_token(aud="someone-else"),
        id_token(iss="https://evil.example"),
        id_token(nonce="another"),
        id_token(exp=datetime.now(UTC) - timedelta(minutes=2)),
        id_token(key=rsa.generate_private_key(public_exponent=65537, key_size=2048)),
        "not-a-token",
    ],
    ids=["audience", "issuer", "nonce", "expired", "signature", "garbage"],
)
def test_an_untrustworthy_id_token_is_rejected(token: str) -> None:
    with pytest.raises(GoogleError):
        real_client().verify(token, nonce="nonce")


def test_the_authorization_address_carries_state_nonce_and_pkce() -> None:
    url = real_client().authorization_url(state="s", nonce="n", code_verifier="v" * 43)

    assert "state=s&nonce=n&code_challenge=" in url
    assert "code_challenge_method=S256" in url
    assert "v" * 43 not in url


class FakeGoogle:
    """Stands for Google's answer to the code exchange."""

    def __init__(self) -> None:
        self.identity = GoogleIdentity("1234", EMAIL, True, "Ana de Google")

    def exchange(self, *, code: str, code_verifier: str, nonce: str) -> GoogleIdentity:
        if code != "good":
            raise GoogleError
        return self.identity


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeGoogle:
    fake = FakeGoogle()
    monkeypatch.setattr(google, "get_google_client", lambda: fake)
    return fake


def enter(client: TestClient, code: str = "good"):  # type: ignore[no-untyped-def]
    body = {"code": code, "code_verifier": "v", "nonce": "n"}
    return post(client, "/auth/google/sessions", body)


def test_without_credentials_it_is_not_offered(client: TestClient) -> None:
    assert client.get(f"{API_PREFIX}/auth/providers").json() == {"google": False}
    assert enter(client).status_code == HTTPStatus.NOT_FOUND


def test_a_new_person_gets_a_verified_account(
    client: TestClient, outbox: Outbox, fake: FakeGoogle
) -> None:
    session = enter(client).json()["session"]["token"]
    again = enter(client).json()["session"]["token"]

    assert me(client, session).json() == {"email": EMAIL, "full_name": "Ana de Google"}
    assert me(client, again).json()["email"] == EMAIL
    assert outbox.subjects() == ["Tu cuenta está lista"]


def test_the_account_follows_the_subject_not_the_email(
    client: TestClient, fake: FakeGoogle
) -> None:
    enter(client)
    fake.identity = GoogleIdentity("1234", "renamed@example.com", True, "Ana")

    session = enter(client).json()["session"]["token"]

    assert me(client, session).json()["email"] == EMAIL


def test_linking_an_existing_account_needs_its_password(
    client: TestClient, outbox: Outbox, fake: FakeGoogle
) -> None:
    verified_session(client, outbox)

    result = enter(client).json()
    assert result["session"] is None
    link = result["link_token"]
    wrong = post(client, "/auth/google/links", {"token": link, "password": "no"})
    linked = post(client, "/auth/google/links", {"token": link, "password": PASSWORD})
    reused = post(client, "/auth/google/links", {"token": link, "password": PASSWORD})

    assert wrong.json()["code"] == "INVALID_CREDENTIALS"
    assert linked.status_code == HTTPStatus.CREATED
    assert reused.json()["code"] == "INVALID_OR_EXPIRED_LINK"
    assert enter(client).json()["session"]


def test_an_unverified_registration_cannot_keep_the_account(
    client: TestClient, fake: FakeGoogle
) -> None:
    register(client)  # someone else, who never proved the address

    assert enter(client).json()["session"]

    assert log_in(client).json()["code"] == "INVALID_CREDENTIALS"


@pytest.mark.parametrize("problem", ["code", "unverified"])
def test_failures_give_one_answer(client: TestClient, fake: FakeGoogle, problem: str) -> None:
    if problem == "unverified":
        fake.identity = GoogleIdentity("1234", EMAIL, False, "Ana")

    response = enter(client, "bad" if problem == "code" else "good")

    assert response.json()["code"] == "GOOGLE_SIGN_IN_FAILED"


def test_a_google_account_can_add_a_password(
    client: TestClient, outbox: Outbox, fake: FakeGoogle
) -> None:
    enter(client)
    post(client, "/auth/password-reset-requests", {"email": EMAIL})
    body = {"token": outbox.token(), "password": PASSWORD}
    post(client, "/auth/password-resets", body)

    assert log_in(client).status_code == HTTPStatus.CREATED
