"""Processes events that were saved but never handled, for example after a restart.

Run from apps/api: `uv run --env-file ../../.env python -m scripts.retry_events`.
Safe to repeat. Deployed environments will run it on a schedule.
"""

import sys

from app.core.logs import configure_logging
from app.modules.audit import service as audit
from app.modules.notifications import service as notifications
from app.modules.orders import service as orders
from app.modules.returns import service as returns


def main() -> None:
    configure_logging()
    notifications.register_handlers()
    orders.register_handlers()
    returns.register_handlers()
    processed, failed = audit.retry_pending()
    print(f"{processed} processed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
