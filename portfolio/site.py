"""Assemble the static site into an output folder (normally docs/)."""
from __future__ import annotations

import os
import secrets
import shutil
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from .code import code_css, render_code
from .config import ConfigError, Project, load_projects, load_site, safe_name
from .tables import render_table

# Templates and static assets ship with the code; content (site.yaml, projects/) comes from `root`.
APP_DIR = Path(__file__).resolve().parent.parent
KEEP_IN_OUTPUT = ("CNAME",)


class _Publisher:
    """Copies files into one folder under URL-safe names, without silent overwrites."""

    def __init__(self, folder: Path, slug: str):
        self.folder, self.slug = folder, slug
        self.by_path: dict[Path, str] = {}
        self.taken: set[str] = set()

    def name_for(self, path: Path) -> str:
        if path in self.by_path:
            return self.by_path[path]
        name = safe_name(path.name)
        if name in self.taken:
            name = f"{safe_name(path.parent.name)}-{name}"
        if name in self.taken:
            raise ConfigError(f"project '{self.slug}': two different files would publish as {name}")
        self.taken.add(name)
        self.by_path[path] = name
        return name

    def publish(self, path: Path) -> str:
        new = path not in self.by_path
        name = self.name_for(path)
        if new:
            self.folder.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, self.folder / name)
        return name


@dataclass
class _CodeView:
    name: str
    page: str
    raw: str
    description: str


def _env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(APP_DIR / "templates")),
        autoescape=select_autoescape(["html"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def _render_project(env, site, project: Project, prev, nxt, pdir: Path) -> str:
    """Render one project; returns the published name of its headline figure."""
    files = _Publisher(pdir / "files", project.slug)
    headline = files.publish(project.headline.path)
    paper = files.publish(project.paper)
    figures = [(files.publish(f.path), f.caption) for f in project.figures]
    downloads = [(files.publish(d.path), d.label, d.path.suffix.lstrip(".").upper()) for d in project.downloads]
    tables = [render_table(t) for t in project.tables]

    code_pub = _Publisher(pdir / "code", project.slug)
    code = []
    for c in project.code:
        raw = code_pub.publish(c.path)
        view = _CodeView(c.path.name, f"{raw}.html", raw, c.description)
        code.append(view)
        page = env.get_template("code.html").render(
            site=site, project=project, file=view, body=render_code(c.path), root="../../../",
            page_title=f"{c.path.name} | {project.title}",
        )
        (pdir / "code" / view.page).write_text(page, encoding="utf-8")

    html = env.get_template("project.html").render(
        site=site, project=project, headline=headline, paper=paper, figures=figures,
        downloads=downloads, tables=tables, code=code, prev=prev, next=nxt, root="../../",
        page_title=f"{project.title} | {site.name}",
    )
    (pdir / "index.html").write_text(html, encoding="utf-8")
    return headline


def _render_all(root: Path, tmp: Path) -> None:
    site = load_site(root)
    projects = load_projects(root)
    env = _env()

    shutil.copytree(APP_DIR / "static", tmp / "static")
    (tmp / "static" / "code.css").write_text(code_css(), encoding="utf-8")
    (tmp / ".nojekyll").write_text("", encoding="utf-8")
    cv = None
    if site.cv:
        cv = "cv.pdf" if site.cv.suffix.lower() == ".pdf" else safe_name(site.cv.name)
        shutil.copy2(site.cv, tmp / cv)

    thumbs = {}
    for i, p in enumerate(projects):
        prev = projects[i - 1] if i > 0 else None
        nxt = projects[i + 1] if i + 1 < len(projects) else None
        thumbs[p.slug] = _render_project(env, site, p, prev, nxt, tmp / "projects" / p.slug)

    home = env.get_template("home.html").render(
        site=site, projects=projects, thumbs=thumbs, cv=cv, root="", page_title=f"{site.name} | Research",
    )
    (tmp / "index.html").write_text(home, encoding="utf-8")


def build_site(root: Path, out: Path) -> None:
    root, out = Path(root).resolve(), Path(out).resolve()
    # Validate everything before touching the output folder.
    load_site(root)
    load_projects(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.parent / f".tmp-build-{secrets.token_hex(4)}"
    tmp.mkdir()
    try:
        _render_all(root, tmp)
        # Files GitHub Pages reads that the build doesn't create (e.g. a custom domain) carry over.
        for keep in KEEP_IN_OUTPUT:
            if (out / keep).is_file():
                shutil.copy2(out / keep, tmp / keep)
        if out.exists():
            shutil.rmtree(out)
        os.replace(tmp, out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
