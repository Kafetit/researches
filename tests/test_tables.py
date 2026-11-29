from pathlib import Path

from portfolio.config import Table
from portfolio.tables import render_table


def make(tmp_path: Path, text: str, **kw) -> str:
    p = tmp_path / "t.csv"
    p.write_bytes(text.encode("utf-8"))
    return render_table(Table(p, kw.pop("title", "Table X"), **kw))


def test_header_and_row_labels(tmp_path):
    html = make(tmp_path, "Variable,(1)\nCore inflation,+0.171***\n")
    head = html.split("<thead>")[1].split("</thead>")[0]
    assert "(1)" in head
    body = html.split("<tbody>")[1]
    assert '<th scope="row">Core inflation</th>' in body


def test_numeric_cells_right_aligned(tmp_path):
    html = make(tmp_path, 'a,b,c,d,e\n"Full sample, core CPI",+0.171***,(0.035),2.45%,-3.75\n')
    for v in ["+0.171***", "(0.035)", "2.45%", "-3.75"]:
        assert f'<td class="num">{v}</td>' in html
    assert '<th scope="row">Full sample, core CPI</th>' in html


def test_non_numeric_cell_not_num(tmp_path):
    html = make(tmp_path, "a,b\nx,Yes\n")
    assert "<td class=\"short\">Yes</td>" in html and "num" not in html.split("<tbody>")[1]


def test_decimals_rounding(tmp_path):
    html = make(tmp_path, "a,b,c\nx,8.957,+0.171***\n", decimals=1)
    assert '<td class="num">9.0</td>' in html
    assert '<td class="num">+0.171***</td>' in html


def test_escaping_and_unicode(tmp_path):
    html = make(tmp_path, "﻿Period,v\n1962–1999 <x> & ×,1\n")
    assert "1962–1999 &lt;x&gt; &amp; ×" in html
    assert ">Period<" in html and "﻿" not in html


def test_title_and_notes(tmp_path):
    html = make(tmp_path, "a,b\nx,1\n", title="Table 3: Results", notes="Robust SEs.")
    assert "<figcaption>Table 3: Results</figcaption>" in html
    assert '<p class="table-notes">Robust SEs.</p>' in html


def test_notes_omitted_when_empty(tmp_path):
    assert "table-notes" not in make(tmp_path, "a,b\nx,1\n")


def test_empty_cells_stay_empty(tmp_path):
    html = make(tmp_path, "a,b,c\n,(0.035),\n")
    assert "<td></td>" in html


def test_currency_and_multiples_right_aligned(tmp_path):
    html = make(tmp_path, "a,b,c,d,e\nx,$22,−$31B,14x,\"1,234\"\n")
    for v in ["$22", "−$31B", "14x", "1,234"]:
        assert f'<td class="num">{v}</td>' in html


def test_standard_error_rows_marked(tmp_path):
    html = make(tmp_path, "v,(1)\nCore,+0.171***\n,(0.035)\n")
    assert '<tr class="se"><th scope="row"></th><td class="num">(0.035)</td></tr>' in html
    assert '<tr><th scope="row">Core</th>' in html


def test_short_text_cells_align_with_numbers(tmp_path):
    html = make(tmp_path, "a,b,c\nCountry FE,Yes,Anchored on a long explanatory sentence\n")
    assert '<td class="short">Yes</td>' in html
    assert "<td>Anchored on a long explanatory sentence</td>" in html


def test_non_utf8_csv_is_config_error(tmp_path):
    import pytest
    from portfolio.config import ConfigError

    p = tmp_path / "t.csv"
    p.write_bytes("a,b\nCaf\xe9 \x96 x,1\n".encode("latin-1"))
    with pytest.raises(ConfigError) as e:
        render_table(Table(p, "T"))
    assert "t.csv" in str(e.value) and "UTF-8" in str(e.value)
