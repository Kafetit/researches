# Research Portfolio Site Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A static site generator (`build.py`) that turns `site.yaml` plus one `project.yaml` per project into a professional, employer-facing portfolio in `docs/`, served by GitHub Pages.

**Architecture:** A small Python package `portfolio/` (config loading and validation, table rendering, code rendering, site assembly) driven by `build.py`. Jinja2 templates and one CSS file. The build writes to a temp directory and swaps it into `docs/` only on success. Papers, figures and downloads are copied from the owner's original folders. Tables and code come from curated copies stored in the repo.

**Tech Stack:** Python 3.14, Jinja2, PyYAML, Markdown, Pygments, pytest. No JS framework (one small vanilla-JS lightbox).

**Spec:** `design/2026-11-29-research-portfolio-design.md` (read it before starting any task).

**Plan location note:** plans live in `design/plans/`, not `docs/`, because `docs/` is the build output and is wiped on every build.

## Global Constraints

- Repo root: `/Users/Kafe/research-portfolio`. Build output: `docs/` (committed; GitHub Pages serves `main` → `/docs`).
- Only dependencies: `jinja2`, `pyyaml`, `markdown`, `pygments` (+ `pytest` for dev). Pin them in `requirements.txt`. Use a `.venv` in the repo (git-ignored).
- All links in generated HTML are **relative** (they must work at `/<repo>/`, at the root, and from `file://`/local preview).
- A missing referenced file **fails the build** with a message naming the project slug and the path. Never publish a partial site.
- `docs/` is cleared on each build (via temp-dir swap) so removed files don't linger.
- Never copied into `docs/`: `00_Planning`, `01_Literature`, `Research_Log.md`, `03_Research_Notes`, `08_Previous_Drafts`, anything under `02_Data`, `*.dta`, source READMEs. Never present in generated output: the strings `/mnt/project-files`, `/tmp/build`, `/tmp/q`.
- Projects with `publish: false` produce nothing: no card, no page, no files.
- Owner name: "An Bui". Bio, contact links, CV: placeholders in `site.yaml` clearly marked `TODO(owner)`, and rendered only if set. A placeholder value never renders.
- Labels: bonds = "Working paper"; Intel = "Equity research"; EC 204 = "Course paper (EC 204)".
- Intel page disclaimer: "Educational exercise. Not investment advice."
- Bonds page data note: "Data not redistributed", with links to FRED, Robert Shiller's data page and Yahoo Finance, and a pointer to `build_dataset.py`.
- Style: white background, dark text, one muted accent colour, serif headings + sans-serif body, max text width ~70ch, a single column below 720px. Dark mode is a non-goal.

## Review Focus

1. **Filenames with spaces/parentheses/duplicates** (`research paper (final)/research_paper An Bui.pdf`; `chart_q3_event_study.png` exists in both Intel `04_Quant_Analysis` and `06_Charts`). Expect URL-safe names and no silent overwrite. Tests in Task 1 (`safe_name`) and Task 4 (collision).
2. **`~` and spaces in `source`** (`~/Desktop/EC 204/...`). Expect paths to resolve. Test in Task 1.
3. **A failed build leaves the previous `docs/` intact.** Expect the old site untouched after a missing-file error. Test in Task 4.
4. **Non-ASCII and HTML-special characters in CSVs/YAML** (en dashes `1962–1999`, `×`, `<`, `&`, a BOM from Excel). Expect correct rendering and escaping. Test in Task 2.
5. **A project with no tables / no code / no downloads.** Expect those sections and their nav buttons to be omitted (no empty headings, no dead "Code" button). Test in Task 4.

---

## File Structure

