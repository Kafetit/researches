"""Step 8: final figures in paper order, one consistent style, saved to 08_Exhibits/figures.

Re-runs each step's chart code with (i) paper numbering (Figure N), (ii) output path in
08_Exhibits/figures, and (iii) the small fixes listed in 08_Exhibits/Exhibit_Guide.md.
Figure 2 is rebuilt on CORE inflation so every exhibit uses the same inflation measure.
"""
import os, re, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
S = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(S)
FIG = os.path.join(ROOT, "08_Exhibits/figures"); os.makedirs(FIG, exist_ok=True)

# ---------------- journal style (Step 9b): serif type to match the Times text, no titles or source
# lines inside the image (they go in the caption below the figure), 300 dpi for print.
from matplotlib.figure import Figure
from matplotlib.axes import Axes
matplotlib.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"],
                            "mathtext.fontset": "stix", "axes.titleweight": "normal", "axes.linewidth": 0.8})
_sup, _title, _text, _tl, _save = Figure.suptitle, Axes.set_title, Figure.text, Figure.tight_layout, Figure.savefig
def _is_main(t): return str(t).startswith(("Figure", "Exhibit"))
Figure.suptitle = lambda self, t, *a, **k: None if _is_main(t) else _sup(self, t, *a, **k)
Axes.set_title = lambda self, t, *a, **k: None if _is_main(t) else _title(self, t, *a, **k)
Figure.text = lambda self, x, y, s, *a, **k: None if (y < 0.05 and k.get("fontsize", 10) <= 7) else _text(self, x, y, s, *a, **k)
Figure.tight_layout = lambda self, *a, **k: _tl(self)
Figure.savefig = lambda self, f, *a, **k: _save(self, f, dpi=300, bbox_inches="tight", pad_inches=0.05)

def run(script, subs, block=None):
    src = open(os.path.join(S, script)).read()
    if block: src = block(src)
    for a, b in subs:
        assert a in src, (script, a[:60]); src = src.replace(a, b)
    g = {"__file__": os.path.join(S, script), "__name__": "x"}
    exec(compile(src, script, "exec"), g)

p = lambda n: f'os.path.join("{FIG}", "{n}")'
# ---------------- Figure 1 (150 years) only, from exploratory_charts.py
def only_fig1(src):
    return src.split("# ---- Exhibit 4")[0]
run("exploratory_charts.py", [
    ('Exhibit 1. 150 years of the US stock-bond correlation', 'Figure 1. 150 years of the US stock-bond correlation: positive in 71% of months before 2000'),
    ('ax.legend(h1 + h2, l1 + l2, loc="lower left", frameon=False, fontsize=8)', 'ax.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=3, frameon=False, fontsize=8)'),
    ('figsize=(10, 4.6)', 'figsize=(10, 5.0)'),
    ('rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(OUT, "exh1_150yr_correlation.png"))', f'rect=(0, 0.03, 1, 1)); fig.savefig({p("fig1_150yr_correlation.png")})'),
], only_fig1)

# ---------------- Figure 2 (rebuilt on core inflation)
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
NAVY, RED, GOLD, GREY = "#1f4e79", "#c0504d", "#e69f00", "#7f7f7f"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
d = m.dropna(subset=["stock_ret", "bond_ret"])
lv = pd.cut(d.core_yoy, [-np.inf, 2, 2.5, 3, 4, 6, np.inf], labels=["< 2%", "2–2.5%", "2.5–3%", "3–4%", "4–6%", "> 6%"])
vq = pd.qcut(d.core_vol36, 4, labels=["Q1\n(calmest)", "Q2", "Q3", "Q4\n(most volatile)"])
A = d.groupby(lv).apply(lambda g: pd.Series({"c": g.stock_ret.corr(g.bond_ret), "n": len(g)}))
B = d.groupby(vq).apply(lambda g: pd.Series({"c": g.stock_ret.corr(g.bond_ret), "n": len(g)}))
A.to_csv(os.path.join(ROOT, "08_Exhibits/fig2_data_core_buckets.csv")); B.to_csv(os.path.join(ROOT, "08_Exhibits/fig2_data_vol_quartiles.csv"))
fig, axs = plt.subplots(1, 2, figsize=(10, 4), dpi=150, sharey=True, gridspec_kw={"width_ratios": [1.4, 1]})
for ax, t, title, xl in [(axs[0], A, "A. By core inflation level", "Core CPI inflation, % y/y"),
                         (axs[1], B, "B. By core-inflation volatility (quartiles)", "Volatility of core inflation, 36 months")]:
    v = t["c"]
    ax.bar(range(len(v)), v, color=[RED if x > 0 else NAVY for x in v], width=0.65)
    for i, x in enumerate(v): ax.text(i, x + (0.015 if x >= 0 else -0.04), f"{x:+.2f}", ha="center", fontsize=8)
    ax.set_xticks(range(len(v))); ax.set_xticklabels([f"{a}\nn={int(n)}" for a, n in zip(v.index, t["n"])], fontsize=8)
    ax.axhline(0, color="black", lw=0.8); ax.set_title(title, loc="left", fontsize=10); ax.set_xlabel(xl, fontsize=8)
