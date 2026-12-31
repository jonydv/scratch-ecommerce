import pytest

from app.core import rich_text


@pytest.mark.parametrize(
    ("given", "kept"),
    [
        ("<p>Hola <strong>vos</strong></p>", "<p>Hola <strong>vos</strong></p>"),
        ("<p>Hola</p><script>alert(1)</script>", "<p>Hola</p>"),
        ('<p onclick="alert(1)" style="color:red">Hola</p>', "<p>Hola</p>"),
        ('<img src="x" onerror="alert(1)">Hola', "Hola"),
        ('<iframe src="https://example.com"></iframe><p>Hola</p>', "<p>Hola</p>"),
        ('<a href="javascript:alert(1)">Hola</a>', '<a rel="noopener noreferrer">Hola</a>'),
        ("<p></p>", ""),
        ("Talle S < M", "Talle S &lt; M"),
    ],
)
def test_only_the_allowed_format_is_kept(given: str, kept: str) -> None:
    assert rich_text.clean(given) == kept


def test_the_words_alone_keep_apart() -> None:
    value = "<h2>Algodón</h2><ul><li>Suave</li><li>Fresco &amp; liviano</li></ul>"

    assert rich_text.to_text(value) == "Algodón Suave Fresco & liviano"
