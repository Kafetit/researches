"""Step 4: core tests.

A. Main regression table (Fama-French-style horse race), quarterly non-overlapping
   dependent variable = correlation of daily stock and bond returns within each quarter.
   Regressors standardized (z-scores) so coefficients = change in correlation per 1 s.d.
   Newey-West (HAC) standard errors.
B. Threshold regression (Hansen 2000) for a core-inflation tipping point, with a
   bootstrap sup-F test and a likelihood-ratio confidence interval; repeated for 1962-1999.
C. Train/test check for H4: fit on 1962-2021, predict 2022-2026.
D. Robustness: monthly dependent variable, 36m rolling, sub-periods, headline vol, outliers.
"""
import os, warnings, numpy as np, pandas as pd
import statsmodels.api as sm
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "04_Core_Analysis"); os.makedirs(OUT, exist_ok=True)
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
log = []
def say(x=""): print(x); log.append(str(x))
rng = np.random.default_rng(20261128)

# ---------------------------------------------------------------- quarterly panel
# explanatory variables measured at the START of the quarter (end of previous quarter's
# first month would also work); we use quarter averages of the macro variables for the
# contemporaneous table and the lagged (previous quarter-end) values as a robustness check.
qcols = ["core_yoy", "infl_yoy", "core_vol36", "infl_vol36", "expinf_vol36", "expinf10", "mich_exp",
         "real_rate_exante", "real_rate_expost", "realized_vol", "implied_vol", "usrec", "y10_me"]
q = m[qcols].resample("QE").mean()
q["rc"] = m["rc_daily_quarter"].resample("QE").last()
q = q.dropna(subset=["rc"])
q_lag = m[qcols].resample("QE").last().shift(1)   # values known at the start of the quarter
say(f"Quarterly sample: {q.index[0].year}Q{q.index[0].quarter} to {q.index[-1].year}Q{q.index[-1].quarter}, N = {len(q)}")

LABELS = {"core_yoy": "Core inflation (level)", "infl_yoy": "Headline inflation (level)",
          "core_vol36": "Core-inflation volatility (uncertainty)", "infl_vol36": "Headline-inflation volatility",
          "expinf10": "Expected inflation, 10y", "expinf_vol36": "Vol. of expected inflation",
          "real_rate_exante": "Real 10y rate (ex ante)", "real_rate_expost": "Real 10y rate (ex post)",
          "realized_vol": "Stock market volatility", "implied_vol": "VIX/VXO", "usrec": "Recession", "post2000": "Post-2000 dummy"}

