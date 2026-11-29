"""Step 6 chart: Exhibit 10, 60/40 risk by inflation regime."""
import os, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "06_Portfolio")
t = pd.read_csv(os.path.join(OUT, "table11_6040_by_regime.csv"), index_col=0)
dec = pd.read_csv(os.path.join(OUT, "table12_decomposition.csv"))
NAVY, RED, GOLD, GREY = "#1f4e79", "#c0504d", "#e69f00", "#7f7f7f"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
b = t.loc[[i for i in t.index if i.startswith("Core ")]]
labs = [i.replace("Core ", "") for i in b.index]
fig, axs = plt.subplots(1, 3, figsize=(12, 4.2), dpi=150)
ax = axs[0]; xs = np.arange(len(b))
cols = [NAVY if c < 0 else RED for c in b["corr"]]
ax.bar(xs, b["6040_vol_%"], color=cols)
for x, v, c in zip(xs, b["6040_vol_%"], b["corr"]): ax.text(x, v + 0.2, f"{v:.1f}%\nρ={c:+.2f}", ha="center", fontsize=7)
ax.set_xticks(xs); ax.set_xticklabels(labs); ax.set_xlabel("Core CPI inflation, previous month"); ax.set_ylabel("60/40 volatility, % a year"); ax.set_ylim(0, 15)
ax.set_title("A. 60/40 risk is highest above 4% inflation", loc="left", fontsize=9.5)
ax = axs[1]
v = b["avg_bond_ret_in_bad_stock_months_%"]
ax.bar(xs, v, color=[NAVY if x > 0 else RED for x in v]); ax.axhline(0, color="black", lw=0.8)
for x, vv, n in zip(xs, v, b["pct_bad_stock_months_bonds_also_down"]): ax.text(x, vv + (0.1 if vv > 0 else -0.35), f"{vv:+.2f}%", ha="center", fontsize=7)
ax.set_xticks(xs); ax.set_xticklabels(labs); ax.set_xlabel("Core CPI inflation, previous month"); ax.set_ylabel("Avg. bond return when stocks fall >4%")
ax.set_ylim(-1.8, 2.4); ax.set_title("B. The cushion disappears", loc="left", fontsize=9.5)
ax = axs[2]
names = ["Below 2.45%\n(actual)", "+ high-inflation\ncorrelation only", "+ high-inflation\nvolatilities only", "Above 2.45%\n(actual)"]
ax.bar(range(4), dec["vol_6040"], color=[NAVY, RED, GOLD, RED])
for x, vv in enumerate(dec["vol_6040"]): ax.text(x, vv + 0.15, f"{vv:.2f}%", ha="center", fontsize=7.5)
ax.set_xticks(range(4)); ax.set_xticklabels(names, fontsize=7); ax.set_ylim(0, 12); ax.set_ylabel("60/40 volatility, % a year")
ax.set_title("C. Most of the extra risk is the correlation", loc="left", fontsize=9.5)
fig.suptitle("Exhibit 10. A 60/40 portfolio is riskier above the inflation tipping point, mainly because bonds stop hedging", x=0.01, ha="left", fontsize=10.5)
fig.text(0.01, 0.01, "Monthly returns, Feb 1962–Oct 2026 (777 months), 60% S&P 500 total return / 40% 10-year Treasury, rebalanced monthly. Regime = core CPI of the previous month. Author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); fig.savefig(os.path.join(OUT, "exh10_6040_by_regime.png")); plt.close(fig)
print("ok")
