import shutil
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

import pytest
import yaml

from portfolio.config import ConfigError
from portfolio.site import build_site

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture
def repo(tmp_path):
    dest = tmp_path / "repo"
    shutil.copytree(FIX, dest)
    return dest


def edit_project(root, slug, **changes):
    p = root / "projects" / slug / "project.yaml"
    data = yaml.safe_load(p.read_text())
    data.update(changes)
    p.write_text(yaml.safe_dump(data))


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v:
                self.urls.append(v)


def links_in(page: Path) -> list[str]:
    p = _Links()
    p.feed(page.read_text())
    return p.urls


def test_build_writes_pages(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    for rel in ["index.html", "projects/demo/index.html", "projects/demo/files/paper.pdf", ".nojekyll",
                "static/site.css", "static/code.css", "projects/demo/code/a.py.html", "projects/demo/code/a.py"]:
        assert (out / rel).exists(), rel


def test_all_links_resolve(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    pages = list(out.rglob("*.html"))
    assert len(pages) >= 4
    for page in pages:
        for url in links_in(page):
            if url.startswith(("http:", "https:", "mailto:", "#")):
                continue
            target = (page.parent / unquote(url.split("#")[0].split("?")[0])).resolve()
            assert target.exists(), f"{page.relative_to(out)} -> {url}"


def test_failed_build_keeps_old_site(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    (out / "marker").write_text("old")
    (repo / "source/fig.png").unlink()
    with pytest.raises(ConfigError):
        build_site(repo, out)
    assert (out / "marker").exists()
    assert not list(tmp_path.glob(".tmp-build-*"))


def test_render_error_keeps_old_site(repo, tmp_path, monkeypatch):
    out = tmp_path / "docs"
    build_site(repo, out)
    (out / "marker").write_text("old")
    import portfolio.site as site_mod

    def boom(*a, **k):
        raise RuntimeError("render failed")

    monkeypatch.setattr(site_mod, "render_table", boom)
    with pytest.raises(RuntimeError):
        build_site(repo, out)
    assert (out / "marker").exists()
    assert not list(tmp_path.glob(".tmp-build-*"))


def test_unpublished_leaves_no_trace(repo, tmp_path):
    edit_project(repo, "demo", publish=False)
    out = tmp_path / "docs"
    build_site(repo, out)
    assert not (out / "projects/demo").exists()
    assert "demo" not in (out / "index.html").read_text().lower()


def test_bare_project_omits_empty_sections(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    html = (out / "projects/bare/index.html").read_text()
    assert 'id="tables"' not in html
    assert 'id="code"' not in html
    assert 'id="downloads"' not in html
    assert ">Code</a>" not in html
    assert 'id="figures"' not in html


def test_demo_page_has_sections_and_content(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    html = (out / "projects/demo/index.html").read_text()
    for s in ['id="glance"', 'id="figures"', 'id="tables"', 'id="code"', "Does it work?", "It is tested",
              "Data not redistributed.", "Not advice.", 'target="_blank"', "Paper copy"]:
        assert s in html, s


def test_name_collision_prefixed(repo, tmp_path):
    edit_project(repo, "demo", figures=[{"file": "a/x.png", "caption": "A"}, {"file": "b/x.png", "caption": "B"}])
    out = tmp_path / "docs"
    build_site(repo, out)
    files = out / "projects/demo/files"
    assert (files / "x.png").exists() and (files / "b-x.png").exists()
    html = (out / "projects/demo/index.html").read_text()
    assert "files/x.png" in html and "files/b-x.png" in html


def test_same_file_twice_copied_once(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    # fig.png is both the headline and a gallery figure; paper.pdf is paper and a download
    names = sorted(p.name for p in (out / "projects/demo/files").iterdir())
    assert names == ["fig.png", "paper.pdf"]


def test_relative_links_only(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    for page in out.rglob("*.html"):
        text = page.read_text()
        assert 'href="/' not in text and 'src="/' not in text, page


def test_home_lists_projects_in_order_with_placeholders_hidden(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    html = (out / "index.html").read_text()
    assert html.index("Demo Project") < html.index("Bare Project")
    assert "TODO" not in html
    assert "https://github.com/example" in html


def test_prev_next_links(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    demo = (out / "projects/demo/index.html").read_text()
    assert "../bare/index.html" in demo
    bare = (out / "projects/bare/index.html").read_text()
    assert "../demo/index.html" in bare


def test_custom_domain_file_survives_rebuild(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    (out / "CNAME").write_text("research.example.com\n")
    build_site(repo, out)
    assert (out / "CNAME").read_text() == "research.example.com\n"


def test_many_downloads_collapse_to_one_header_button(repo, tmp_path):
    edit_project(repo, "demo", downloads=[{"file": "paper.pdf", "label": f"File {i}"} for i in range(3)])
    out = tmp_path / "docs"
    build_site(repo, out)
    html = (out / "projects/demo/index.html").read_text()
    header = html.split('<section id="glance"')[0]
    assert 'href="#downloads">Downloads (3)</a>' in header
    assert "File 0" not in header
    assert 'id="downloads"' in html and "File 2" in html


def test_few_downloads_stay_in_header(repo, tmp_path):
    out = tmp_path / "docs"
    build_site(repo, out)
    header = (out / "projects/demo/index.html").read_text().split('<section id="glance"')[0]
    assert "Paper copy" in header