```
requirements.txt, .gitignore, README.md
site.yaml
build.py                         # CLI: build, --serve [port]
portfolio/__init__.py
portfolio/config.py              # dataclasses + load/validate YAML, path resolution, safe_name
portfolio/tables.py              # CSV -> HTML table
portfolio/code.py                # source file -> highlighted HTML fragment
portfolio/site.py                # assemble docs/: copy files, render pages, temp-dir swap
templates/base.html, home.html, project.html, code.html
static/site.css, static/lightbox.js
projects/<slug>/project.yaml
projects/<slug>/tables/*.csv
projects/<slug>/code/...         # curated code copies
tools/curate_code.py             # one-off: copies selected scripts, rewrites Intel sandbox paths
tests/test_config.py, test_tables.py, test_code.py, test_site.py, test_content.py
tests/fixtures/                  # tiny fake project for unit tests
```

---

### Task 1: Scaffold and config loading

**Files:**
- Create: `requirements.txt`, `.gitignore` (`.venv/`, `__pycache__/`, `.pytest_cache/`, `.DS_Store`, `docs/.tmp*`), `portfolio/__init__.py`, `portfolio/config.py`, `tests/test_config.py`, `tests/fixtures/` (a `site.yaml`, one `projects/demo/project.yaml`, a fake `source/` with `paper.pdf`, `fig.png`, plus `projects/demo/tables/t.csv` and `projects/demo/code/a.py`)

**Interfaces:**
- Produces:
  - `class ConfigError(Exception)`
  - `@dataclass Figure(path: Path, caption: str)`
  - `@dataclass Table(path: Path, title: str, notes: str = "", decimals: int | None = None)`
  - `@dataclass CodeFile(path: Path, description: str = "")`
  - `@dataclass Download(path: Path, label: str)`
  - `@dataclass Link(name: str, url: str)`
  - `@dataclass Project(slug, title, label, date, order: int, tools: list[str], one_liner, question, approach, findings: list[str], headline: Figure, paper: Path, figures: list[Figure], tables: list[Table], code: list[CodeFile], downloads: list[Download], data_sources: list[Link], data_note: str, disclaimer: str, summary_html: str, publish: bool)`
  - `@dataclass Site(name, headline, bio, links: list[Link], cv: Path | None)`
  - `load_site(root: Path) -> Site`
  - `load_projects(root: Path) -> list[Project]` returns only `publish: true` projects (default true), sorted by `order`.
  - `safe_name(filename: str) -> str` lowercase, spaces/parentheses/other unsafe chars become `-`, collapses repeats, keeps the extension.
- Path rules: `paper`, `headline_figure.file`, `figures[].file`, `downloads[].file` resolve against `source` (after `expanduser`). `tables[].file` and `code` entries resolve against `projects/<slug>/`. `code` items are either a glob string or `{file, description}`. Glob results are sorted. `summary.md` (optional, in `projects/<slug>/`) is rendered with `markdown`. In `site.yaml`, any value starting with `TODO(owner)` is treated as unset (`""`/`None`, and links are dropped).

