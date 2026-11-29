"""Step 7 chart: Exhibit 11, stability over time and the spurious-regression placebo."""
import os, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "07_Robustness")
r = pd.read_csv(os.path.join(OUT, "rolling20y_core_coef.csv"), index_col=0, parse_dates=True)
pl = pd.read_csv(os.path.join(OUT, "placebo_draws.csv"))
txt = open(os.path.join(OUT, "robustness_output.txt")).read()
t_act = float(txt.split("Actual core-inflation t-stat ")[1].split(".")[0] + "." + txt.split("Actual core-inflation t-stat ")[1].split(".")[1][:2])
F_act = float(txt.split("actual sup-F ")[1].split(";")[0])
NAVY, RED, GOLD, GREY = "#1f4e79", "#c0504d", "#e69f00", "#7f7f7f"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, axs = plt.subplots(1, 3, figsize=(12.5, 4.2), dpi=150, gridspec_kw={"width_ratios": [1.5, 1, 1]})
ax = axs[0]
ax.fill_between(r.index, r.lo, r.hi, color=NAVY, alpha=0.2, lw=0, label="95% confidence band")
ax.plot(r.index, r.coef, color=NAVY, lw=1.6, label="Effect of +1 s.d. core inflation on the correlation")
ax.axhline(0, color="black", lw=0.8); ax.set_xlabel("End of 20-year window"); ax.set_ylabel("Coefficient")
ax.legend(frameon=False, fontsize=7, loc="upper left"); ax.set_ylim(-0.2, 0.4)
ax.set_title("A. Positive in most 20-year windows, not all", loc="left", fontsize=9.5)
ax = axs[1]
ax.hist(np.abs(pl.t_fake), bins=40, color=GREY, alpha=0.8)
ax.axvline(1.96, color="black", ls=":", lw=0.9); ax.text(2.05, ax.get_ylim()[1]*0.9, "usual\n5% line", fontsize=6.5)
ax.axvline(t_act, color=RED, lw=1.8); ax.text(t_act + 0.2, ax.get_ylim()[1]*0.7, f"real core\ninflation\nt = {t_act:.1f}", fontsize=7, color=RED)
ax.set_xlabel("|t-stat| of a fake, equally persistent series"); ax.set_ylabel("Count (1,000 draws)")
ax.set_title("B. Persistent data inflate t-stats", loc="left", fontsize=9.5)
ax = axs[2]
ax.hist(pl.supF_fake, bins=40, color=GREY, alpha=0.8)
ax.axvline(F_act, color=RED, lw=1.8); ax.text(F_act + 3, ax.get_ylim()[1]*0.7, f"real\n2.45%\nthreshold\nsup-F = {F_act:.0f}", fontsize=7, color=RED)
ax.set_xlabel("sup-F of a fake threshold variable"); ax.set_ylabel("Count (1,000 draws)")
ax.set_title("C. The tipping point still stands out", loc="left", fontsize=9.5)
fig.suptitle("Exhibit 11. The inflation link survives a much tougher test, but with less certainty than the standard p-values suggest", x=0.01, ha="left", fontsize=10.5)
fig.text(0.01, 0.01, "A: quarterly regressions of the stock-bond correlation on core inflation, stock volatility and recessions, 80-quarter windows, Newey-West SEs. B–C: 1,000 simulated AR(1) series with the persistence of core inflation (ρ = 0.975), independent of the correlation. Author's calculations.", fontsize=6.3, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); fig.savefig(os.path.join(OUT, "exh11_robustness.png")); plt.close(fig)
print("ok", t_act, F_act)