def fit(df, y, xs, hac=4, standardize=True):
    d = df[[y] + xs].dropna()
    X = d[xs].copy()
    if standardize:
        for c in xs:
            if c not in ("usrec", "post2000"):
                X[c] = (X[c] - X[c].mean()) / X[c].std()
    res = sm.OLS(d[y], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": hac})
    return res, d

def stars(p): return "***" if p < .01 else "**" if p < .05 else "*" if p < .10 else ""

def table(specs, df, y, hac, title, fname):
    allx = []
    for _, xs, _ in specs:
        for x in xs:
            if x not in allx: allx.append(x)
    rows, cols = {}, []
    for name, xs, sample in specs:
        d0 = df.loc[sample[0]:sample[1]] if sample else df
        r, d = fit(d0, y, xs, hac)
        col = {}
        for x in allx:
            if x in xs:
                col[x] = f"{r.params[x]:+.3f}{stars(r.pvalues[x])}"
                col[x + " se"] = f"({r.bse[x]:.3f})"
            else:
                col[x] = ""; col[x + " se"] = ""
        col["N"] = str(int(r.nobs)); col["Adj. R²"] = f"{r.rsquared_adj:.3f}"
        col["Sample"] = f"{d.index[0].year}–{d.index[-1].year}"
        rows[name] = col
    t = pd.DataFrame(rows)
    t.index = [LABELS.get(i, i) if not i.endswith(" se") else "" for i in t.index]
    t.to_csv(os.path.join(OUT, fname))
    say("\n" + title); say(t.to_string())
    return t

q["post2000"] = (q.index.year >= 2000).astype(int)

# ---------------------------------------------------------------- A. main table
specs = [
    ("(1)", ["core_yoy"], None),
    ("(2)", ["core_vol36"], None),
    ("(3)", ["core_yoy", "core_vol36"], None),
    ("(4)", ["core_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec"], None),
    ("(5)", ["core_yoy", "core_vol36", "real_rate_exante", "realized_vol", "usrec"], ("1982", "2026")),
    ("(6)", ["expinf10", "expinf_vol36", "real_rate_exante", "realized_vol", "usrec"], ("1985", "2026")),
    ("(7)", ["core_yoy", "core_vol36", "real_rate_exante", "implied_vol", "usrec"], ("1986", "2026")),
]
say("Dependent variable: correlation of daily stock and bond returns within each quarter.")
say("Coefficients = change in correlation for a 1-standard-deviation rise in the variable (recession dummy: 0->1).")
say("Newey-West standard errors (4 quarterly lags) in parentheses. *** p<0.01, ** p<0.05, * p<0.10.")
T5 = table(specs, q, "rc", 4, "TABLE 5. What explains the stock-bond correlation? (quarterly, 1962Q1-2026Q3)", "table5_main_regressions.csv")

# era check: does the inflation effect survive a post-2000 dummy?
specs_era = [
    ("(8) + post-2000 dummy", ["core_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec", "post2000"], None),
    ("(9) 1962–1999 only", ["core_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec"], ("1962", "1999")),
    ("(10) 2000–2026 only", ["core_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec"], ("2000", "2026")),
]
T5b = table(specs_era, q, "rc", 4, "TABLE 5b. Era checks", "table5b_era_checks.csv")

# ---------------------------------------------------------------- B. threshold regression (Hansen 2000)
def threshold(df, y="rc", thr="core_yoy", xs=("core_vol36", "realized_vol", "usrec"), trim=0.15, nboot=999):
    d = df[[y, thr] + list(xs)].dropna()
    Y = d[y].values; T = d[thr].values
    Xc = sm.add_constant(d[list(xs)].values)
    grid = np.unique(np.quantile(T, np.linspace(trim, 1 - trim, 141)))
    def ssr_at(g, Yv):
        X = np.column_stack([Xc, (T > g).astype(float)])
        b = np.linalg.lstsq(X, Yv, rcond=None)[0]; e = Yv - X @ b
        return e @ e, b
    def sup(Yv):
        ss = np.array([ssr_at(g, Yv)[0] for g in grid])
        b0 = np.linalg.lstsq(Xc, Yv, rcond=None)[0]; e0 = Yv - Xc @ b0; s0 = e0 @ e0
        i = ss.argmin(); n = len(Yv)
        F = n * (s0 - ss[i]) / ss[i]
        return F, grid[i], ss, s0
    F, g_hat, ss, s0 = sup(Y)
    n = len(Y); s_hat = ss.min()
    LR = n * (ss - s_hat) / s_hat
    ci = grid[LR <= 7.35]                       # Hansen (2000) 95% critical value
    _, b = ssr_at(g_hat, Y)
    # bootstrap under the null of no threshold (residual bootstrap, Hansen 1996 style)
    b0 = np.linalg.lstsq(Xc, Y, rcond=None)[0]; e0 = Y - Xc @ b0; fitted0 = Xc @ b0
    Fb = np.array([sup(fitted0 + rng.choice(e0, n, replace=True))[0] for _ in range(nboot)])
    p = (Fb >= F).mean()
    below = Y[T <= g_hat].mean(); above = Y[T > g_hat].mean()
    return dict(N=n, gamma=g_hat, ci_lo=ci.min(), ci_hi=ci.max(), jump=b[-1], supF=F, p_boot=p,
                mean_below=below, mean_above=above, n_below=int((T <= g_hat).sum()), n_above=int((T > g_hat).sum()),
                grid=grid, LR=LR)

say("\nTABLE 6. Threshold regression: is there an inflation tipping point? (Hansen 2000)")
say("Model: corr = a + b*controls + delta*1(threshold variable > gamma). Controls: core-inflation volatility, stock volatility, recession.")
say("p-value from 999 bootstrap replications of the sup-F test under the null of no threshold; 95% CI from the likelihood-ratio statistic (critical value 7.35).")
thr_rows = []; thr_store = {}
for name, d0, var, xs in [
    ("Full sample, core CPI", q, "core_yoy", ("core_vol36", "realized_vol", "usrec")),
    ("1962–1999 only, core CPI", q.loc[:"1999"], "core_yoy", ("core_vol36", "realized_vol", "usrec")),
    ("Full sample, headline CPI", q, "infl_yoy", ("core_vol36", "realized_vol", "usrec")),
    ("Full sample, core CPI, no controls", q, "core_yoy", ()),
    ("1982–2026, expected inflation", q.loc["1982":], "expinf10", ("realized_vol", "usrec")),
]:
    r = threshold(d0, thr=var, xs=xs); thr_store[name] = r
    thr_rows.append([name, r["N"], f"{r['gamma']:.2f}%", f"[{r['ci_lo']:.2f}, {r['ci_hi']:.2f}]", f"{r['jump']:+.3f}",
                     f"{r['supF']:.1f}", f"{r['p_boot']:.3f}", f"{r['mean_below']:+.2f} (n={r['n_below']})", f"{r['mean_above']:+.2f} (n={r['n_above']})"])
T6 = pd.DataFrame(thr_rows, columns=["Specification", "N", "Threshold", "95% CI", "Jump in corr.", "sup-F", "Bootstrap p", "Avg corr below", "Avg corr above"])
T6.to_csv(os.path.join(OUT, "table6_threshold.csv"), index=False); say(T6.to_string(index=False))
pd.DataFrame({"gamma": thr_store["Full sample, core CPI"]["grid"], "LR": thr_store["Full sample, core CPI"]["LR"]}).to_csv(os.path.join(OUT, "threshold_LR_profile.csv"), index=False)

# ---------------------------------------------------------------- C. train/test for H4
say("\nTABLE 7. Does 2022-2026 fit the historical relationship? Train 1962-2021, test 2022Q1-2026Q3")
train, test = q.loc[:"2021"], q.loc["2022":]
xs = ["core_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec"]
rtr = sm.OLS(train["rc"], sm.add_constant(train[xs])).fit()
g = thr_store["Full sample, core CPI"]["gamma"]
dtr = train.assign(above=(train["core_yoy"] > g).astype(float))
rthr = sm.OLS(dtr["rc"], sm.add_constant(dtr[["above", "core_vol36", "realized_vol", "usrec"]])).fit()
pred_lin = rtr.predict(sm.add_constant(test[xs], has_constant="add"))
pred_thr = rthr.predict(sm.add_constant(test.assign(above=(test["core_yoy"] > g).astype(float))[["above", "core_vol36", "realized_vol", "usrec"]], has_constant="add"))
pred_2000s = pd.Series(train.loc["2000":"2021", "rc"].mean(), index=test.index)   # naive: "2000-2021 regime continues"
def rmse(a, b): return float(np.sqrt(((a - b) ** 2).mean()))
tt = pd.DataFrame({"actual": test["rc"], "pred_linear": pred_lin, "pred_threshold": pred_thr, "naive_2000_2021_mean": pred_2000s})
tt.to_csv(os.path.join(OUT, "table7_train_test_predictions.csv"))
say(f"  Actual average correlation 2022-2026: {test['rc'].mean():+.2f} ({len(test)} quarters)")
say(f"  Linear model (trained to 2021) predicts: {pred_lin.mean():+.2f}; RMSE {rmse(test['rc'], pred_lin):.3f}")
say(f"  Threshold model (trained to 2021) predicts: {pred_thr.mean():+.2f}; RMSE {rmse(test['rc'], pred_thr):.3f}")
say(f"  Naive 'the 2000-2021 regime continues' predicts: {pred_2000s.mean():+.2f}; RMSE {rmse(test['rc'], pred_2000s):.3f}")
say(f"  Correlation between predicted (linear) and actual across the 19 test quarters: {np.corrcoef(test['rc'], pred_lin)[0,1]:+.2f}")

# ---------------------------------------------------------------- D. robustness
say("\nROBUSTNESS (core level and core volatility, with real rate (ex post), stock volatility and recession)")
rob = []
def add(name, df, y, hac, xs=("core_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec")):
    r, d = fit(df, y, list(xs), hac)
    rob.append([name, int(r.nobs), f"{r.params['core_yoy']:+.3f}{stars(r.pvalues['core_yoy'])}",
                f"{r.params[list(xs)[1]]:+.3f}{stars(r.pvalues[list(xs)[1]])}",
                f"{r.params[list(xs)[2]]:+.3f}{stars(r.pvalues[list(xs)[2]])}", f"{r.rsquared_adj:.2f}"])
mm = m.copy()
add("Baseline: quarterly, daily-return corr.", q, "rc", 4)
add("Monthly, daily-return corr. within month (HAC 12)", mm, "rc_daily_month", 12)
add("Monthly, 36m rolling corr. (HAC 36)", mm, "corr_roll36", 36)
qa = q_lag.copy(); qa["rc"] = q["rc"]
add("Quarterly, regressors lagged one quarter", qa, "rc", 4)
add("Quarterly, without 1987Q4 and 1980Q2", q.drop(q.index[(q.index == "1987-12-31") | (q.index == "1980-06-30")]), "rc", 4)
add("Quarterly, headline instead of core volatility", q, "rc", 4, ("core_yoy", "infl_vol36", "real_rate_expost", "realized_vol", "usrec"))
# annual non-overlapping
a = m[qcols].resample("YE").mean(); a["rc"] = m.groupby(m.index.year).apply(lambda x: x["stock_ret"].corr(x["bond_ret"])).values
add("Annual, corr. of monthly returns (HAC 2)", a, "rc", 2)
R = pd.DataFrame(rob, columns=["Version", "N", "Core level", "Core volatility (or headline)", "Real rate", "Adj. R²"])
R.to_csv(os.path.join(OUT, "table_robustness_step4.csv"), index=False); say(R.to_string(index=False))

# changes regression (spurious-regression check)
dq = q[["rc", "core_yoy", "core_vol36", "real_rate_expost", "realized_vol"]].diff().dropna()
rd = sm.OLS(dq["rc"], sm.add_constant((dq.drop(columns="rc") - dq.drop(columns="rc").mean()) / dq.drop(columns="rc").std())).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
say("\nIn CHANGES (quarter-on-quarter), standardized:")
say(pd.DataFrame({"coef": rd.params.round(3), "p": rd.pvalues.round(3)}).to_string())

open(os.path.join(OUT, "core_tests_output.txt"), "w").write("\n".join(log) + "\n")
