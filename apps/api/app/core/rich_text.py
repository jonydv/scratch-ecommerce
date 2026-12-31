"""
The formatted text that staff write: a few HTML tags and nothing else. It is cleaned when it
comes in, so what is stored can be shown as it is.
"""

import html
import re

import nh3

ALLOWED_TAGS = {"p", "br", "h2", "h3", "strong", "em", "ul", "ol", "li", "a"}
ALLOWED_ATTRIBUTES = {"a": {"href"}}
ALLOWED_URL_SCHEMES = {"http", "https", "mailto"}
_END_OF_BLOCK = re.compile(r"</(p|li|h2|h3)>|<br\s*/?>")


def clean(value: str) -> str:
    """Drops whatever is not allowed. A value with nothing to read is empty."""
    cleaned = nh3.clean(
        value,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=ALLOWED_URL_SCHEMES,
    ).strip()
    return cleaned if to_text(cleaned) else ""


def to_text(value: str) -> str:
    """The words alone, on one line: for the search and for who cannot show the format."""
    spaced = _END_OF_BLOCK.sub(lambda match: f"{match.group()} ", value)
    return " ".join(html.unescape(nh3.clean(spaced, tags=set())).split())
