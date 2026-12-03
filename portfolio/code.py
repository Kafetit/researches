"""Render source files as syntax-highlighted HTML fragments."""
from __future__ import annotations

from pathlib import Path

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import JavascriptLexer, JsonLexer, PythonLexer, SLexer, StataLexer, TextLexer

_LEXERS = {
    ".py": PythonLexer,
    ".do": StataLexer,
    ".ado": StataLexer,
    ".js": JavascriptLexer,
    ".json": JsonLexer,
    ".r": SLexer,
}
_STYLE = "friendly"


def render_code(path: Path) -> str:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    lexer = _LEXERS.get(Path(path).suffix.lower(), TextLexer)()
    return highlight(text, lexer, HtmlFormatter(linenos="table", cssclass="highlight", style=_STYLE))


def code_css() -> str:
    return HtmlFormatter(style=_STYLE, cssclass="highlight").get_style_defs(".highlight")