- [ ] **Step 1:** Create the venv and install: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`. Expected: installs cleanly.
- [ ] **Step 2: Write failing tests** in `tests/test_config.py`:
  - `test_loads_fixture_project`: `p = load_projects(FIX)[0]`; `p.slug == "demo"`, `p.paper.name == "paper.pdf"`, `p.paper.is_absolute()`, `p.tables[0].path == FIX/"projects/demo/tables/t.csv"`.
  - `test_missing_file_names_project_and_path`: a fixture copy with `paper: nope.pdf` raises `ConfigError` whose message contains `"demo"` and `"nope.pdf"`.
  - `test_unpublished_project_skipped`: with `publish: false`, `load_projects` returns `[]`.
  - `test_source_tilde_and_spaces`: monkeypatch `HOME` to a tmp dir containing `"EC 204/research paper (final)/paper.pdf"`; `source: "~/EC 204/research paper (final)"` resolves.
  - `test_safe_name`: `safe_name("research_paper An Bui.pdf") == "research_paper-an-bui.pdf"`; `safe_name("Fig (1).PNG") == "fig-1.png"`.
  - `test_code_glob_sorted_and_described`: `code: ["code/*.py", {file: code/a.py, description: "x"}]` gives the expected paths, and the explicit description wins for duplicates (no duplicate entries).
  - `test_todo_placeholders_unset`: `site.yaml` with `bio: "TODO(owner): ..."` and a link url `TODO(owner)` gives `site.bio == ""`, `site.links == []`.
- [ ] **Step 3:** Run `.venv/bin/pytest tests/test_config.py -v`. Expected: FAIL (import error).
- [ ] **Step 4:** Implement `portfolio/config.py` per the Interfaces above. Missing required keys (`title`, `label`, `paper`, `headline_figure`, `one_liner`, `at_a_glance`) also raise `ConfigError` naming the slug and key.
- [ ] **Step 5:** Run the tests. Expected: PASS.
- [ ] **Step 6:** `git add -A && git commit -m "feat: config loading and validation"`

### Task 2: CSV tables to HTML

**Files:** Create `portfolio/tables.py`, `tests/test_tables.py`

**Interfaces:**
- Consumes: `Table` (Task 1).
- Produces: `render_table(table: Table) -> str`: an HTML fragment `<figure class="table"><figcaption>{title}</figcaption><div class="table-scroll"><table>…</table></div><p class="table-notes">{notes}</p></figure>`.

Rules: read with `encoding="utf-8-sig"` and the `csv` module. The first row is the header (`<thead>`). The first column is the row label (`<th scope="row">`, left-aligned). Cells that parse as numbers, including leading `+`, trailing `%`/`*`, or wrapped in `()`, get `class="num"` (right-aligned). If `decimals` is set, round pure floats to that many places (leave strings like `+0.171***` untouched). Empty cells stay empty. Escape everything. Leave out the notes paragraph when notes are empty.

- [ ] **Step 1: Write failing tests:**
  - `test_header_and_row_labels`: a header in `<thead>`; the first cell of each body row is `<th scope="row">`.
  - `test_numeric_cells_right_aligned`: cells `"+0.171***"`, `"(0.035)"`, `"2.45%"`, `"-3.75"` get `class="num"`; `"Full sample, core CPI"` does not.
  - `test_decimals_rounding`: with `decimals=1`, `"8.957"` → `"9.0"`; `"+0.171***"` is unchanged.
  - `test_escaping_and_unicode`: a cell `"1962–1999 <x> & ×"` renders as `1962–1999 &lt;x&gt; &amp; ×`; a BOM-prefixed file has a clean first header.
  - `test_notes_omitted_when_empty`: no `table-notes` in the output.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5:** Commit `feat: render CSV tables as HTML`.

### Task 3: Code files to highlighted HTML

**Files:** Create `portfolio/code.py`, `tests/test_code.py`

**Interfaces:**
- Consumes: `CodeFile` (Task 1).
- Produces: `render_code(path: Path) -> str` (an HTML fragment with line numbers, `HtmlFormatter(linenos="table", cssclass="highlight")`), and `code_css() -> str` (the Pygments style CSS for `.highlight`, style `"friendly"`).

Lexer by extension: `.py` → Python, `.do`/`.ado` → Stata, `.js` → JavaScript, `.json` → JSON, anything else → `TextLexer`. Read as UTF-8 with `errors="replace"`.

- [ ] **Step 1: Write failing tests:**
  - `test_python_highlighted`: the output contains `class="highlight"` and a keyword span for `def`.
  - `test_stata_lexer_used`: a `.do` file with `xtreg y x, fe` renders without falling back to text (assert `"xtreg"` sits inside a span with a token class).
  - `test_unknown_extension_plain`: `.xyz` renders with its content escaped.
- [ ] **Step 2–4:** fail → implement → pass. **Step 5:** Commit `feat: syntax-highlight code files`.

### Task 4: Site assembly, templates, styling, CLI

**Files:** Create `portfolio/site.py`, `build.py`, `templates/base.html`, `templates/home.html`, `templates/project.html`, `templates/code.html`, `static/site.css`, `static/lightbox.js`, `tests/test_site.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces:
  - `build_site(root: Path, out: Path) -> None`: loads the config (any `ConfigError` propagates before `out` is touched), renders into `out.parent/".tmp-build-<random>"`, then replaces `out` atomically (`shutil.rmtree(out)`, then `os.replace(tmp, out)`). On any exception it removes the tmp dir and leaves `out` unchanged.
  - Output layout: `index.html`; `static/…` (plus `static/code.css` from `code_css()`); `projects/<slug>/index.html`; `projects/<slug>/files/<safe_name>` for the paper, figures and downloads (table CSVs are rendered inline only, not copied); `projects/<slug>/code/<safe_name>.html` plus the raw file at `projects/<slug>/code/<safe_name>` for download; `cv.pdf` at the root if set. Also write an empty `.nojekyll`.
  - Name collisions inside one project's `files/` or `code/`: prefix with the safe name of the parent folder (`06-charts-chart_q3_event_study.png`); if that still collides, raise `ConfigError`.
  - `build.py`: `python build.py` builds `docs/` from the repo root. `python build.py --serve [PORT=8000]` builds, then serves `docs/` with `http.server`. It prints `ConfigError` messages without a traceback and exits with code 1.
