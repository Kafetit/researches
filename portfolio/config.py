"""Load and validate site.yaml and projects/<slug>/project.yaml."""
from __future__ import annotations

import glob
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import markdown
import yaml

PLACEHOLDER = "TODO(owner)"
REQUIRED = ("title", "label", "paper", "headline_figure", "one_liner", "at_a_glance")


class ConfigError(Exception):
    pass


@dataclass
class Figure:
    path: Path
    caption: str = ""


@dataclass
class Table:
    path: Path
    title: str
    notes: str = ""
    decimals: int | None = None


@dataclass
class CodeFile:
    path: Path
    description: str = ""


@dataclass
class Download:
    path: Path
    label: str


@dataclass
class Link:
    name: str
    url: str


@dataclass
class Project:
    slug: str
    title: str
    label: str
    date: str
    order: int
    tools: list[str]
    one_liner: str
    question: str
    approach: str
    findings: list[str]
    headline: Figure
    paper: Path
    figures: list[Figure] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)
    code: list[CodeFile] = field(default_factory=list)
    downloads: list[Download] = field(default_factory=list)
    data_sources: list[Link] = field(default_factory=list)
    data_note: str = ""
    disclaimer: str = ""
    summary_html: str = ""
    publish: bool = True


@dataclass
class Site:
    name: str
    headline: str = ""
    bio: str = ""
    links: list[Link] = field(default_factory=list)
    cv: Path | None = None


def safe_name(filename: str) -> str:
    stem, dot, ext = filename.rpartition(".")
    if not dot:
        stem, ext = filename, ""
    stem = re.sub(r"[^a-z0-9_.]+", "-", stem.lower()).strip("-")
    stem = re.sub(r"-{2,}", "-", stem) or "file"
    return f"{stem}.{ext.lower()}" if ext else stem


def _unset(value) -> bool:
    return value is None or (isinstance(value, str) and value.strip().startswith(PLACEHOLDER))


def _read_yaml(path: Path, who: str) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as e:
        raise ConfigError(f"{who}: cannot read {path}: {e}") from e
    if not isinstance(data, dict):
        raise ConfigError(f"{who}: {path} must be a mapping")
    return data


def load_site(root: Path) -> Site:
    root = Path(root)
    data = _read_yaml(root / "site.yaml", "site.yaml")
    if _unset(data.get("name")):
        raise ConfigError("site.yaml: missing required key 'name'")
    links = [
        Link(str(l["name"]), str(l["url"]))
        for l in data.get("links") or []
        if not _unset(l.get("name")) and not _unset(l.get("url"))
    ]
    cv = None
    if not _unset(data.get("cv")):
        cv = (root / os.path.expanduser(str(data["cv"]))).resolve()
        if not cv.is_file():
            raise ConfigError(f"site.yaml: CV file not found: {data['cv']}")
    return Site(
        name=str(data["name"]),
        headline="" if _unset(data.get("headline")) else str(data["headline"]),
        bio="" if _unset(data.get("bio")) else str(data["bio"]),
        links=links,
        cv=cv,
    )


class _Resolver:
    def __init__(self, slug: str, source: Path, project_dir: Path):
        self.slug, self.source, self.project_dir = slug, source, project_dir

    def _check(self, path: Path, given: str) -> Path:
        if not path.is_file():
            raise ConfigError(f"project '{self.slug}': file not found: {given} (looked in {path.parent})")
        return path.resolve()

    def src(self, given) -> Path:
        """Resolve against the source folder, or the project folder with a 'repo:' prefix."""
        given = str(given)
        if given.startswith("repo:"):
            return self.repo(given[len("repo:"):])
        return self._check(self.source / given, given)

    def repo(self, given) -> Path:
        return self._check(self.project_dir / str(given), str(given))


def _items(slug: str, data: dict, key: str, required: tuple[str, ...]) -> list[dict]:
    """Return data[key] as a list of mappings, each with the required keys, or raise ConfigError."""
    items = data.get(key) or []
    if not isinstance(items, list):
        raise ConfigError(f"project '{slug}': '{key}' must be a list")
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            raise ConfigError(f"project '{slug}': {key}[{i}] must be a mapping like {{file: ...}}")
        for k in required:
            if item.get(k) in (None, ""):
                raise ConfigError(f"project '{slug}': {key}[{i}] needs '{k}'")
    return items


