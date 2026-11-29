"""Render a CSV file as an HTML table fragment."""
from __future__ import annotations

import csv
import re
from html import escape

from .config import ConfigError, Table

# Optional sign and $, digits (with thousands commas), optional decimals, optional %/x/B/M,
# optional stars,
# optionally wrapped in parentheses (standard errors).
_NUM = re.compile(r"^\(?[+\-−]?\$?(\d[\d,]*(\.\d+)?|\.\d+)[%xBM]?\)?\**$")
_PLAIN_FLOAT = re.compile(r"^-?\d+\.\d+$")


def _is_num(cell: str) -> bool:
    return bool(_NUM.match(cell.strip()))


def _fmt(cell: str, decimals: int | None) -> str:
    c = cell.strip()
    if decimals is not None and _PLAIN_FLOAT.match(c):
        return f"{float(c):.{decimals}f}"
    return c


def render_table(table: Table) -> str:
    try:
        with open(table.path, newline="", encoding="utf-8-sig") as f:
            rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    except UnicodeDecodeError:
        raise ConfigError(
            f"table {table.path.name} is not UTF-8 text. In Excel use Save As > 'CSV UTF-8 (Comma delimited)'."
        ) from None
    header, body = (rows[0], rows[1:]) if rows else ([], [])

    out = ['<figure class="table">']
    if table.title:
        out.append(f"<figcaption>{escape(table.title)}</figcaption>")
    out.append('<div class="table-scroll"><table>')
    if header:
        cells = "".join(f'<th scope="col">{escape(h.strip())}</th>' for h in header)
        out.append(f"<thead><tr>{cells}</tr></thead>")
    out.append("<tbody>")
    for row in body:
        cells = [f'<th scope="row">{escape(row[0].strip())}</th>'] if row else []
        for c in row[1:]:
            v = _fmt(c, table.decimals)
            # Numbers right-align; short labels (Yes/No, "1962–2026") align with them.
            cls = ' class="num"' if v and _is_num(v) else (' class="short"' if v and len(v) <= 12 else "")
            cells.append(f"<td{cls}>{escape(v)}</td>")
        # A row with an empty label continues the row above (e.g. standard errors under coefficients).
        cls = ' class="se"' if row and not row[0].strip() else ""
        out.append(f"<tr{cls}>{''.join(cells)}</tr>")
    out.append("</tbody></table></div>")
    if table.notes:
        out.append(f'<p class="table-notes">{escape(table.notes)}</p>')
    out.append("</figure>")
    return "".join(out)
