from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from app.core.health import HEALTH_PATH
from app.core.tracing import TRACE_ID_HEADER
from app.main import API_PREFIX, create_api_router, create_app
from tests.conftest import TEST_TOKEN

PROBE = f"{API_PREFIX}/probe"


@pytest.fixture
def client() -> TestClient:
    router = create_api_router()

    @router.get("/probe")
    def probe(number: int = 1) -> int:
        return number

    @router.get("/crash")
    def crash() -> None:
        raise RuntimeError("database password is hunter2")

    return TestClient(create_app(router), raise_server_exceptions=False)


def auth(token: str = TEST_TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_needs_no_credential(client: TestClient) -> None:
    assert client.get(HEALTH_PATH).status_code == HTTPStatus.OK


@pytest.mark.parametrize("headers", [{}, auth("wrong")])
def test_versioned_routes_require_the_internal_token(
    client: TestClient, headers: dict[str, str]
) -> None:
    response = client.get(PROBE, headers=headers)
    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json()["code"] == "UNAUTHORIZED"


def test_valid_token_is_accepted(client: TestClient) -> None:
    assert client.get(PROBE, headers=auth()).json() == 1


def test_validation_error_does_not_echo_the_input(client: TestClient) -> None:
    response = client.get(PROBE, params={"number": "secret-value"}, headers=auth())
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert "secret-value" not in response.text


def test_unexpected_error_hides_details_and_keeps_the_trace_id(client: TestClient) -> None:
    response = client.get(f"{API_PREFIX}/crash", headers=auth())
    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert response.json()["code"] == "INTERNAL_ERROR"
    assert response.json()["trace_id"]
    assert "hunter2" not in response.text


def test_unknown_route_uses_the_same_format(client: TestClient) -> None:
    response = client.get("/nope")
    assert response.json()["code"] == "NOT_FOUND"
    assert response.json()["trace_id"] == response.headers[TRACE_ID_HEADER]
