"""Background work with retries, behind one interface (docs/adr/0004).

Cloud Tasks will be the second implementation, once there is a cloud project.
"""

import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Protocol

logger = logging.getLogger(__name__)

Task = Callable[[], None]

MAX_TASK_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 2


class TaskQueue(Protocol):
    def enqueue(self, task: Task) -> None: ...


class LocalTaskQueue:
    """Runs tasks in this process. A task that is pending is lost if the process stops."""

    def __init__(self) -> None:
        self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="task")

    def enqueue(self, task: Task) -> None:
        self._pool.submit(self._run, task)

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
    return LocalTaskQueue()