- Templates follow the spec's "Pages" section exactly (order of sections, buttons, prev/next, back link). Omit any section or button with no content. The home cards use the headline figure as a thumbnail (same file, CSS `object-fit: cover`, `loading="lazy"`). The "Read the paper" link uses `target="_blank" rel="noopener"`. Tables after the second sit inside `<details><summary>More tables (N)</summary>`. Figure gallery images link to the full file; `lightbox.js` (under 60 lines, no dependencies) enlarges on click, closes on Esc/click, and the plain links keep working without JS. Each page has `<meta name="viewport">`, a `<title>` (`{project title} | An Bui` / `An Bui | Research`) and a `<meta name="description">` from the one-liner/headline. Fonts: "Source Serif 4" for headings and "Inter" for body, via Google Fonts, with system fallbacks.

- [ ] **Step 1: Write failing tests** (they use `tests/fixtures`, plus a second fixture project `bare` with only the required keys):
  - `test_build_writes_pages`: `index.html`, `projects/demo/index.html`, `projects/demo/files/paper.pdf` and `.nojekyll` exist.
  - `test_all_links_resolve`: parse every `href`/`src` in `out/**/*.html` (`html.parser`). Skip `http(s):`, `mailto:` and `#…`. Each relative target, resolved against the page's folder (stripping `#`/`?`), exists.
  - `test_failed_build_keeps_old_site`: build once, write `out/marker`, break the fixture (delete `fig.png` in a copy), then `build_site` raises `ConfigError` and `out/marker` still exists with no leftover `.tmp-build-*`.
  - `test_unpublished_leaves_no_trace`: with `publish: false` on `demo`, there is no `projects/demo` and `"demo"` does not appear in `index.html`.
  - `test_bare_project_omits_empty_sections`: the `bare` page has no `id="tables"`, `id="code"` or `Code</a>` button.
  - `test_name_collision_prefixed`: two figures `a/x.png` and `b/x.png` become `a-x.png` and `b-x.png`.
  - `test_relative_links_only`: no `href="/` or `src="/` in any output HTML.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement `site.py`, `build.py`, the templates, CSS and JS.
- [ ] **Step 4:** Run the full suite `.venv/bin/pytest -v`. Expected: PASS.
- [ ] **Step 5:** Commit `feat: assemble static site with templates and styling`.

### Task 5: Real content for the three projects

**Files:**
- Create: `tools/curate_code.py`, `site.yaml`, `projects/bonds-stop-hedging/{project.yaml,tables/*.csv,code/*.py}`, `projects/intel-initiation/{project.yaml,tables/*.csv,code/**}`, `projects/external-debt-market-cap/{project.yaml,tables/*.csv,code/research_do-file.do}`, `tests/test_content.py`

**Interfaces:** Consumes everything above. Produces the real `docs/` site.

**Sources** (absolute):
- Bonds: `/Users/Kafe/Desktop/researches/stock bonds research`
- Intel: `/Users/Kafe/Desktop/researches/Intel_Equity_Research_Project`
- EC 204: `/Users/Kafe/Desktop/EC 204/research paper (final)`

