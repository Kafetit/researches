import shutil
from pathlib import Path

import pytest
import yaml

from portfolio.config import ConfigError, load_projects, load_site, safe_name

FIX = Path(__file__).parent / "fixtures"


def copy_fixture(tmp_path: Path) -> Path:
    dest = tmp_path / "repo"
    shutil.copytree(FIX, dest)
    return dest


def edit_project(root: Path, slug: str, **changes) -> None:
    p = root / "projects" / slug / "project.yaml"
    data = yaml.safe_load(p.read_text())
    data.update(changes)
    p.write_text(yaml.safe_dump(data))


def test_loads_fixture_project():
    p = load_projects(FIX)[0]
    assert p.slug == "demo"
    assert p.paper.name == "paper.pdf"
    assert p.paper.is_absolute()
    assert p.tables[0].path == (FIX / "projects/demo/tables/t.csv").resolve()
    assert p.findings == ["It works", "It is tested"]


def test_projects_sorted_by_order():
    assert [p.slug for p in load_projects(FIX)] == ["demo", "bare"]


def test_missing_file_names_project_and_path(tmp_path):
    root = copy_fixture(tmp_path)
    edit_project(root, "demo", paper="nope.pdf")
    with pytest.raises(ConfigError) as e:
        load_projects(root)
    assert "demo" in str(e.value) and "nope.pdf" in str(e.value)


def test_missing_required_key_names_project_and_key(tmp_path):
    root = copy_fixture(tmp_path)
    p = root / "projects/bare/project.yaml"
    data = yaml.safe_load(p.read_text())
    del data["one_liner"]
    p.write_text(yaml.safe_dump(data))
    with pytest.raises(ConfigError) as e:
        load_projects(root)
    assert "bare" in str(e.value) and "one_liner" in str(e.value)


def test_unpublished_project_skipped(tmp_path):
    root = copy_fixture(tmp_path)
    edit_project(root, "demo", publish=False)
    edit_project(root, "bare", publish=False)
    assert load_projects(root) == []


def test_source_tilde_and_spaces(tmp_path, monkeypatch):
    root = copy_fixture(tmp_path)
    home = tmp_path / "home"
    src = home / "EC 204" / "research paper (final)"
    shutil.copytree(FIX / "source", src)
    monkeypatch.setenv("HOME", str(home))
    edit_project(root, "bare", source="~/EC 204/research paper (final)")
    bare = [p for p in load_projects(root) if p.slug == "bare"][0]
    assert bare.paper == (src / "paper.pdf").resolve()


def test_safe_name():
    assert safe_name("research_paper An Bui.pdf") == "research_paper-an-bui.pdf"
    assert safe_name("Fig (1).PNG") == "fig-1.png"


def test_code_glob_sorted_and_described():
    p = load_projects(FIX)[0]
    names = [c.path.name for c in p.code]
    assert names == ["a.py", "b.py"]
    assert p.code[0].description == "Does a"


def test_todo_placeholders_unset():
    site = load_site(FIX)
    assert site.name == "Test Person"
    assert site.bio == ""
    assert site.cv is None
    assert [l.name for l in site.links] == ["GitHub"]


def test_summary_markdown_rendered(tmp_path):
    root = copy_fixture(tmp_path)
    (root / "projects/demo/summary.md").write_text("Some **bold** text.")
    p = load_projects(root)[0]
    assert "<strong>bold</strong>" in p.summary_html


def test_repo_prefix_resolves_in_project_folder(tmp_path):
    root = copy_fixture(tmp_path)
    (root / "projects/demo/model.xlsx").write_bytes(b"x")
    edit_project(root, "demo", downloads=[{"file": "repo:model.xlsx", "label": "Model"}])
    p = load_projects(root)[0]
    assert p.downloads[0].path == (root / "projects/demo/model.xlsx").resolve()


def test_list_item_missing_file_is_config_error(tmp_path):
    root = copy_fixture(tmp_path)
    edit_project(root, "demo", figures=[{"caption": "no file"}])
    with pytest.raises(ConfigError) as e:
        load_projects(root)
    assert "demo" in str(e.value) and "figures[0]" in str(e.value) and "file" in str(e.value)


def test_download_missing_label_is_config_error(tmp_path):
    root = copy_fixture(tmp_path)
    edit_project(root, "demo", downloads=[{"file": "paper.pdf"}])
    with pytest.raises(ConfigError) as e:
        load_projects(root)
    assert "downloads[0]" in str(e.value) and "label" in str(e.value)


def test_non_numeric_order_is_config_error(tmp_path):
    root = copy_fixture(tmp_path)
    edit_project(root, "demo", order="first")
    with pytest.raises(ConfigError) as e:
        load_projects(root)
    assert "demo" in str(e.value) and "order" in str(e.value)