axs[0].axvline(1.5, color="black", ls="--", lw=0.8); axs[0].text(1.55, 0.36, "2.45% tipping\npoint (Table 4)", fontsize=7)
axs[0].set_ylabel("Correlation of monthly stock and bond returns"); axs[0].set_ylim(-0.4, 0.45)
fig.suptitle("Figure 2. Bonds hedge stocks at low inflation; the hedge fades just above 2.5% core inflation and reverses above 3%", x=0.01, ha="left", fontsize=10.5)
fig.text(0.01, 0.01, "777 months, Feb 1962–Oct 2026; months sorted by same-month core CPI inflation (A) or its 36-month volatility (B). Sources: Yahoo Finance, FRED; author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); fig.savefig(os.path.join(FIG, "fig2_corr_by_core_inflation.png")); plt.close(fig)

# ---------------- Figures 3-4 (threshold, out-of-sample)
run("core_charts.py", [
    ("Exhibit 6. Bonds stop hedging", "Figure 3. Bonds stop hedging"),
    ("bootstrap p < 0.001. Author's calculations.", "bootstrap p < 0.001; placebo-adjusted p = 0.025 (Section 5.6). Author's calculations."),
    ('fig.savefig(os.path.join(OUT, "exh6_threshold.png"))', f'fig.savefig({p("fig3_threshold.png")})'),
    ("Exhibit 7. Out-of-sample test", "Figure 4. Out-of-sample test"),
    ('fig.savefig(os.path.join(OUT, "exh7_train_test_2022.png"))', f'fig.savefig({p("fig4_out_of_sample_2022.png")})'),
])
# ---------------- Figure 5 (DCC + Markov) and Figure A1 (horizon)
run("advanced_charts.py", [
    ("Exhibit 8. Time-varying", "Figure 5. Time-varying"),
    ('"2.45% threshold (Step 4)"', '"2.45% threshold"'),
    ('fig.savefig(os.path.join(OUT, "exh8_dcc_markov.png"))', f'fig.savefig({p("fig5_dcc_markov.png")})'),
    ("Exhibit 9. Since 2022 the answer depends on the horizon: weak day to day, strong week to week", "Figure A1. Since 2022 the correlation looks weak day to day but stronger week to week (suggestive)"),
    ("Fisher z test p = 0.005. Author's", "Fisher z test p = 0.005 (does not pass the t > 3 hurdle; Section 5.6). Author's"),
    ('fig.savefig(os.path.join(OUT, "exh9_horizon.png"))', f'fig.savefig({p("figA1_horizon.png")})'),
])
# ---------------- Figure 6 (60/40), Figure 7 (robustness)
run("portfolio_charts.py", [
    ("Exhibit 10. A 60/40", "Figure 6. A 60/40"),
    ('fig.savefig(os.path.join(OUT, "exh10_6040_by_regime.png"))', f'fig.savefig({p("fig6_6040_by_regime.png")})'),
])
run("robustness_charts.py", [
    ("Exhibit 11. The inflation link", "Figure 7. The inflation link"),
    ('fig.savefig(os.path.join(OUT, "exh11_robustness.png"))', f'fig.savefig({p("fig7_robustness.png")})'),
])
print(sorted(os.listdir(FIG)))
