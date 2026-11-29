# researches

Includes my researches on macro and stocks, mostly done by quantitative and fundamentals analysis methods.

A static website that presents research projects to employers. Each project gets a page that can be
read in about 60 seconds (the question, approach, key findings and a headline chart), with the full
paper, figures, tables and code one click away.

The site is generated from settings files by `build.py` into `docs/`, which GitHub Pages serves.

## Build and preview

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # first time only
.venv/bin/python build.py            # rebuild docs/
.venv/bin/python build.py --serve    # rebuild, then preview at http://localhost:8000
.venv/bin/pytest -q                  # run the checks
```

If a file listed in a settings file is missing, the build stops, names the project and the file,
and leaves the existing `docs/` untouched.

## Your details

Edit `site.yaml`. Any value that still starts with `TODO(owner)` is hidden on the site, so you can
fill them in one at a time. To add a CV, put the PDF at `assets/cv.pdf` and set `cv: assets/cv.pdf`.

## Add a project

1. Copy an existing settings file, e.g. `projects/external-debt-market-cap/project.yaml`, to
   `projects/<new-slug>/project.yaml` (the folder name becomes the page's web address).
2. Set `source:` to the project's folder on your computer. Paths for `paper`, `headline_figure`,
   `figures` and `downloads` are relative to that folder. Prefix a path with `repo:` to use a file
   stored inside `projects/<new-slug>/` instead.
3. Write the `one_liner` and the `at_a_glance` question, approach and findings. These are what an
   employer reads first.
4. Tables: save each one as a tidy CSV in `projects/<new-slug>/tables/` (first row = column headers,
   first column = row labels; leave the label empty for a standard-error row under a coefficient).
5. Code: copy the scripts you want to show into `projects/<new-slug>/code/` and list them under
   `code:` (a single entry like `"code/*.py"` picks up all of them).
6. Set `order:` to position it on the home page, then rebuild.

To hide a project without deleting it, add `publish: false` to its `project.yaml`.

Helper scripts used for the current projects (re-runnable):
- `tools/curate_code.py` copies the selected scripts into the repo (it fixes Intel's old workspace
  paths) and makes the cleaned copy of the Intel Excel model.
- `tools/make_tables.py` rebuilds the bonds paper's tables from its result CSVs.

## Publish on GitHub Pages

1. Create a GitHub account if you don't have one, then a new **public** repository. Naming it
   `<your-username>.github.io` gives the shortest address (`https://<your-username>.github.io/`).
   Any other name gives `https://<your-username>.github.io/<repo-name>/`.
2. In this folder:
   ```bash
   git remote add origin https://github.com/<your-username>/<repo-name>.git
   git push -u origin main
   ```
3. On GitHub: **Settings → Pages → Build and deployment → Source: Deploy from a branch**, then
   choose branch `main` and folder `/docs`, and save. The site is live within a minute or two.
4. After any change: rebuild, commit (including `docs/`), and push.
