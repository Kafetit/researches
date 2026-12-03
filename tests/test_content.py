"""Checks on the real site content (needs the owner's source folders on this machine)."""
import csv
import zipfile
from pathlib import Path

import pytest

from portfolio.site import build_site

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(
    not Path("~/Desktop/researches").expanduser().is_dir(), reason="source folders not on this machine"
)


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    o = tmp_path_factory.mktemp("site") / "docs"
    build_site(ROOT, o)
    return o


def test_real_build_succeeds(out):
    pages = sorted(p.parent.name for p in (out / "projects").glob("*/index.html"))
    assert pages == ["bonds-stop-hedging", "external-debt-market-cap", "fed-forward-guidance", "intel-initiation",
                     "pjm-capacity-auction"]


def test_no_working_material_published(out):
    banned = ["00_planning", "01_literature", "research_log", "previous_drafts", "02_data", ".dta", "readme",
              "fred.csv", "replication", "events.csv"]
    for p in out.rglob("*"):
        rel = str(p.relative_to(out)).lower()
        assert not any(b in rel for b in banned), rel
        if p.is_file() and p.suffix in {".html", ".py", ".do", ".js", ".css", ".csv"}:
            text = p.read_text(encoding="utf-8", errors="ignore")
            for s in ["/mnt/project-files", "/tmp/build", "/tmp/q", "Pending Tony's review", "TODO(owner)"]:
                assert s not in text, f"{rel}: {s}"


def test_excel_model_cleaned(out):
    xlsx = next((out / "projects/intel-initiation/files").glob("*.xlsx"))
    with zipfile.ZipFile(xlsx) as z:
        assert z.testzip() is None
        assert not any(b"Pending Tony" in z.read(n) or b"DRAFT 12-month" in z.read(n) for n in z.namelist())


def test_curated_code_selection(out):
    bonds = {p.name for p in (out / "projects/bonds-stop-hedging/code").iterdir()}
    assert not any(n.startswith(("build_paper", "build_exhibits_docx", "captions")) for n in bonds)
    assert "build_dataset.py" in bonds
    intel = list((out / "projects/intel-initiation/code").iterdir())
    assert not any(p.suffix == ".js" for p in intel)


def test_ec204_table3_values():
    rows = list(csv.reader(open(ROOT / "projects/external-debt-market-cap/tables/table3_regressions.csv")))
    assert len(rows[0]) == 8
    assert rows[1][1] == "-0.188" and rows[2][1] == "(0.140)"
    assert rows[3][7] == "0.831***" and rows[4][7] == "(0.208)"


def test_intel_scenarios_reconcile():
    rows = {r[0]: r[1:] for r in csv.reader(open(ROOT / "projects/intel-initiation/tables/scenarios.csv"))}
    probs = [float(x.rstrip("%")) / 100 for x in rows["Probability"]]
    values = [float(x.lstrip("$")) for x in rows["12-month value (sum-of-the-parts)"]]
    assert round(sum(p * v for p, v in zip(probs, values))) == 55


def test_bonds_data_note(out):
    html = (out / "projects/bonds-stop-hedging/index.html").read_text()
    assert "Data not redistributed" in html and "build_dataset" in html
    assert "Working paper" in html


def test_intel_disclaimer(out):
    html = (out / "projects/intel-initiation/index.html").read_text()
    assert "Educational exercise. Not investment advice." in html


def test_no_draft_wording_published(out):
    for p in list((out / "projects").rglob("code/*")):
        if p.suffix in {".py", ".do"}:
            assert "draft" not in p.read_text(encoding="utf-8").lower(), p.name
    xlsx = next((out / "projects/intel-initiation/files").glob("*.xlsx"))
    with zipfile.ZipFile(xlsx) as z:
        assert not any(b"draft" in z.read(n).lower() for n in z.namelist())


def test_pjm_project_published(out):
    html = (out / "projects/pjm-capacity-auction/index.html").read_text()
    for s in ["Pinned at the Cap", "Working paper", "$208", "6.3"]:
        assert s in html, s
    files = {p.name for p in (out / "projects/pjm-capacity-auction/files").iterdir()}
    assert "bui_2026_pinned_at_the_cap.pdf" in files
    assert not any(n.endswith(".docx") or n.endswith(".js") for n in files)


def test_pjm_tables_match_paper():
    t = ROOT / "projects/pjm-capacity-auction/tables"
    backtest = list(csv.reader(open(t / "table2_backtest.csv")))
    assert backtest[1] == ["2026/27", "$329.17", "$329.17", "$388.57", "$396.95", "+2.2%"]
    attrib = list(csv.reader(open(t / "table3_attribution.csv")))
    assert attrib[3] == ["2028/29", "16,436", "$208", "6.3", "4.1–7.6", "6.3"]
    assert attrib[2][2] == "$213"  # paper rounds half up
    risk = list(csv.reader(open(t / "table4_forecast_risk.csv")))
    assert risk[-1] == ["60%", "328", "4.9", "$0.35"]


def test_home_order_newest_research_first(out):
    html = (out / "index.html").read_text()
    pos = [html.index(f"projects/{s}/index.html") for s in
           ["fed-forward-guidance", "bonds-stop-hedging", "pjm-capacity-auction", "intel-initiation",
            "external-debt-market-cap"]]
    assert pos == sorted(pos)


def test_fed_project_published(out):
    d = out / "projects/fed-forward-guidance"
    html = (d / "index.html").read_text()
    for s in ["Off the Script", "Working paper", "3.90", "Data not redistributed"]:
        assert s in html, s
    files = {p.name for p in (d / "files").iterdir()}
    assert "bui_2026_off_the_script.pdf" in files
    assert not any(n.endswith((".docx", ".zip", ".csv")) for n in files)
    assert (d / "code/warsh_fg_study.r.html").exists()


def test_fed_tables_match_paper():
    t = ROOT / "projects/fed-forward-guidance/tables"
    desc = list(csv.reader(open(t / "table2_day_type.csv")))
    assert desc[1] == ["2-year yield", "8.06", "9.30", "4.61", "8.67", "4.62", "4.00"]
    assert desc[2] == ["", "(6.18)", "(7.25)", "(4.47)", "(5.69)", "(2.20)", "(3.14)"]
    assert desc[-1] == ["2-year, FOMC day relative to data day", "0.87", "", "", "1.87", "", ""]
    rows = list(csv.reader(open(t / "table3_regressions.csv")))
    reg = {r[0]: i for i, r in enumerate(rows) if r[0]}
    i = reg["Data × Post"]
    assert rows[i][2] == "-3.90***" and rows[i + 1][2] == "(0.94)"
    assert rows[reg["Observations"]][1:] == ["1,197", "1,195", "1,195", "1,195", "333", "947", "198"]
    assert rows[reg["SEP meeting"]][1] == "" and rows[reg["SEP meeting"] + 1][1] == ""
    perm = list(csv.reader(open(t / "table4_permutation.csv")))
    assert perm[3][1:5] == ["1.18", "1.37", "8", "0.810"]
