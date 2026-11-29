"""Step 5 charts: Exhibit 8 (DCC correlation with Markov regimes), Exhibit 9 (horizon)."""
import os, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "05_Advanced_Models")
dd = pd.read_csv(os.path.join(OUT, "dcc_daily.csv"), index_col=0, parse_dates=True).iloc[:, 0]
dm = pd.read_csv(os.path.join(OUT, "dcc_monthly.csv"), index_col=0, parse_dates=True).iloc[:, 0]
pr = pd.read_csv(os.path.join(OUT, "markov_prob_move_together.csv"), index_col=0, parse_dates=True).iloc[:, 0]
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
NAVY, RED, GOLD, GREY = "#1f4e79", "#c0504d", "#e69f00", "#7f7f7f"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, (ax, axb) = plt.subplots(2, 1, figsize=(10, 6), dpi=150, sharex=True, gridspec_kw={"height_ratios": [3, 1]})
ax.fill_between(pr.index, -1, 1, where=pr > 0.5, color=RED, alpha=0.10, step="mid", lw=0, label="Markov regime: 'move together' (prob. > 50%)")
ax.plot(dd.resample("ME").mean().index, dd.resample("ME").mean(), color=NAVY, lw=1.0, label="DCC-GARCH correlation, daily returns (monthly avg.)")
ax.plot(dm.index, dm, color=GOLD, lw=1.6, label="DCC-GARCH correlation, monthly returns")
ax.axhline(0, color="black", lw=0.8); ax.set_ylim(-0.85, 0.85); ax.set_ylabel("Conditional correlation")
ax.legend(frameon=False, fontsize=7.5, loc="lower left"); ax.set_title("Exhibit 8. Time-varying stock-bond correlation (DCC-GARCH) and the regimes found by a Markov-switching model", loc="left", fontsize=10.5)
axb.plot(m.index, m["core_yoy"], color=RED, lw=1.2); axb.axhline(2.45, color="black", ls="--", lw=0.8)
axb.text(m.index[5], 3.2, "2.45% threshold (Step 4)", fontsize=7); axb.set_ylabel("Core CPI, % y/y"); axb.set_ylim(0, 14)
fig.text(0.01, 0.01, "DCC(1,1) with GJR-GARCH-t margins (Engle 2002; Glosten et al. 1993); 2-regime Markov switching on the monthly correlation of daily returns (Hamilton 1989). 1962–2026. Author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(OUT, "exh8_dcc_markov.png")); plt.close(fig)

h = pd.read_csv(os.path.join(OUT, "table10_horizon.csv"))
eras = ["1962-1999", "2000-2021", "2022-2026"]; cols = [RED, NAVY, GOLD]
fig, ax = plt.subplots(figsize=(8, 4.4), dpi=150)
w = 0.26; xs = np.arange(len(h))
for i, (e, c) in enumerate(zip(eras, cols)):
    v = h[e].astype(float); ax.bar(xs + (i - 1) * w, v, width=w, color=c, label=e.replace("-", "–"))
    for xx, vv in zip(xs + (i - 1) * w, v): ax.text(xx, vv + (0.02 if vv >= 0 else -0.05), f"{vv:+.2f}", ha="center", fontsize=7)
ax.set_xticks(xs); ax.set_xticklabels(h["Horizon"]); ax.axhline(0, color="black", lw=0.8)
ax.set_ylabel("Correlation of stock and bond returns"); ax.set_ylim(-0.55, 0.45); ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.1))
ax.set_title("Exhibit 9. Since 2022 the answer depends on the horizon: weak day to day, strong week to week", loc="left", fontsize=10)
fig.text(0.01, 0.01, "Non-overlapping 1-, 5-, 21- and 63-trading-day log returns. Weekly vs. daily 2022–26: Fisher z test p = 0.005. Author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(OUT, "exh9_horizon.png")); plt.close(fig)
print("ok")
