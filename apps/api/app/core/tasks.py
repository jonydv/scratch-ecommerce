"""Background work with retries, behind one interface (docs/adr/0004).

Deployed environments use Cloud Tasks; a local run keeps the work in this process.
"""

import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Protocol
from uuid import UUID

from app.core.settings import get_settings

logger = logging.getLogger(__name__)

Task = Callable[[], None]

MAX_TASK_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 2


class TaskQueue(Protocol):
    def enqueue(self, event_id: UUID, run: Task) -> None: ...


class LocalTaskQueue:
    """Runs tasks in this process. A task that is pending is lost if the process stops."""

    def __init__(self) -> None:
        self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="task")

    def enqueue(self, event_id: UUID, run: Task) -> None:
        self._pool.submit(self._run, run)

    def _run(self, task: Task) -> None:
        for attempt in range(1, MAX_TASK_ATTEMPTS + 1):
            try:
                task()
                return
            except Exception:
                logger.exception("Task failed, attempt %s of %s", attempt, MAX_TASK_ATTEMPTS)
                time.sleep(RETRY_DELAY_SECONDS * attempt)


@lru_cache
def get_task_queue() -> TaskQueue:
    if not get_settings().cloud_tasks_queue:
        return LocalTaskQueue()
    # Imported here so that a local run does not load the Google client.
    from app.integrations.cloud_tasks import get_cloud_tasks_queue  # noqa: PLC0415

    return get_cloud_tasks_queue()
