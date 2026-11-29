# Research Portfolio Site: Design

Date: 2026-11-29. Status: approved by the owner 2026-11-29.

## Intent

A public website with a single link the owner (An Bui) can paste into job applications.
An employer clicks it, understands each research project within about 60 seconds
(the question, the method and the key result, plus one headline chart), and can then
choose to go deeper into the full paper, the code, and the figures and tables.

The owner has three projects now and will add more later. Adding one should take
minutes: point the site at a project folder, list which files to feature, and rebuild.

## Goals

- **Readable in 60 seconds.** Every project page opens with an "at a glance" block:
  the question, the approach, 2–3 key findings and the headline figure.
- **Depth one click away.** The full paper (PDF), the code (readable in the browser with
  syntax highlighting, and downloadable), the figure gallery, the tables as real HTML
  tables, and models (e.g. the Excel file) as downloads.
- **Professional and simple to navigate.** A home page with project cards, one page per
  project, and a consistent layout across projects. It works on phones and has no
  dead links.
- **Fast and free.** It's a static site with no framework, loads instantly, and is
  hosted on GitHub Pages.
- **Easy to add a project.** One settings file per project and one build command.

## Non-goals

- No upload UI, CMS, accounts, comments, blog, search or analytics.
- Don't publish whole project folders. The site shows a curated selection.
- No dark mode, multiple languages, or custom domain (a domain can be added later
  without changing the build).

## Anti-goals (failure even if it "works")

- Showing working material: planning notes, research logs, earlier drafts, chat-workflow
  notes, or READMEs written for the owner rather than an employer.
- Republishing raw third-party data (Yahoo Finance, Shiller, World Bank extracts).
  Link to the sources instead.
- A slow site, or one that looks like a generic student template.
- Broken links or missing files on the live site.

## Approaches considered

1. **A Python build script plus one settings file per project (chosen by the owner).**
   The script reads the settings, copies only the selected files, and writes plain
   HTML/CSS. It has full control over the look and fits the owner's existing Python
   skills. Trade-off: a build step after every change.
2. **A ready-made research site tool (Quarto, or a Hugo academic theme).** Polished
   out of the box, but each project has to fit the tool's structure, and changing the
   look means learning the tool.
3. **Hand-written HTML per project.** There's nothing to install, but every project
   is copy-and-edit work and the pages drift apart in style.

Streamlit was ruled out: a free app takes 30 seconds or more to wake up, which eats
the 60-second window.

## The projects (current content)

| Slug | Source folder | Label | Feature |
|---|---|---|---|
| `bonds-stop-hedging` | `~/Desktop/researches/stock bonds research/` | Working paper | `09_Paper/Bui_2026_When_Bonds_Stop_Hedging.pdf`; figures from `08_Exhibits/figures/` (fig1 = headline candidate); selected tables from the step folders' CSVs (main regressions, threshold, 2022 out-of-sample, 60/40 by regime); all `scripts/*.py` |
| `intel-initiation` | `~/Desktop/researches/Intel_Equity_Research_Project/` | Equity research | The `01_Report` PDF; `02_Financial_Model` xlsx (download); `06_Charts` (football field or EPS scenarios = headline candidate); Python under `07_Build_Scripts/model` and `charts` (the Node report-builder scripts are optional) |
| `external-debt-market-cap` | `~/Desktop/EC 204/research paper (final)/` | Course paper (EC 204) | `research_paper An Bui.pdf` (Apr 30 final, **not** `research_paper.pdf`); `figure1.png` (headline); `research_do-file.do`; Summary Statistics (Table 2) and Regression Results (Table 3, all 7 columns) rebuilt as CSV from `research_log.log` |

Never featured: `00_Planning`, `01_Literature`, `Research_Log.md`, the research
notes, `08_Previous_Drafts`, the raw data, `.dta` files, and the source folders'
READMEs.

## How it works

### Repository layout (`~/research-portfolio`, a git repo)

```
site.yaml                  # owner name, headline, short bio, links (CV, email, LinkedIn, GitHub)
projects/<slug>/project.yaml
projects/<slug>/tables/*.csv   # hand-made tables (e.g. EC 204 Table 3)
projects/<slug>/summary.md     # optional longer write-up shown under "At a glance"
assets/                    # CV PDF, profile photo (optional)
build.py                   # the build script
templates/                 # Jinja2 HTML templates
static/                    # site.css, small vanilla JS (figure lightbox)
docs/                      # BUILD OUTPUT, committed; GitHub Pages serves this folder
design/                    # this document
tests/
```

The output goes to `docs/` because GitHub Pages can serve that folder from the main
branch with no CI. This design doc therefore lives in `design/`, not `docs/`.

### project.yaml (sketch)

```yaml
title: "When Bonds Stop Hedging: Inflation and the Stock-Bond Correlation"
label: Working paper            # free text badge
date: 2026-11
order: 1                        # position on the home page
tools: [Python, statsmodels, arch]
source: "~/Desktop/researches/stock bonds research"   # base for relative paths below
one_liner: "..."                # shown on the home-page card
at_a_glance:
  question: "..."
  approach: "..."
  findings: ["...", "...", "..."]
headline_figure: { file: 08_Exhibits/figures/fig1_150yr_correlation.png, caption: "..." }
paper: 09_Paper/Bui_2026_When_Bonds_Stop_Hedging.pdf
downloads:                      # optional extra files, e.g. the Excel model
  - { file: ..., label: "Financial model (Excel)" }
figures:   [ { file: ..., caption: ... }, ... ]
tables:    [ { file: ..., title: ..., notes: ..., decimals: 2 }, ... ]   # file relative to source, or tables/... in repo
code:      [ scripts/*.py ]     # globs allowed
data_sources: [ { name: FRED, url: ... }, ... ]
disclaimer: "Educational exercise. Not investment advice."   # optional
```