def _load_project(project_dir: Path) -> Project | None:
    slug = project_dir.name
    data = _read_yaml(project_dir / "project.yaml", f"project '{slug}'")
    if data.get("publish", True) is False:
        return None
    for key in REQUIRED:
        if key not in data or data[key] in (None, ""):
            raise ConfigError(f"project '{slug}': missing required key '{key}'")
    glance = data["at_a_glance"] or {}
    for key in ("question", "approach", "findings"):
        if not glance.get(key):
            raise ConfigError(f"project '{slug}': missing required key 'at_a_glance.{key}'")

    source = Path(os.path.expanduser(str(data.get("source", "."))))
    if not source.is_absolute():
        source = project_dir / source
    if not source.is_dir():
        raise ConfigError(f"project '{slug}': source folder not found: {data.get('source')}")
    r = _Resolver(slug, source.resolve(), project_dir)

    try:
        order = int(data.get("order", 999))
    except (TypeError, ValueError):
        raise ConfigError(f"project '{slug}': 'order' must be a whole number, got {data.get('order')!r}") from None

    head = data["headline_figure"]
    if not isinstance(head, dict) or "file" not in head:
        raise ConfigError(f"project '{slug}': headline_figure needs a 'file'")

    code: list[CodeFile] = []
    seen: dict[Path, CodeFile] = {}
    for i, item in enumerate(data.get("code") or []):
        if isinstance(item, str):
            matches = sorted(glob.glob(str(project_dir / item)))
            if not matches:
                raise ConfigError(f"project '{slug}': no code files match {item}")
            for m in matches:
                p = Path(m).resolve()
                if p.is_file() and p not in seen:
                    seen[p] = CodeFile(p)
                    code.append(seen[p])
        else:
            if not isinstance(item, dict) or not item.get("file"):
                raise ConfigError(f"project '{slug}': code[{i}] needs 'file' (or use a glob string)")
            p = r.repo(item["file"])
            desc = str(item.get("description", ""))
            if p in seen:
                seen[p].description = desc
            else:
                seen[p] = CodeFile(p, desc)
                code.append(seen[p])

    summary = project_dir / "summary.md"
    return Project(
        slug=slug,
        title=str(data["title"]),
        label=str(data["label"]),
        date=str(data.get("date", "")),
        order=order,
        tools=[str(t) for t in data.get("tools") or []],
        one_liner=str(data["one_liner"]),
        question=str(glance["question"]),
        approach=str(glance["approach"]),
        findings=[str(f) for f in glance["findings"]],
        headline=Figure(r.src(head["file"]), str(head.get("caption", ""))),
        paper=r.src(data["paper"]),
        figures=[Figure(r.src(f["file"]), str(f.get("caption", ""))) for f in _items(slug, data, "figures", ("file",))],
        tables=[
            Table(r.repo(t["file"]), str(t.get("title", "")), str(t.get("notes", "")), t.get("decimals"))
            for t in _items(slug, data, "tables", ("file",))
        ],
        code=code,
        downloads=[Download(r.src(d["file"]), str(d["label"])) for d in _items(slug, data, "downloads", ("file", "label"))],
        data_sources=[Link(str(d["name"]), str(d["url"])) for d in _items(slug, data, "data_sources", ("name", "url"))],
        data_note=str(data.get("data_note", "")),
        disclaimer=str(data.get("disclaimer", "")),
        summary_html=markdown.markdown(summary.read_text(encoding="utf-8")) if summary.is_file() else "",
    )


def load_projects(root: Path) -> list[Project]:
    base = Path(root) / "projects"
    projects = []
    for d in sorted(base.iterdir()) if base.is_dir() else []:
        if (d / "project.yaml").is_file():
            p = _load_project(d)
            if p is not None:
                projects.append(p)
    return sorted(projects, key=lambda p: (p.order, p.slug))