**`tools/curate_code.py`** (run once, re-runnable) copies:
- Bonds: every `scripts/*.py` **except** `build_paper.py`, `build_exhibits_docx.py`, `captions.py`. These already use relative `ROOT`, so copy them unchanged.
- Intel: `07_Build_Scripts/model/{hist,proj,val,val2}.py` and `07_Build_Scripts/charts/{quant,charts2,cover,val2_chart,run}.py` into `code/model/` and `code/charts/`. Rewrite paths with this exact mapping (literal string replace, longest prefix first), giving paths relative to the project root:
  - `/mnt/project-files/intel-report/step3-model/` → `02_Financial_Model/`
  - `/mnt/project-files/intel-report/step4-quant/` → `04_Quant_Analysis/`
  - `/mnt/project-files/intel-report/step5-valuation/` → `05_Valuation_Scenarios_Risks/`
  - `/mnt/project-files/intel-report/step8-report/charts_v2/` and `.../step8-report/charts/` → `06_Charts/`
  - `/tmp/build/recalc/m.xlsx` → `02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx`
  - `/tmp/q/` → `07_Build_Scripts/charts/`

  Then add a one-line comment at the top of each Intel file: `# Run from the project root folder.` Logic stays unchanged. `charts/events.json` and `charts/roll.json` are inputs, not code to show, so leave them out.
- EC 204: `research_do-file.do` unchanged.

**Tables** (hand-curated CSVs, paper numbering; numbers as in the paper):
- Bonds: `table2_summary_stats.csv` (from `03_Exploratory/table2_summary_stats.csv`, readable headers, 2 dp); `table3_main_regressions.csv` (from `04_Core_Analysis/table5_main_regressions.csv`, first header cell "Variable", keep the stars and SE rows); `table4_threshold.csv` (from `table6_threshold.csv` as is); `table6_6040_by_regime.csv` (from `06_Portfolio/table11_6040_by_regime.csv`: rows "Below tipping point…" and "Above tipping point…" plus "All months"; columns Months, 60/40 return %, 60/40 volatility %, Stock-bond correlation, Avg bond return in bad stock months %, % bad stock months bonds also down; 1–2 dp); `tableB3_out_of_sample_rmse.csv` (values transcribed from Table B3 in `09_Paper/paper_text.md`). The titles and notes come from the paper's own captions.
- Intel: `scenarios.csv` (bear/base/bull price target, probability 25/50/25 and the weighted target, taken from `05_Valuation_Scenarios_Risks/Step6_Scenarios.md`/`valuation_results.json`; it must reconcile to the US$55 target in the report); `valuation_methods.csv` (SOTP, DCF, comps values from `valuation_results.json`).
- EC 204: `table2_summary_stats.csv` (from `SummaryStats.rtf`: Market Cap 43.79/47.78/0.05/322.71/589; Ext. Debt 44.67/29.70/1.15/167.52/589; GDP per capita 4988.63/3138.96/573.40/15395.03/589; Inflation 7.20/8.18/−3.75/72.43/589; Trade 66.85/32.00/22.11/186.68/589; Domestic Credit 52.44/36.49/4.12/194.17/589). `table3_regressions.csv` holds all 7 columns, transcribed from `research_log.log`: coefficient rows with stars (*** p<0.01, ** p<0.05, * p<0.1) and SE rows in parentheses (3 dp; 2 dp for |coef| ≥ 10). Rows: Ext. Debt, ln(GDP per capita), Ext. Debt × ln(GDPpc), Inflation, Trade, Domestic Credit, Observations (589), R² (within R² for FE columns, labelled in the notes), Country FE, Year FE. Notes: "Clustered standard errors (41 countries) in parentheses. Column 7's dependent variable is ln(Market Cap.)."

