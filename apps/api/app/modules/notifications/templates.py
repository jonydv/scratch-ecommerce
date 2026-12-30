"""Email layout. Mail programs ignore stylesheets, so colours are written inline."""

import json
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Any

from app.integrations.email import Email
from app.modules.notifications.enums import EmailTemplate

MESSAGES_FILE = Path(__file__).parent / "messages" / "es-AR.json"

# Same values as the web design tokens (apps/web/src/styles/tokens.css).
COLOR_TEXT = "#1F2421"
COLOR_PRIMARY = "#1F5F4A"
COLOR_ON_PRIMARY = "#FFFFFF"


@lru_cache
def _messages() -> dict[str, Any]:
    return dict(json.loads(MESSAGES_FILE.read_text(encoding="utf-8")))


def render(  # noqa: PLR0913
    template: EmailTemplate,
    *,
    to: str,
    name: str,
    link: str = "",
    code: str = "",
    key: str = "",
    values: dict[str, str] | None = None,
) -> Email:
    """Carries either a link to follow or a code to type."""
    messages = _messages()
    content = dict(messages[template])
    if values:
        content["subject"] = content["subject"].format(**values)
        content["body"] = content["body"].format(**values)
    greeting = messages["greeting"].format(name=name)
    text = f"{greeting}\n\n{content['body']}\n\n{content['action']}: {code or link}\n"
    action = (
        f'<p style="font-size:32px;font-weight:bold;letter-spacing:4px">{escape(code)}</p>'
        if code
        else f'<p><a href="{escape(link)}" style="display:inline-block;padding:12px 16px;'
        f'border-radius:8px;background:{COLOR_PRIMARY};color:{COLOR_ON_PRIMARY}">'
        f"{escape(content['action'])}</a></p>"
    )
    html = (
        f'<!doctype html><html lang="es-AR"><body style="color:{COLOR_TEXT};'
        'font-family:sans-serif;font-size:16px;line-height:1.5">'
        f"<p>{escape(greeting)}</p><p>{escape(content['body'])}</p>"
        f"{action}<p>{escape(messages['store_name'])}</p></body></html>"
    )
    return Email(to=to, subject=content["subject"], text=text, html=html, idempotency_key=key)
