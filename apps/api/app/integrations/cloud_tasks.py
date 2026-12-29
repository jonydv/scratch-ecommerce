"""Cloud Tasks: asks Google to call this API back, with retries (docs/adr/0010).

The call carries an identity token of a service account, so no secret is stored in the task.
"""

import logging
from functools import lru_cache
from typing import Protocol
from uuid import UUID

import jwt
from google.cloud import tasks_v2

from app.core.settings import get_settings
from app.integrations.google import ALGORITHM, ISSUERS, KEYS_URL, TIMEOUT_SECONDS, SigningKeys

logger = logging.getLogger(__name__)

EVENT_PATH = "/internal/events"


class TasksClient(Protocol):
    def create_task(self, *, parent: str, task: tasks_v2.Task) -> object: ...


class CloudTasksQueue:
    def __init__(self, client: TasksClient, queue: str, api_url: str, caller: str) -> None:
        self._client = client
        self._queue = queue
        self._api_url = api_url
        self._caller = caller

    def enqueue(self, event_id: UUID, run: object) -> None:
        """`run` is for the local queue: here another request does the work."""
        request = tasks_v2.HttpRequest(
            http_method=tasks_v2.HttpMethod.POST,
            url=f"{self._api_url}{EVENT_PATH}/{event_id}",
            oidc_token=tasks_v2.OidcToken(
                service_account_email=self._caller, audience=self._api_url
            ),
        )
        self._client.create_task(parent=self._queue, task=tasks_v2.Task(http_request=request))


@lru_cache
def get_cloud_tasks_queue() -> CloudTasksQueue:
    settings = get_settings()
    return CloudTasksQueue(
        tasks_v2.CloudTasksClient(),
        settings.cloud_tasks_queue,
        settings.api_public_url.rstrip("/"),
        settings.tasks_caller_email,
    )


@lru_cache
def get_google_keys() -> SigningKeys:
    return jwt.PyJWKClient(KEYS_URL, timeout=TIMEOUT_SECONDS)


def is_task_caller(token: str) -> bool:
    """True only for Google's signature, meant for this API, from the expected account."""
    settings = get_settings()
    if not settings.tasks_caller_email or not token:
        return False
    try:
        key = get_google_keys().get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            key.key,
            algorithms=[ALGORITHM],
            audience=settings.api_public_url.rstrip("/"),
            options={"require": ["exp", "iat", "iss", "aud"]},
        )
    except jwt.PyJWTError as error:
        logger.warning("Task caller rejected: %s", type(error).__name__)
        return False
    return (
        claims["iss"] in ISSUERS
        and claims.get("email") == settings.tasks_caller_email
        and claims.get("email_verified") is True
    )
