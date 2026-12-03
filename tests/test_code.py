from pathlib import Path

from portfolio.code import code_css, render_code


def write(tmp_path: Path, name: str, text: str) -> Path:
    p = tmp_path / name
    p.write_text(text)
    return p


def test_python_highlighted(tmp_path):
    html = render_code(write(tmp_path, "a.py", "def f():\n    return 1\n"))
    assert 'class="highlight"' in html
    assert '<span class="k">def</span>' in html


def test_stata_lexer_used(tmp_path):
    html = render_code(write(tmp_path, "r.do", "xtreg y x, fe\n"))
    assert '<span class="k">xtreg</span>' in html or '<span class="nf">xtreg</span>' in html


def test_unknown_extension_plain(tmp_path):
    html = render_code(write(tmp_path, "a.xyz", "<b> & stuff\n"))
    assert "&lt;b&gt; &amp; stuff" in html


def test_line_numbers(tmp_path):
    html = render_code(write(tmp_path, "a.py", "x = 1\ny = 2\n"))
    assert "linenos" in html


def test_code_css_scoped():
    css = code_css()
    assert ".highlight" in css and len(css) > 200


def test_r_lexer_used(tmp_path):
    html = render_code(write(tmp_path, "s.R", "f <- function(x) {\n  library(ggplot2)\n}\n"))
    assert '<span class="kr">function</span>' in html or '<span class="k">function</span>' in html