**`project.yaml` content:** follow the spec's sketch and table. Headline figures: bonds `08_Exhibits/figures/fig1_150yr_correlation.png`; Intel `06_Charts/chart_v1_football_field.png`; EC 204 `figure1.png`. Figures: bonds fig1–fig7 + figA1; Intel all of `06_Charts` except `cover_price.png`; EC 204 `figure1.png` only. Downloads: Intel `02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx` ("Financial model (Excel)"); none for the others. Data sources: bonds FRED (https://fred.stlouisfed.org), Shiller (http://www.econ.yale.edu/~shiller/data.htm), Yahoo Finance (https://finance.yahoo.com); EC 204 World Bank WDI (https://databank.worldbank.org/source/world-development-indicators); Intel's company releases (https://www.intc.com/news-events/press-releases). Draft `one_liner`, `question`, `approach` and `findings` from each paper's abstract/takeaways, using **only numbers stated in the paper** (e.g. bonds: 2.45% tipping point, −0.26 vs +0.25, ~2 pp 60/40 volatility; Intel: Underperform, US$55 target vs US$82.55; EC 204: no significant effect of external debt once country and year fixed effects are included). Dates: bonds 2026-11; Intel 2026-04; EC 204 2026-04. Order: bonds 1, Intel 2, EC 204 3.

**`site.yaml`:** `name: An Bui`; `headline: "Economics & finance research: macro-finance, equity research, econometrics"`; `bio`, links, `cv` set to `TODO(owner): …` placeholders.

- [ ] **Step 1: Write failing tests** in `tests/test_content.py` (they build the real repo into a tmp dir):
  - `test_real_build_succeeds`: `build_site(ROOT, tmp)` gives 3 project pages.
  - `test_no_working_material_published`: no output path contains `planning`, `literature`, `research_log`, `previous_drafts`, `02_data`, `.dta`, `readme`; no file under `tmp` contains `/mnt/project-files`, `/tmp/build` or `/tmp/q`.
  - `test_curated_code_selection`: the bonds code has no `build_paper`, `build_exhibits_docx` or `captions`; the Intel code has no `.js`.
  - `test_ec204_table3_values`: the CSV includes `-0.188` with `(0.140)` in column (1) and `0.831***` with `(0.208)` in column (7); it has 7 data columns.
  - `test_intel_scenarios_reconcile`: the probability-weighted target in `scenarios.csv` rounds to 55.
  - `test_bonds_data_note`: the bonds page contains "Data not redistributed" and `build_dataset`.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Write `tools/curate_code.py`, run it, then create the tables, YAMLs and `site.yaml`.
- [ ] **Step 4:** Run `.venv/bin/pytest -v`. Expected: all PASS. Then run `.venv/bin/python build.py`. Expected: `docs/` is built with no errors.
- [ ] **Step 5:** Commit `feat: add three research projects` (including `docs/`).

### Task 6: Visual check, README, publish instructions

**Files:** Create `README.md`, `.claude/launch.json` (a `portfolio` config: `.venv/bin/python build.py --serve 8000`, port 8000). Modify templates/CSS as needed.

- [ ] **Step 1:** Start the preview (`preview_start {name: "portfolio"}`). Check the home page and every project page at desktop width and at the `mobile` preset: no horizontal scroll, readable tables (they scroll inside `.table-scroll`), the lightbox works, the PDF opens in a new tab, and the console has no errors. Fix and re-check.
- [ ] **Step 2:** Write the README: what the site is; `python build.py` / `--serve`; **"Add a project"** (make `projects/<slug>/project.yaml` by copying an existing one, add tables/code, then build); the `publish: false` switch; replacing the `TODO(owner)` placeholders; **Publishing on GitHub Pages** (create a GitHub repo, `git remote add origin …`, `git push -u origin main`, Settings → Pages → Branch `main`, folder `/docs`; and that naming the repo `<username>.github.io` gives the shortest URL).
- [ ] **Step 3:** Run `.venv/bin/pytest -v`, then `.venv/bin/python build.py`. Expected: PASS and a clean build.
- [ ] **Step 4:** Commit `docs: README and publish instructions`. Take screenshots of the home page and one project page for the owner.