### Build (`python build.py`)

1. Validate `site.yaml` and every `project.yaml`. If any referenced file is missing,
   stop with a clear message naming the project and path. Never publish a partial site.
2. Copy only the referenced files into `docs/projects/<slug>/files/`, with filenames
   made URL-safe (no spaces).
3. Render the code files to HTML with Pygments (Python, Stata, JavaScript), with a
   "Download" link to the raw file.
4. Render the tables from CSV to HTML (title, notes, number formatting, right-aligned
   numbers).
5. Write `docs/index.html` (home), one `docs/projects/<slug>/index.html` per project,
   and copy `static/`.
6. Clear `docs/` before each build so removed files don't linger.

`python build.py --serve` builds and then serves `docs/` locally for a preview.

### Pages

**Home:** the name and a one-line headline, a 2–3 sentence bio, and links (CV PDF,
email, LinkedIn, GitHub as configured). Below that, the project cards in `order`:
thumbnail of the headline figure, title, label badge, date, tools, and the one-liner.

**Project page (top to bottom):**
1. Title, label, date, tools; buttons: **Read the paper** (opens the PDF in a new tab),
   **Code**, and any extra downloads (e.g. Excel model).
2. **At a glance:** question, approach, key findings (bullets), headline figure with caption.
3. **Figures:** gallery; click to enlarge.
4. **Tables:** HTML tables, collapsed after the first two to keep the page short.
5. **Code:** a list of files with one-line descriptions, each linking to its highlighted page.
6. Data sources, and a disclaimer where set.
7. Back to all projects; previous/next project links.

**Look:** a clean editorial style: white background, dark text, one muted accent colour,
a serif for headings with a sans-serif for body text (Google Fonts or system fonts), a
generous line length limit, and a responsive single column on phones. No JS framework.

## Content

- The owner wrote the papers. **Claude drafts** the one-liners, "at a glance" text and
  captions from each paper, and **the owner reviews and edits** them before publishing.
- The EC 204 Table 3 is rebuilt from the regression output in `research_log.log`
  (coefficients, clustered SEs, stars, N, R²), because the exported `ResultsTable.txt`
  only has column 1.
- The owner's name appears as "An Bui" (taken from the paper filenames). The bio,
  contact links and CV come from the owner. Until they arrive, `site.yaml` holds
  clearly marked placeholders.

## Hosting

A GitHub repo with Pages serving `main` → `/docs`, giving the URL
`https://<username>.github.io/<repo>/` (or `https://<username>.github.io/` if the repo
is named `<username>.github.io`). The owner creates the GitHub account/repo and the
Pages setting. Claude can prepare the commands. All links in the generated HTML are
relative, so the site works at either URL and in a local preview.

## Testing

- pytest: the build succeeds on the real configs; every `href`/`src` in `docs/`
  resolves to a file; a missing file in a config fails the build with a readable
  error; excluded material (planning notes, drafts, raw data) never appears in `docs/`.
- A manual check in the browser at desktop and phone widths before publishing.

## Decided by the owner

- A public link for job applications, read in about 60 seconds, with depth on demand.
- Approach 1 (Python build script plus a settings file per project).

## Claude's calls (open to change)

- The repo location `~/research-portfolio`; output in `docs/`; GitHub Pages hosting.
- The stock-bond paper is labelled "Working paper" while it is still in draft.
- The headline figures listed above, the curated file lists, and leaving out raw data.
- Jinja2 + PyYAML + Markdown + Pygments as the only dependencies.
- The PDF opens in the browser's own viewer rather than an embedded viewer
  (embedded viewers are unreliable on phones).

## Settled after the builder check

- **Code is shown from curated copies stored in the repo** (`projects/<slug>/code/`),
  not straight from the source folders. Only the analysis scripts go up. Scripts that
  only produce the Word files are left out (`build_paper.py`, `build_exhibits_docx.py`,
  `captions.py`, and the Intel Node `report/` scripts). Hard-coded sandbox paths (for
  example `/mnt/project-files/...` in Intel's `val.py`/`val2.py`) are replaced with
  relative paths. The logic stays unchanged. *(Claude's call.)*
- **Tables use the paper's numbering and titles.** Every table shown is a tidy CSV in
  `projects/<slug>/tables/`, built from the source CSVs or the paper. Columns get
  readable names and the numbers are rounded. The 2022 out-of-sample result uses the
  paper's RMSE table (B3), not the prediction series. The schema needs no
  column-mapping options. *(Claude's call.)*
- **A `publish: false` flag** per project leaves it out of the build entirely (no
  card, no page, no files), so the site can launch without an unfinished project and
  still have no dead links. *(Claude's call.)*
- **The Intel Excel model ships as a download.** Its Historicals sheet comes from
  Intel's own earnings releases (cited in the sheet), which are public.
- **No data is published, raw or cleaned** (owner approved). The stock-bond page carries a note: "Data not redistributed", with links to FRED, Shiller and Yahoo Finance and a pointer to `build_dataset.py`, which rebuilds it. The owner will change the paper's "all code and data are available" sentence to "available on request" or "rebuildable from the scripts".
- **The stock-bond paper is published at launch, labelled "Working paper"** (owner approved).

## Left to the builder

- The exact visual details within the style above, the template structure, and CSS.
- Which tables and figures beyond the headline ones, within the lists above.
- One-line descriptions for the code files.
