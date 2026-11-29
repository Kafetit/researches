"""Step 4 charts: threshold (Exhibit 6) and train/test (Exhibit 7)."""
import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "04_Core_Analysis")
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
t6 = pd.read_csv(os.path.join(OUT, "table6_threshold.csv"))
lr = pd.read_csv(os.path.join(OUT, "threshold_LR_profile.csv"))
tt = pd.read_csv(os.path.join(OUT, "table7_train_test_predictions.csv"), index_col=0, parse_dates=True)
NAVY, RED, GOLD, GREY = "#1f4e79", "#c0504d", "#e69f00", "#7f7f7f"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
q = m[["core_yoy"]].resample("QE").mean(); q["rc"] = m["rc_daily_quarter"].resample("QE").last(); q = q.dropna()
g = float(t6.loc[0, "Threshold"].rstrip("%"))
fig, axs = plt.subplots(1, 2, figsize=(11, 4.3), dpi=150, gridspec_kw={"width_ratios": [1.6, 1]})
ax = axs[0]
for lab, a, b, col in [("1962–1999", "1962", "1999", RED), ("2000–2021", "2000", "2021", NAVY), ("2022–2026", "2022", "2026", GOLD)]:
    z = q.loc[a:b]; ax.scatter(z["core_yoy"], z["rc"], s=13, alpha=0.7, color=col, label=lab)
lo, hi = q.loc[q.core_yoy <= g, "rc"].mean(), q.loc[q.core_yoy > g, "rc"].mean()
ax.hlines(lo, q.core_yoy.min(), g, color="black", lw=2); ax.hlines(hi, g, q.core_yoy.max(), color="black", lw=2, label="Average below / above threshold")
ax.axvline(g, color="black", ls="--", lw=1); ax.text(g + 0.15, -0.72, f"Estimated threshold: {g:.2f}% core CPI", fontsize=8)
ax.axhline(0, color=GREY, lw=0.6); ax.set_xlabel("Core CPI inflation, % y/y (quarter average)"); ax.set_ylabel("Stock-bond correlation (daily returns within quarter)")
ax.legend(frameon=False, fontsize=7.5, loc="lower right"); ax.set_title("A. Quarterly correlation and the estimated tipping point", loc="left", fontsize=10)
ax = axs[1]
ax.plot(lr["gamma"], lr["LR"], color=NAVY, lw=1.5); ax.axhline(7.35, color=RED, ls="--", lw=1); ax.text(lr["gamma"].max(), 9, "95% critical value (7.35)", ha="right", fontsize=7.5, color=RED)
ax.set_xlabel("Candidate threshold, core CPI %"); ax.set_ylabel("Likelihood-ratio statistic"); ax.set_title("B. How sharply the data pick the threshold", loc="left", fontsize=10)
fig.suptitle("Exhibit 6. Bonds stop hedging stocks when core inflation rises above about 2.5%", x=0.01, ha="left", fontsize=11)
fig.text(0.01, 0.01, "259 quarters, 1962Q1–2026Q3. Threshold regression (Hansen 2000) with controls for inflation volatility, stock volatility and recessions; bootstrap p < 0.001. Author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 0.94)); fig.savefig(os.path.join(OUT, "exh6_threshold.png")); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 4), dpi=150)
ax.plot(tt.index, tt["actual"], color="black", marker="o", ms=3.5, lw=1.5, label=f"Actual (avg {tt['actual'].mean():+.2f})")
ax.plot(tt.index, tt["pred_threshold"], color=RED, lw=1.5, label=f"Threshold model trained to 2021 (avg {tt['pred_threshold'].mean():+.2f})")
ax.plot(tt.index, tt["pred_linear"], color=NAVY, lw=1.5, ls="--", label=f"Linear model trained to 2021 (avg {tt['pred_linear'].mean():+.2f})")
ax.plot(tt.index, tt["naive_2000_2021_mean"], color=GREY, lw=1, ls=":", label="'2000–2021 regime continues' (−0.32)")
ax.axhline(0, color=GREY, lw=0.6); ax.set_ylabel("Stock-bond correlation (daily returns within quarter)")
ax.legend(frameon=False, fontsize=7.5, loc="lower left", ncol=2); ax.set_title("Exhibit 7. Out-of-sample test: the pre-2022 threshold model came closest to the 2022–2026 flip", loc="left", fontsize=11)
fig.text(0.01, 0.01, "Models estimated on 1962Q1–2021Q4 only, then applied to 2022Q1–2026Q3 inputs. Author's calculations.", fontsize=6.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(OUT, "exh7_train_test_2022.png")); plt.close(fig)
print("ok")
