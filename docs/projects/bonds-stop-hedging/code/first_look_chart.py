"""First-look chart: 36-month rolling stock-bond correlation vs. CPI inflation, 1965-2026."""
import os, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
fig, ax = plt.subplots(figsize=(10, 4.8), dpi=150)
ax.fill_between(m.index, 0, m["usrec"].where(m["usrec"] == 1) * 0 + 1, transform=ax.get_xaxis_transform(),
                color="#e8e8e8", step="mid", label="US recession", lw=0)
ax.plot(m.index, m["corr_roll36"], color="#1f4e79", lw=1.8, label="Stock-bond correlation (36-month rolling)")
ax.axhline(0, color="black", lw=0.8)
ax.set_ylabel("Correlation"); ax.set_ylim(-0.9, 0.9)
ax2 = ax.twinx()
ax2.plot(m.index, m["infl_yoy"], color="#c0504d", lw=1.2, alpha=0.85, label="CPI inflation, % y/y (right)")
ax2.set_ylabel("Inflation, % y/y"); ax2.set_ylim(-3, 16)
for a in (ax, ax2):
    a.spines["top"].set_visible(False)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="lower left", frameon=False, fontsize=8)
ax.set_title("Stocks and bonds moved together when inflation was high, and apart when it was low", fontsize=11, loc="left")
fig.text(0.01, 0.01, "Source: Yahoo Finance (S&P 500), FRED (DGS10, CPIAUCSL, USREC); author's calculations. Monthly total returns, Jan 1962 to Oct 2026.",
         fontsize=7, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(os.path.join(ROOT, "03_Exploratory/first_look_corr_vs_inflation.png"))
print("saved")
