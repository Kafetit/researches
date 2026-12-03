"""Copy the analysis scripts shown on the site into projects/<slug>/code/.

Re-runnable. Logic is never changed: Intel's hard-coded sandbox paths are rewritten
to paths relative to the project folder, and working-note wording (WORDING) is removed.
"""
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parent.parent
BONDS = Path("/Users/Kafe/Desktop/researches/stock bonds research")
INTEL = Path("/Users/Kafe/Desktop/researches/Intel_Equity_Research_Project")
EC204 = Path("/Users/Kafe/Desktop/EC 204/research paper (final)")
PJM = Path("/Users/Kafe/Desktop/researches/pjm/pjm-datacenter-capacity-study")
FED = Path("/Users/Kafe/Desktop/researches/fed forward guidance")

BONDS_SKIP = {"build_paper.py", "build_exhibits_docx.py", "captions.py"}
INTEL_FILES = {
    "model": ["hist.py", "proj.py", "val.py", "val2.py"],
    "charts": ["quant.py", "charts2.py", "cover.py", "val2_chart.py", "run.py"],
}
# Working-note wording reworded in published copies (code and Excel model).
WORDING = [
    ("DRAFT 12-month price target", "12-month price target"),
    (" Pending Tony's review", ""),
    ("Football field and draft price target", "Football field and price target"),
    ('f"Draft target ${PT}"', 'f"Target ${PT}"'),
    ("Exhibit 5 (draft). ", "Exhibit 5. "),
]
# Longest prefixes first.
INTEL_PATHS = [
    ("/mnt/project-files/intel-report/step8-report/charts_v2/", "06_Charts/"),
    ("/mnt/project-files/intel-report/step8-report/charts/", "06_Charts/"),
    ("/mnt/project-files/intel-report/step5-valuation/", "05_Valuation_Scenarios_Risks/"),
    ("/mnt/project-files/intel-report/step4-quant/", "04_Quant_Analysis/"),
    ("/mnt/project-files/intel-report/step3-model/", "02_Financial_Model/"),
    ("/tmp/build/recalc/m.xlsx", "02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx"),
    ("/tmp/q/", "07_Build_Scripts/charts/"),
]


def reword(text: str) -> str:
    for old, new in WORDING:
        text = text.replace(old, new)
    return text


def fresh(dir_: Path) -> Path:
    if dir_.exists():
        shutil.rmtree(dir_)
    dir_.mkdir(parents=True)
    return dir_


def main() -> None:
    out = fresh(REPO / "projects/bonds-stop-hedging/code")
    for f in sorted((BONDS / "scripts").glob("*.py")):
        if f.name not in BONDS_SKIP:
            (out / f.name).write_text(reword(f.read_text(encoding="utf-8")), encoding="utf-8")

    base = fresh(REPO / "projects/intel-initiation/code")
    for sub, names in INTEL_FILES.items():
        (base / sub).mkdir()
        for name in names:
            text = (INTEL / "07_Build_Scripts" / sub / name).read_text(encoding="utf-8")
            for old, new in INTEL_PATHS:
                text = text.replace(old, new)
            text = reword(text)
            leftover = [m for m in ("/mnt/", "/tmp/") if m in text]
            if leftover:
                raise SystemExit(f"{sub}/{name}: unmapped path prefix {leftover}")
            (base / sub / name).write_text("# Run from the project root folder.\n" + text, encoding="utf-8")

    out = fresh(REPO / "projects/external-debt-market-cap/code")
    shutil.copy2(EC204 / "research_do-file.do", out / "research_do-file.do")
    out = fresh(REPO / "projects/pjm-capacity-auction/code")
    for f in ["src/model.py", "src/analysis.py", "src/what_if.py", "src/style.py", "tests/test_model.py"]:
        (out / Path(f).parent).mkdir(exist_ok=True)
        (out / f).write_text(reword((PJM / f).read_text(encoding="utf-8")), encoding="utf-8")
    out = fresh(REPO / "projects/fed-forward-guidance/code")
    shutil.copy2(FED / "warsh_fg_study.R", out / "warsh_fg_study.R")
    print("Curated code copied.")


def clean_intel_model() -> None:
    """Copy the Excel model with the internal draft/review note reworded.

    Edits the sheet XML text only, so formulas, formatting and charts are untouched.
    The original file is never modified.
    """
    import zipfile

    src = INTEL / "02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx"
    dst = REPO / "projects/intel-initiation/downloads/Intel_Financial_Model_2026-04-24.xlsx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("xl/") and item.filename.endswith(".xml"):
                text = data.decode("utf-8")
                data = reword(text).encode("utf-8")
            zout.writestr(item, data)
    print("Cleaned Excel model copied.")


if __name__ == "__main__":
    main()
    clean_intel_model()
