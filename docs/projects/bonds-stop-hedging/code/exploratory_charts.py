"""Step 3 charts: Exhibit 1 (150-year history), Exhibit 4 (correlation by inflation regime), scatter."""
import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "03_Exploratory")
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
lh = pd.read_csv(os.path.join(ROOT, "02_Data/clean/long_history_1871.csv"), index_col=0, parse_dates=True)
NAVY, RED, GREY = "#1f4e79", "#c0504d", "#7f7f7f"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

# ---- Exhibit 1: 150 years
fig, ax = plt.subplots(figsize=(10, 4.6), dpi=150)
lh_corr = lh["corr_roll60"]
ax.plot(lh.index, lh_corr, color=GREY, lw=1.2, label="Shiller data, 1871–2026 (60-month rolling)")
ax.plot(m.index, m["corr_roll60"], color=NAVY, lw=2, label="Month-end data, 1962–2026 (60-month rolling)")
ax.axhline(0, color="black", lw=0.8)
ax.set_ylabel("Stock-bond correlation")
ax2 = ax.twinx(); ax2.spines["right"].set_visible(True)
infl10 = lh["infl_yoy"].rolling(60).mean()
ax2.fill_between(lh.index, 0, infl10, color=RED, alpha=0.15, label="CPI inflation, 5-yr avg. (right)")
ax2.set_ylabel("Inflation, %"); ax2.set_ylim(-10, 25)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="lower left", frameon=False, fontsize=8)
ax.set_title("Exhibit 1. 150 years of the US stock-bond correlation", loc="left", fontsize=11)
fig.text(0.01, 0.01, "Sources: R. Shiller (shillerdata.com); Yahoo Finance; FRED. Shiller prices are monthly averages, which smooths returns; "
         "the navy line uses month-end data. Author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(OUT, "exh1_150yr_correlation.png")); plt.close(fig)

# ---- Exhibit 4: bars by inflation level and by core-inflation volatility
a = pd.read_csv(os.path.join(OUT, "table4a_by_inflation_level.csv"), index_col=0)
b = pd.read_csv(os.path.join(OUT, "table4b2_by_core_inflation_vol.csv"), index_col=0)
fig, axs = plt.subplots(1, 2, figsize=(10, 4), dpi=150, sharey=True)
for ax, t, title, xl in [(axs[0], a, "A. By CPI inflation level", "CPI inflation, % y/y"),
                         (axs[1], b, "B. By core-inflation volatility (quartiles)", "Volatility of core inflation, 36 months")]:
    v = t["Corr. of monthly returns"]
    ax.bar(range(len(v)), v, color=[RED if x > 0 else NAVY for x in v], width=0.65)
    for i, x in enumerate(v):
        ax.text(i, x + (0.015 if x >= 0 else -0.04), f"{x:+.2f}", ha="center", fontsize=8)
    ax.set_xticks(range(len(v))); ax.set_xticklabels([s.replace(" (", "\n(") for s in v.index], fontsize=8)
    ax.axhline(0, color="black", lw=0.8); ax.set_title(title, loc="left", fontsize=10); ax.set_xlabel(xl, fontsize=8)
    for i, n in enumerate(t["Months"]):
        ax.text(i, -0.33, f"n={int(n)}", ha="center", fontsize=7, color=GREY)
axs[0].set_ylabel("Correlation of monthly stock and bond returns"); axs[0].set_ylim(-0.36, 0.42)
fig.suptitle("Exhibit 4. Higher and more uncertain inflation, higher stock-bond correlation", x=0.01, ha="left", fontsize=11)
fig.text(0.01, 0.01, "Monthly data, Jan 1962 to Oct 2026. Sources: Yahoo Finance, FRED; author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); fig.savefig(os.path.join(OUT, "exh4_corr_by_inflation_regime.png")); plt.close(fig)

# ---- Scatter: quarterly realized correlation vs core inflation, colored by era
q = m.dropna(subset=["rc_daily_quarter"])
fig, ax = plt.subplots(figsize=(7, 4.6), dpi=150)
eras = [("1962–1999", "1962", "1999", RED), ("2000–2021", "2000", "2021", NAVY), ("2022–2026", "2022", "2026", "#e69f00")]
for lab, s, e, col in eras:
    z = q.loc[s:e]; ax.scatter(z["core_yoy"], z["rc_daily_quarter"], s=14, alpha=0.7, color=col, label=lab)
bins = [0, 1.5, 2, 2.5, 3, 4, 5, 7, 15]
bm = q.groupby(pd.cut(q["core_yoy"], bins))[["core_yoy", "rc_daily_quarter"]].mean().dropna()
ax.plot(bm["core_yoy"], bm["rc_daily_quarter"], color="black", lw=1.6, marker="s", ms=4, label="Average within inflation bins")
ax.axhline(0, color=GREY, lw=0.6); ax.set_xlabel("Core CPI inflation, % y/y"); ax.set_ylabel("Correlation of daily returns within the quarter")
ax.legend(frameon=False, fontsize=8); ax.set_title("Exhibit 5 (draft). Quarterly stock-bond correlation vs. core inflation", loc="left", fontsize=10)
fig.text(0.01, 0.01, "259 non-overlapping quarters, 1962Q1–2026Q3. Sources: Yahoo Finance, FRED; author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(OUT, "exh5_scatter_quarterly_vs_core.png")); plt.close(fig)
print("charts saved")
