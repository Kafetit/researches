"""Build the bonds, PJM and Fed papers' tables (paper numbering) from the project's result CSVs.

Mirrors the formatting in the paper's own exhibit script. Re-runnable.
"""
import csv
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BONDS = Path("/Users/Kafe/Desktop/researches/stock bonds research")
PJM = Path("/Users/Kafe/Desktop/researches/pjm/pjm-datacenter-capacity-study/outputs/tables")
OUT = REPO / "projects/bonds-stop-hedging/tables"
PJM_OUT = REPO / "projects/pjm-capacity-auction/tables"
FED = Path("/Users/Kafe/Desktop/researches/fed forward guidance/study/out")
FED_OUT = REPO / "projects/fed-forward-guidance/tables"


def read(rel):
    with open(BONDS / rel, newline="", encoding="utf-8-sig") as f:
        return list(csv.reader(f))


def write(name, rows, out=OUT):
    out.mkdir(parents=True, exist_ok=True)
    with open(out / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)


def pjm_tables():
    """PJM paper's Tables 2-4, formatted as printed in the paper."""
    def rows(name):
        with open(PJM / name, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    out = [["Delivery year", "Actual price", "Model price", "PJM no-collar", "Model no-collar", "Error"]]
    for r in rows("fig04_backtest.csv"):
        err = float(r["uncapped_error_pct"])
        out.append([r["delivery_year"]] + [f"${float(r[k]):.2f}" for k in
                    ("pjm_capped_price", "model_capped_price", "pjm_uncapped_price", "model_uncapped_price")]
                   + [f"{err:+.1f}%" if err else "0.0%"])
    write("table2_backtest.csv", out, PJM_OUT)

    out = [["Auction", "Data-center load (MW)", "Price without it", "Attributed ($B)", "Range ($B)", "Monitor ($B)"]]
    for r in rows("fig06_dc_attribution.csv"):
        if r["dc_definition"] != "above embedded":
            continue
        lo, hi = sorted([float(r["attributed_bn_high_offer_bound"]), float(r["attributed_bn_low_offer_bound"])])
        imm = r["imm_estimate_bn"]
        out.append([r["delivery_year"], f"{int(r['dc_mw']):,}", f"${int(float(r['cf_price_calibrated']) + 0.5)}",
                    f"{float(r['attributed_bn_calibrated']):.1f}", f"{lo:.1f}–{hi:.1f}",
                    f"{float(imm):.1f}" if imm else "n/a"])
    write("table3_attribution.csv", out, PJM_OUT)

    out = [["Share of forecast large load that appears", "Unneeded cost ($M/yr)", "Over 15 years ($B)",
            "Household $/month if shared"]]
    for r in rows("table_forecast_risk.csv"):
        out.append([f"{float(r['realized_share_of_forecast']):.0%}", f"{float(r['unneeded_cost_musd_per_year']):.0f}",
                    f"{float(r['unneeded_cost_bn_over_term']):.1f}",
                    f"${float(r['residential_usd_month_if_shared']):.2f}"])
    write("table4_forecast_risk.csv", out, PJM_OUT)
    print("PJM tables written.")


def main():
    # Table 2: summary statistics
    rows = read("03_Exploratory/table2_summary_stats.csv")
    out = [["Variable"] + rows[0][1:]]
    for r in rows[1:]:
        out.append([r[0], f"{int(float(r[1])):,}"] + [f"{float(x):.2f}" for x in r[2:]])
    write("table2_summary_stats.csv", out)

    # Table 3: main regressions, with the placebo-adjusted p row the paper adds
    rows = read("04_Core_Analysis/table5_main_regressions.csv")
    rows[0][0] = "Variable"
    body = rows[1:]
    body.insert(len(body) - 3, ["Placebo-adjusted p, core inflation", "", "", "", "0.037", "", "", ""])
    write("table3_main_regressions.csv", [rows[0]] + body)

    # Table 4: threshold regressions
    rows = read("04_Core_Analysis/table6_threshold.csv")
    head = rows[0]
    i_boot = head.index("Bootstrap p")
    out = [head + ["Placebo p"]]
    for k, r in enumerate(rows[1:]):
        r = list(r)
        r[i_boot] = "<0.001" if float(r[i_boot]) == 0 else f"{float(r[i_boot]):.3f}"
        out.append(r + (["0.025"] if k == 0 else [""]))
    write("table4_threshold.csv", out)

    # Table 6: 60/40 by inflation regime (transposed, as in the paper)
    rows = read("06_Portfolio/table11_6040_by_regime.csv")
    head, data = rows[0], {r[0]: dict(zip(rows[0], r)) for r in rows[1:]}
    cols = ["All months", "Below tipping point (core <= 2.45%)", "Above tipping point (core > 2.45%)",
            "Core <2%", "Core 2-3%", "Core 3-4%", "Core 4-6%", "Core >6%"]
    keep = [("months", "Months"), ("6040_vol_%", "60/40 volatility (% a year)"),
            ("stock_vol_%", "Stock volatility (%)"), ("bond_vol_%", "Bond volatility (%)"),
            ("corr", "Stock-bond correlation"), ("diversification_benefit_%", "Diversification benefit (%)"),
            ("6040_return_ann_%", "60/40 return (% a year)"), ("6040_sharpe_proxy", "Return / volatility"),
            ("worst_month_%", "Worst month (%)"), ("worst_12m_from_regime_month_%", "Worst 12 months (%)"),
            ("pct_months_both_down", "Months both fell (%)"),
            ("avg_bond_ret_in_bad_stock_months_%", "Avg. bond return when stocks fell >4% (%)"),
            ("pct_bad_stock_months_bonds_also_down", "Bonds also fell in those months (%)")]
    out = [["", "All", "≤ 2.45%", "> 2.45%", "< 2%", "2–3%", "3–4%", "4–6%", "> 6%"]]
    for key, label in keep:
        vals = []
        for c in cols:
            v = float(data[c][key])
            vals.append(f"{v:.0f}" if key == "months" else (f"{v:+.2f}" if key == "corr" else f"{v:.2f}"))
        out.append([label] + vals)
    write("table6_6040_by_regime.csv", out)

    # Table B3: out-of-sample test (values as printed in the paper)
    write("tableB3_out_of_sample.csv", [
        ["Model", "Average correlation", "RMSE"],
        ["Actual average, 2022Q1–2026Q3", "+0.11", ""],
        ["Threshold model trained to 2021", "+0.25", "0.29"],
        ["Linear model trained to 2021", "−0.17", "0.42"],
        ["'2000–2021 regime continues'", "−0.32", "0.51"],
    ])
    print("Bonds tables written.")


def fed_tables():
    """Fed paper's Tables 2-5, laid out as printed in the paper."""
    def rows(name):
        with open(FED / name, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    # Table 2: day type x period; standard deviations on the row below each mean
    desc = {(r["series"], r["period"][:3], r["day_type"]): r for r in rows("table1_descriptive.csv")}
    cells = [(p, k) for p in ("Pre", "Pos") for k in ("FOMC", "Data", "Ordinary")]
    out = [[""] + [f"{'Pre' if p == 'Pre' else 'Post'}: {k}" for p, k in cells]]
    for s, label in [("a2", "2-year yield"), ("a10", "10-year yield"), ("a3m", "3-month yield")]:
        out.append([label] + [f"{float(desc[s, p, k]['Mean']):.2f}" for p, k in cells])
        out.append([""] + [f"({float(desc[s, p, k]['SD']):.2f})" for p, k in cells])
    out.append(["Number of days"] + [desc["a2", p, k]["N"] for p, k in cells])
    ratio = {r["period"]: r for r in rows("table2_ratios.csv")}
    out.append(["2-year, ratio to ordinary day"] + [x for p in ("Pre", "Post") for x in
               (f"{float(ratio[p]['fomc_ratio']):.2f}", f"{float(ratio[p]['data_ratio']):.2f}", "1.00")])
    out.append(["2-year, FOMC day relative to data day"] + [x for p in ("Pre", "Post") for x in
               (f"{float(ratio[p]['fomc_to_data']):.2f}", "", "")])
    write("table2_day_type.csv", out, FED_OUT)

    # Table 3: "coef*** (se)" cells split into a coefficient row and a standard-error row
    with open(FED / "table3_regressions.csv", newline="", encoding="utf-8-sig") as f:
        raw = list(csv.reader(f))
    by = {r[0]: r[1:] for r in raw[1:]}
    out = [[""] + raw[0][1:]]
    for key, label in [("fomc", "FOMC"), ("data", "Data"), ("post", "Post"), ("fomc:post", "FOMC × Post"),
                       ("data:post", "Data × Post"), ("sep", "SEP meeting"), ("vix_l", "VIX (previous day)"),
                       ("(Intercept)", "Constant")]:
        parts = [c.split(" ") if c else ["", ""] for c in by[key]]
        out.append([label] + [p[0] for p in parts])
        out.append([""] + [p[1] for p in parts])
    out.append(["Observations"] + [f"{int(n):,}" for n in by["N"]])
    out.append(["R²"] + by["R2"])
    write("table3_regressions.csv", out, FED_OUT)

    # Table 4: permutation tests, with the paper's wording
    labels = ["FOMC days, exact, all 3-meeting sets, 2022 to April 2026",
              "Data days, 50,000 random draws, 2022 to June 2026",
              "Data days, exact, January to June 2026 only",
              "Placebo FOMC days, June to September 2025"]
    out = [["Test", "Post mean", "Pre mean", "Post events", "p-value", "Direction of p-value"]]
    for label, r in zip(labels, rows("table4_permutation.csv"), strict=True):
        side = r["direction"].replace("<=", "≤").replace(">=", "≥")
        out.append([label, f"{float(r['post_mean_AR']):.2f}", f"{float(r['pre_mean_AR']):.2f}", r["n_post"],
                    f"{float(r['p_value']):.3f}", side[0].upper() + side[1:]])
    write("table4_permutation.csv", out, FED_OUT)

    # Table 5: secondary checks on FOMC days
    pre, post = rows("table5_secondary.csv")
    out = [["Measure", "With guidance (35 meetings)", "Without guidance (3 meetings)"]]
    for key, label in [("drift_abs", "|2-year change| over the 5 days before the meeting (bp)"),
                       ("day_abs", "|2-year change| on the meeting day (bp)"),
                       ("share_on_day", "Share of the move that happened on the day"),
                       ("a3m", "|3-month change| on the meeting day (bp)"),
                       ("same_sign", "Share of meetings with yields and stocks moving in the same direction")]:
        out.append([label, f"{float(pre[key]):.2f}", f"{float(post[key]):.2f}"])
    write("table5_secondary.csv", out, FED_OUT)
    print("Fed tables written.")


if __name__ == "__main__":
    main()
    pjm_tables()
    fed_tables()
