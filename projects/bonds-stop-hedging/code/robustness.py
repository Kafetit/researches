"""Step 7: robustness checks (beyond those already in Step 4's robustness table).

R1 Other assets: S&P 500 price-only index, IEF (7-10y Treasury ETF), TLT (20y+ Treasury ETF), 2002-2026.
R2 Other horizons for the dependent variable: correlation of weekly returns (annual and half-year windows).
R3 Other inflation measures: headline level, 6-month annualized core, core known at the start of the quarter.
R4 Threshold robustness: trimming, lagged core, excluding 1973-82 or 2022-26, monthly data,
   and a block bootstrap (errors are persistent; the Step 4 bootstrap assumed they were not).
R5 Stability: 20-year rolling-window coefficient on core inflation.
R6 Spurious-regression placebos: (a) fake inflation series with the same persistence,
   (b) circularly shifted real inflation (keeps its shape, breaks its timing).
R7 Multiple testing: Holm adjustment and the t > 3 hurdle (Harvey, Liu & Zhu 2016).
R8 Portfolio (H5) robustness: regime lags, other weights, excluding 2022-26 or 2008.
"""
import os, warnings, numpy as np, pandas as pd
import statsmodels.api as sm
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "07_Robustness"); os.makedirs(OUT, exist_ok=True)
RAW = os.path.join(ROOT, "02_Data/raw")
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
dly = pd.read_csv(os.path.join(ROOT, "02_Data/clean/daily_1962.csv"), index_col=0, parse_dates=True)
log = []
def say(x=""): print(x); log.append(str(x))
rng = np.random.default_rng(20261128)
def stars(p): return "***" if p < .01 else "**" if p < .05 else "*" if p < .10 else ""
BASE = ["core_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec"]

def fit(df, y, xs, hac=4):
    d = df[[y] + xs].dropna(); X = d[xs].copy()
    for c in xs:
        if c != "usrec": X[c] = (X[c] - X[c].mean()) / X[c].std()
    return sm.OLS(d[y], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": hac}), d

def row(name, r, x="core_yoy"):
    return {"Check": name, "N": int(r.nobs), "Core inflation coef": f"{r.params[x]:+.3f}{stars(r.pvalues[x])}",
            "t-stat": round(r.tvalues[x], 2),
            "Real rate coef": f"{r.params['real_rate_expost']:+.3f}{stars(r.pvalues['real_rate_expost'])}" if "real_rate_expost" in r.params else "",
            "Adj. R2": round(r.rsquared_adj, 2)}

qcols = ["core_yoy", "infl_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec"]
q = m[qcols].resample("QE").mean(); q["rc"] = m["rc_daily_quarter"].resample("QE").last(); q = q.dropna(subset=["rc"])
qlag = m[qcols].resample("QE").last().shift(1)

# extra series: core 6m annualized
core = pd.read_csv(os.path.join(RAW, "CPILFESL.csv"), index_col=0, parse_dates=True).iloc[:, 0]
core.index = core.index + pd.offsets.MonthEnd(0)
core = core.asfreq("ME"); core = np.exp(np.log(core).interpolate())
m["core_6m"] = ((core / core.shift(6)) ** 2 - 1).reindex(m.index) * 100
q["core_6m"] = m["core_6m"].resample("QE").mean()

rows = []
r, _ = fit(q, "rc", BASE); rows.append(row("Baseline (Table 5 col. 4)", r)); base_r = r

# ---------------------------------------------------------------- R1 other assets
def yf(name, col):
    s = pd.read_csv(os.path.join(RAW, name), index_col=0, parse_dates=True)[col]
    return s.pct_change()
alt = pd.DataFrame({"spx_tr": dly.stock_ret, "bond": dly.bond_ret, "spx_px": yf("YF_GSPC.csv", "close"),
                    "ief": yf("YF_IEF.csv", "adjclose"), "tlt": yf("YF_TLT.csv", "adjclose")}).loc["2002-08":]
alt = alt.dropna()
def qcorr(a, b): return alt.groupby(pd.Grouper(freq="QE")).apply(lambda g: g[a].corr(g[b]))
q02 = q.loc["2002-09":].copy()
for nm, a, b in [("S&P TR + our 10y bond (same 2002-26 window)", "spx_tr", "bond"), ("S&P price-only + our 10y bond", "spx_px", "bond"),
                 ("S&P TR + IEF (7-10y ETF)", "spx_tr", "ief"), ("S&P TR + TLT (20y+ ETF)", "spx_tr", "tlt")]:
    q02["alt"] = qcorr(a, b).reindex(q02.index)
    r, _ = fit(q02, "alt", BASE); rr = row("R1 " + nm, r); rr["Avg corr"] = round(q02["alt"].mean(), 2); rows.append(rr)
say(f"R1 quarterly corr of our series with IEF-based series: {qcorr('spx_tr','bond').corr(qcorr('spx_tr','ief')):.3f}, with TLT-based: {qcorr('spx_tr','bond').corr(qcorr('spx_tr','tlt')):.3f}")

# ---------------------------------------------------------------- R2 weekly-return correlation
wk = (1 + dly).resample("W-FRI").prod() - 1
for lab, freq, hac in [("annual", "YE", 2), ("half-year", "6ME", 3)]:
    g = wk.groupby(pd.Grouper(freq=freq)).apply(lambda x: x.stock_ret.corr(x.bond_ret) if len(x) >= 20 else np.nan)
    mm = m[qcols].resample(freq).mean(); mm["rcw"] = g
    r, _ = fit(mm, "rcw", BASE, hac); rows.append(row(f"R2 Weekly-return corr., {lab} windows", r))

# ---------------------------------------------------------------- R3 inflation measures
for nm, x in [("R3 Headline CPI level instead of core", "infl_yoy"), ("R3 Core CPI, 6-month annualized", "core_6m")]:
    xs = [x] + BASE[1:]; r, _ = fit(q, "rc", xs); rows.append(row(nm, r, x))
ql = qlag.copy(); ql["rc"] = q["rc"]; r, _ = fit(ql, "rc", BASE); rows.append(row("R3 All regressors known at start of quarter", r))
for nm, a, b in [("Sub-sample: drop 1973-1982 (oil shocks)", None, None), ("Sub-sample: drop 2022-2026", None, None), ("Sub-sample: drop 2008-2009", None, None)]:
    if "1973" in nm: d0 = q[(q.index.year < 1973) | (q.index.year > 1982)]
    elif "2022" in nm: d0 = q.loc[:"2021"]
    else: d0 = q[(q.index.year < 2008) | (q.index.year > 2009)]
    r, _ = fit(d0, "rc", BASE); rows.append(row("R3 " + nm, r))
T16 = pd.DataFrame(rows); T16.to_csv(os.path.join(OUT, "table16_regression_robustness.csv"), index=False)
say("\nTABLE 16. Robustness of the main regression (dep. var. = stock-bond correlation; coefficients per 1 s.d.; HAC SEs)")
with pd.option_context("display.width", 250, "display.max_columns", 20): say(T16.to_string(index=False))

# ---------------------------------------------------------------- R4 threshold
def sup_stats(Y, T, Xc, grid):
    b0 = np.linalg.lstsq(Xc, Y, rcond=None)[0]; s0 = ((Y - Xc @ b0) ** 2).sum()
    ss = np.empty(len(grid))
    for i, g in enumerate(grid):
        X = np.column_stack([Xc, (T > g)]); b = np.linalg.lstsq(X, Y, rcond=None)[0]; ss[i] = ((Y - X @ b) ** 2).sum()
    i = ss.argmin(); return len(Y) * (s0 - ss[i]) / ss[i], grid[i], ss
def threshold(d, y="rc", thr="core_yoy", xs=("core_vol36", "realized_vol", "usrec"), trim=0.15, nboot=499, block=None):
    d = d[[y, thr] + list(xs)].dropna(); Y = d[y].values; T = d[thr].values
    Xc = sm.add_constant(d[list(xs)].values) if xs else np.ones((len(Y), 1))
    grid = np.unique(np.quantile(T, np.linspace(trim, 1 - trim, 141)))
    F, g, ss = sup_stats(Y, T, Xc, grid); n = len(Y)
    LR = n * (ss - ss.min()) / ss.min(); ci = grid[LR <= 7.35]
    b0 = np.linalg.lstsq(Xc, Y, rcond=None)[0]; e0 = Y - Xc @ b0; f0 = Xc @ b0
    Fb = []
    for _ in range(nboot):
        if block:
            st = rng.integers(0, n - block + 1, int(np.ceil(n / block)))
            e = np.concatenate([e0[s:s + block] for s in st])[:n]
        else: e = rng.choice(e0, n, replace=True)
        Fb.append(sup_stats(f0 + e, T, Xc, grid)[0])
    p = (np.array(Fb) >= F).mean()
    return {"N": n, "Threshold": round(g, 2), "95% CI": f"[{ci.min():.2f}, {ci.max():.2f}]", "sup-F": round(F, 1), "p": round(p, 3),
            "Avg below": round(Y[T <= g].mean(), 2), "Avg above": round(Y[T > g].mean(), 2)}
say("\nTABLE 17. Threshold robustness (Hansen 2000; 499 bootstrap draws each)")
mm = m[qcols].copy(); mm["rc"] = m["rc_daily_month"]
specs = [("Baseline, iid bootstrap", q, {}), ("Block bootstrap (8-quarter blocks)", q, {"block": 8}),
         ("Trim 10%", q, {"trim": 0.10}), ("Trim 25%", q, {"trim": 0.25}),
         ("Core known at start of quarter", ql, {}), ("Drop 1973-1982", q[(q.index.year < 1973) | (q.index.year > 1982)], {}),
         ("Drop 2022-2026", q.loc[:"2021"], {}), ("Monthly data, block bootstrap (24 months)", mm, {"block": 24}),
         ("Core 6m annualized", q, {"thr": "core_6m"})]
rows = []
for nm, d0, kw in specs:
    say(f"  running: {nm}"); r = threshold(d0, **kw); r = {"Check": nm, **r}; rows.append(r)
T17 = pd.DataFrame(rows); T17.to_csv(os.path.join(OUT, "table17_threshold_robustness.csv"), index=False); say(T17.to_string(index=False))

# ---------------------------------------------------------------- R5 rolling 20-year window
say("\nR5. Rolling 20-year (80-quarter) windows: coefficient on core inflation (controls: stock vol, recession; core-vol and real rate dropped because they are too collinear in short windows)")
roll = []
for i in range(80, len(q) + 1, 2):
    d0 = q.iloc[i - 80:i]; r, _ = fit(d0, "rc", ["core_yoy", "realized_vol", "usrec"])
    lo, hi = r.conf_int().loc["core_yoy"]
    roll.append({"end": d0.index[-1], "start": d0.index[0], "coef": r.params["core_yoy"], "lo": lo, "hi": hi, "avg_core": d0.core_yoy.mean(), "sd_core": d0.core_yoy.std()})
roll = pd.DataFrame(roll).set_index("end"); roll.to_csv(os.path.join(OUT, "rolling20y_core_coef.csv"))
say(roll.iloc[::10].round(3).to_string())
say(f"  Share of windows with positive coefficient: {(roll.coef > 0).mean():.2f}; significantly positive: {(roll.lo > 0).mean():.2f}; significantly negative: {(roll.hi < 0).mean():.2f}")

# ---------------------------------------------------------------- R6 placebos
say("\nR6. Spurious-regression placebos (1000 draws)")
phi = sm.OLS(q.core_yoy.values[1:], sm.add_constant(q.core_yoy.values[:-1])).fit().params[1]
say(f"  AR(1) of quarterly core inflation = {phi:.3f}")
tF, tC, supF = [], [], []
n = len(q); ctrl = ["core_vol36", "real_rate_expost", "realized_vol", "usrec"]
qq = q.copy(); grid_q = np.linspace(0.15, 0.85, 71)
Xc_thr = sm.add_constant(q[["core_vol36", "realized_vol", "usrec"]].values); Yq = q.rc.values
for k in range(1000):
    e = rng.normal(size=n + 200); z = np.zeros(n + 200)
    for t in range(1, n + 200): z[t] = phi * z[t - 1] + e[t]
    qq["fake"] = z[200:]
    r, _ = fit(qq, "rc", ["fake"] + ctrl); tF.append(r.tvalues["fake"])
    g = np.unique(np.quantile(qq.fake.values, grid_q)); supF.append(sup_stats(Yq, qq.fake.values, Xc_thr, g)[0])
    sh = rng.integers(20, n - 20); qq["shift"] = np.roll(q.core_yoy.values, sh)
    r, _ = fit(qq, "rc", ["shift"] + ctrl); tC.append(r.tvalues["shift"])
tF, tC, supF = map(np.array, (tF, tC, supF))
F_act = sup_stats(Yq, q.core_yoy.values, Xc_thr, np.unique(np.quantile(q.core_yoy.values, grid_q)))[0]
t_act = base_r.tvalues["core_yoy"]
say(f"  Actual core-inflation t-stat {t_act:.2f}. Fake persistent series: |t|>1.96 in {np.mean(np.abs(tF) > 1.96):.1%} of draws (should be 5%); 95th pct of |t| = {np.percentile(np.abs(tF), 95):.2f}; share with |t| >= actual: {np.mean(np.abs(tF) >= abs(t_act)):.3f}")
say(f"  Circularly shifted real inflation: |t|>1.96 in {np.mean(np.abs(tC) > 1.96):.1%}; 95th pct |t| = {np.percentile(np.abs(tC), 95):.2f}; share >= actual: {np.mean(np.abs(tC) >= abs(t_act)):.3f}")
say(f"  Threshold: actual sup-F {F_act:.1f}; fake persistent threshold variables: 95th pct sup-F = {np.percentile(supF, 95):.1f}, share >= actual = {np.mean(supF >= F_act):.3f}")
pd.DataFrame({"t_fake": tF, "t_shift": tC, "supF_fake": supF}).to_csv(os.path.join(OUT, "placebo_draws.csv"), index=False)
placebo = dict(t_act=t_act, t95=np.percentile(np.abs(tF), 95), F_act=F_act, F95=np.percentile(supF, 95),
               p_t=np.mean(np.abs(tF) >= abs(t_act)), p_F=np.mean(supF >= F_act), p_shift=np.mean(np.abs(tC) >= abs(t_act)))

# ---------------------------------------------------------------- R7 multiple testing
say("\nR7. Multiple testing: the paper's headline tests")
from scipy.stats import norm
tests = pd.DataFrame([
    ["H1 core inflation level (Table 5 col. 4)", 2 * (1 - norm.cdf(abs(t_act))), max(placebo["p_t"], 0.001), t_act],
    ["H3 inflation threshold at 2.45%", float(T17.loc[1, "p"]), max(placebo["p_F"], 0.001), np.nan],
    ["H5 60/40 vol gap (Step 6, 12-month block bootstrap)", 0.011, 0.011, np.nan],
    ["Horizon: weekly vs daily corr 2022-26 (Step 5)", 0.0054, 0.0054, 2.78],
], columns=["Test", "p (standard)", "p (conservative: placebo-adjusted where available)", "t"])
from statsmodels.stats.multitest import multipletests
tests["Holm-adjusted conservative p"] = multipletests(tests.iloc[:, 2], method="holm")[1]
tests["Passes t>3 hurdle"] = tests.t.apply(lambda t: "" if np.isnan(t) else ("yes" if abs(t) > 3 else "no"))
tests.to_csv(os.path.join(OUT, "table18_multiple_testing.csv"), index=False, float_format="%.4f"); say(tests.round(4).to_string(index=False))

# ---------------------------------------------------------------- R8 portfolio
say("\nTABLE 19. H5 robustness: 60/40-style volatility below vs above 2.45% core inflation")
rows = []
for nm, lag, ws, sel in [("Baseline (lag 1, 60/40)", 1, 0.6, None), ("Regime from 2 months ago", 2, 0.6, None), ("Regime from 3 months ago", 3, 0.6, None),
                         ("50/50 portfolio", 1, 0.5, None), ("70/30 portfolio", 1, 0.7, None), ("Drop 2022-2026", 1, 0.6, ("1962", "2021")),
                         ("Drop 2008-2009", 1, 0.6, "no0809"), ("1962-1999 only", 1, 0.6, ("1962", "1999"))]:
    d = m[["stock_ret", "bond_ret"]].copy(); d["reg"] = m.core_yoy.shift(lag) > 2.45; d = d.dropna()
    if isinstance(sel, tuple): d = d.loc[sel[0]:sel[1]]
    elif sel == "no0809": d = d[(d.index.year < 2008) | (d.index.year > 2009)]
    p = ws * d.stock_ret + (1 - ws) * d.bond_ret; bad = d.stock_ret < -0.04
    lo, hi = ~d.reg, d.reg
    rows.append({"Check": nm, "Vol below %": round(p[lo].std() * np.sqrt(12) * 100, 2), "Vol above %": round(p[hi].std() * np.sqrt(12) * 100, 2),
                 "Corr below": round(d[lo].stock_ret.corr(d[lo].bond_ret), 2), "Corr above": round(d[hi].stock_ret.corr(d[hi].bond_ret), 2),
                 "Bond ret in bad stock months, below %": round(d.bond_ret[lo & bad].mean() * 100, 2),
                 "...above %": round(d.bond_ret[hi & bad].mean() * 100, 2)})
T19 = pd.DataFrame(rows); T19["Gap pp"] = (T19["Vol above %"] - T19["Vol below %"]).round(2)
T19.to_csv(os.path.join(OUT, "table19_portfolio_robustness.csv"), index=False)
with pd.option_context("display.width", 250, "display.max_columns", 20): say(T19.to_string(index=False))
open(os.path.join(OUT, "robustness_output.txt"), "w").write("\n".join(log))
