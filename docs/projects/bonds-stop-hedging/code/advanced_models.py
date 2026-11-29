"""Step 5: advanced models.

1. Univariate GARCH selection for daily and monthly stock and bond returns
   (workflow from Jiang 2012): ARCH-LM test, GARCH(1,1) vs GJR-GARCH(1,1,1),
   normal vs Student-t errors, AIC/BIC, Ljung-Box on squared standardized residuals.
2. DCC(1,1) (Engle 2002), two-step quasi-maximum likelihood, on daily and monthly data.
3. Do Step 4 results hold with the DCC correlation? (regressions + threshold)
4. Horizon test: correlation of 1-, 5-, 21- and 63-day returns by era.
5. Markov regime switching (Hamilton 1989) on the monthly daily-return correlation.
"""
import os, warnings, numpy as np, pandas as pd
import statsmodels.api as sm
from scipy.optimize import minimize
from arch import arch_model
from statsmodels.stats.diagnostic import het_arch, acorr_ljungbox
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "05_Advanced_Models"); os.makedirs(OUT, exist_ok=True)
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
d = pd.read_csv(os.path.join(ROOT, "02_Data/clean/daily_1962.csv"), index_col=0, parse_dates=True)
d = d.loc[:"2026-10-31"]
log = []
def say(x=""): print(x); log.append(str(x))

# ================================================================ 1. univariate GARCH
def select(series, name, freq):
    y = series.dropna() * 100
    lm_stat, lm_p, _, _ = het_arch(y - y.mean(), nlags=12 if freq == "daily" else 6)
    rows, fits = [], {}
    for vol, o in [("GARCH", 0), ("GJR", 1)]:
        for dist in ["normal", "t"]:
            r = arch_model(y, mean="Constant", vol="GARCH", p=1, o=o, q=1, dist=dist).fit(disp="off")
            z = r.std_resid.dropna()
            lb_p = acorr_ljungbox(z ** 2, lags=[10], return_df=True)["lb_pvalue"].iloc[0]
            key = f"{vol}-{dist}"
            fits[key] = r
            persist = r.params.get("alpha[1]", 0) + r.params.get("beta[1]", 0) + 0.5 * r.params.get("gamma[1]", 0)
            rows.append([name, freq, key, round(r.loglikelihood, 1), round(r.aic, 1), round(r.bic, 1),
                         round(r.params.get("gamma[1]", np.nan), 3), round(persist, 3), round(lb_p, 3)])
    t = pd.DataFrame(rows, columns=["Asset", "Freq", "Model", "LogLik", "AIC", "BIC", "GJR gamma", "Persistence", "LB(10) p, z^2"])
    best = t.loc[t["BIC"].idxmin(), "Model"]
    say(f"\n{name} ({freq}): ARCH-LM test stat {lm_stat:.1f}, p = {lm_p:.2g} -> {'volatility clustering present' if lm_p < .05 else 'no ARCH effects'}")
    say(t.to_string(index=False)); say(f"  Selected by BIC: {best}")
    return t, fits[best], best

say("STAGE 1. UNIVARIATE GARCH SELECTION (Jiang 2012 workflow)")
tabs, sel = [], {}
for freq, df in [("daily", d), ("monthly", m[["stock_ret", "bond_ret"]].dropna())]:
    for a in ["stock_ret", "bond_ret"]:
        t, r, best = select(df[a], "Stocks" if a == "stock_ret" else "Bonds", freq)
        tabs.append(t); sel[(freq, a)] = (r, best)
pd.concat(tabs).to_csv(os.path.join(OUT, "table8_garch_selection.csv"), index=False)

# ================================================================ 2. DCC(1,1)
def dcc(z1, z2):
    Z = np.column_stack([z1, z2]); T = len(Z)
    Qbar = np.cov(Z.T)
    def run(params):
        a, b = params
        Q = Qbar.copy(); R = np.empty(T); ll = 0.0
        for t in range(T):
            if t > 0:
                zz = np.outer(Z[t - 1], Z[t - 1])
                Q = (1 - a - b) * Qbar + a * zz + b * Q
            rho = Q[0, 1] / np.sqrt(Q[0, 0] * Q[1, 1])
            rho = np.clip(rho, -0.9999, 0.9999); R[t] = rho
            x, y = Z[t]
            ll += -0.5 * (np.log(1 - rho ** 2) + (x * x + y * y - 2 * rho * x * y) / (1 - rho ** 2) - (x * x + y * y))
        return ll, R
    cons = ({"type": "ineq", "fun": lambda p: 0.999 - p[0] - p[1]},)
    res = minimize(lambda p: -run(p)[0], x0=[0.03, 0.95], bounds=[(1e-6, 0.5), (0.0, 0.999)], constraints=cons, method="SLSQP")
    ll, R = run(res.x)
    return res.x, ll, R

say("\nSTAGE 2. DCC(1,1), two-step QML (Engle 2002)")
dcc_out = {}
for freq, idx in [("daily", d.index), ("monthly", m[["stock_ret", "bond_ret"]].dropna().index)]:
    r1, b1 = sel[(freq, "stock_ret")]; r2, b2 = sel[(freq, "bond_ret")]
    zz = pd.concat([r1.std_resid, r2.std_resid], axis=1).dropna()
    (a, b), ll, R = dcc(zz.iloc[:, 0].values, zz.iloc[:, 1].values)
    s = pd.Series(R, index=zz.index, name=f"dcc_{freq}")
    dcc_out[freq] = s
    hl = np.log(0.5) / np.log(a + b)
    say(f"  {freq}: margins {b1} (stocks), {b2} (bonds); DCC a = {a:.4f}, b = {b:.4f}, a+b = {a+b:.4f} "
        f"(half-life of a correlation shock = {hl:.0f} {'days' if freq=='daily' else 'months'}); loglik {ll:.1f}")
dcc_d = dcc_out["daily"]; dcc_m = dcc_out["monthly"]
dcc_d.to_csv(os.path.join(OUT, "dcc_daily.csv")); dcc_m.to_csv(os.path.join(OUT, "dcc_monthly.csv"))
dm = dcc_d.resample("ME").mean().rename("dcc_daily_mavg")
say(f"  Corr between monthly-averaged daily DCC and the simple within-month daily correlation: {dm.corr(m['rc_daily_month']):.3f}")
for a_, b_ in [("1962", "1999"), ("2000", "2021"), ("2022", "2026")]:
    say(f"  {a_}-{b_}: avg daily DCC {dcc_d.loc[a_:b_].mean():+.2f}; avg monthly DCC {dcc_m.loc[a_:b_].mean():+.2f}")

# ================================================================ 3. Step 4 results with DCC
say("\nSTAGE 3. DO THE STEP 4 RESULTS HOLD WITH THE DCC CORRELATION?")
qcols = ["core_yoy", "core_vol36", "real_rate_expost", "realized_vol", "usrec"]
q = m[qcols].resample("QE").mean()
q["dcc_d"] = dcc_d.resample("QE").mean(); q["dcc_m"] = dcc_m.resample("QE").mean()
q = q.dropna()
rows = []
for y in ["dcc_d", "dcc_m"]:
    X = q[qcols].copy()
    for c in qcols[:-1]: X[c] = (X[c] - X[c].mean()) / X[c].std()
    r = sm.OLS(q[y], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    rows.append([y] + [f"{r.params[c]:+.3f}{'***' if r.pvalues[c]<.01 else '**' if r.pvalues[c]<.05 else '*' if r.pvalues[c]<.1 else ''}" for c in qcols] + [round(r.rsquared_adj, 2), int(r.nobs)])
T9 = pd.DataFrame(rows, columns=["Dependent"] + qcols + ["Adj R2", "N"]); say(T9.to_string(index=False))
T9.to_csv(os.path.join(OUT, "table9_dcc_regressions.csv"), index=False)
# threshold on DCC (grid search, same as Step 4, no bootstrap here: reported in Step 4)
def thr(y, T, Xc):
    grid = np.unique(np.quantile(T, np.linspace(.15, .85, 141))); best = (np.inf, None)
    for g in grid:
        X = np.column_stack([Xc, (T > g)]); e = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
        if e @ e < best[0]: best = (e @ e, g)
    return best[1]
for y in ["dcc_d", "dcc_m"]:
    g = thr(q[y].values, q["core_yoy"].values, sm.add_constant(q[["core_vol36", "realized_vol", "usrec"]].values))
    say(f"  Threshold estimate with {y}: {g:.2f}% core CPI; avg below {q.loc[q.core_yoy<=g, y].mean():+.2f}, above {q.loc[q.core_yoy>g, y].mean():+.2f}")

# ================================================================ 4. horizon test
say("\nSTAGE 4. HORIZON TEST: correlation of k-day returns (non-overlapping, log returns summed)")
lr = np.log1p(d)
rows = []
eras = [("1962-1999", "1962", "1999"), ("2000-2021", "2000", "2021"), ("2022-2026", "2022", "2026")]
for k, lab in [(1, "1 day"), (5, "1 week"), (21, "1 month"), (63, "1 quarter")]:
    row = [lab]
    for name, a_, b_ in eras:
        x = lr.loc[a_:b_]
        g = np.arange(len(x)) // k
        s = x.groupby(g).sum()[x.groupby(g).size().values == k]
        c = s["stock_ret"].corr(s["bond_ret"]); n = len(s)
        se = (1 - c ** 2) / np.sqrt(max(n - 3, 1))
        row += [f"{c:+.2f}", n]
    rows.append(row)
T10 = pd.DataFrame(rows, columns=["Horizon"] + sum([[e[0], f"N {e[0]}"] for e in eras], []))
say(T10.to_string(index=False)); T10.to_csv(os.path.join(OUT, "table10_horizon.csv"), index=False)
# Fisher-z test: 2022-26 daily vs monthly
x = lr.loc["2022":"2026"]
def kc(k):
    g = np.arange(len(x)) // k; s = x.groupby(g).sum()[x.groupby(g).size().values == k]
    return s["stock_ret"].corr(s["bond_ret"]), len(s)
(c1, n1), (c21, n21) = kc(1), kc(21)
zdiff = (np.arctanh(c21) - np.arctanh(c1)) / np.sqrt(1 / (n21 - 3) + 1 / (n1 - 3))
from scipy.stats import norm
say(f"  2022-26: daily {c1:+.2f} (n={n1}) vs monthly {c21:+.2f} (n={n21}); Fisher z = {zdiff:.2f}, p = {2*(1-norm.cdf(abs(zdiff))):.3f}")
# variance ratio intuition: autocorrelated cross-effects (lead-lag)
for lag in [1, 2, 5]:
    say(f"  2022-26 lead-lag: corr(stock_t, bond_t-{lag}) = {x['stock_ret'].corr(x['bond_ret'].shift(lag)):+.3f}; corr(bond_t, stock_t-{lag}) = {x['bond_ret'].corr(x['stock_ret'].shift(lag)):+.3f}")

# ================================================================ 5. Markov switching
say("\nSTAGE 5. MARKOV REGIME SWITCHING (Hamilton 1989) on the monthly within-month daily correlation")
y = m["rc_daily_month"].dropna()
ms = sm.tsa.MarkovRegression(y, k_regimes=2, trend="c", switching_variance=True).fit(search_reps=20, disp=False)
p = ms.params
mu = [p["const[0]"], p["const[1]"]]; hi = int(np.argmax(mu)); lo = 1 - hi
P = ms.regime_transition  # shape (k, k, 1): P[i, j] = Pr(s_t = i | s_t-1 = j)
p_stay = [P[0, 0, 0], P[1, 1, 0]]
say(f"  Regime 'bonds hedge'   : mean corr {mu[lo]:+.2f}, stay prob {p_stay[lo]:.3f}, expected duration {1/(1-p_stay[lo]):.0f} months")
say(f"  Regime 'move together' : mean corr {mu[hi]:+.2f}, stay prob {p_stay[hi]:.3f}, expected duration {1/(1-p_stay[hi]):.0f} months")
prob_hi = ms.smoothed_marginal_probabilities[hi].rename("prob_move_together")
prob_hi.to_csv(os.path.join(OUT, "markov_prob_move_together.csv"))
reg = (prob_hi > 0.5).astype(int)
switch_dates = reg.index[reg.diff().fillna(0) != 0]
spells = []
start = reg.index[0]; cur = reg.iloc[0]
for t, v in reg.iloc[1:].items():
    if v != cur:
        spells.append((start, t - pd.offsets.MonthEnd(1), cur)); start, cur = t, v
spells.append((start, reg.index[-1], cur))
long_spells = [(s, e, c) for s, e, c in spells if (e.year * 12 + e.month - s.year * 12 - s.month) >= 23]
say("  Regime spells lasting 2+ years:")
for s, e, c in long_spells:
    say(f"    {s:%Y-%m} to {e:%Y-%m}: {'move together' if c==1 else 'bonds hedge'}")
mm2 = m.assign(prob=prob_hi)
bk = mm2.groupby(pd.cut(mm2["core_yoy"], [0, 2, 2.45, 3, 4, 6, 20]), observed=True)["prob"].mean().round(2)
say("  Average probability of the 'move together' regime by core inflation:"); say(bk.to_string())
lg = sm.Logit((prob_hi > 0.5).astype(int), sm.add_constant(m.loc[prob_hi.index, ["core_yoy"]])).fit(disp=0)
b0, b1 = lg.params
say(f"  Logit of regime on core inflation: slope {b1:.2f} (p={lg.pvalues['core_yoy']:.3g}); 50/50 point at {-b0/b1:.2f}% core CPI")
open(os.path.join(OUT, "advanced_models_output.txt"), "w").write("\n".join(log) + "\n")

# ================================================================ extra horizon diagnostics (added after first run)
log2 = []
x = np.log1p(d.loc["2022":"2026"])
def kc2(k):
    g = np.arange(len(x)) // k; s = x.groupby(g).sum()[x.groupby(g).size().values == k]; return s["stock_ret"].corr(s["bond_ret"]), len(s)
(c1, n1), (c5, n5) = kc2(1), kc2(5)
z5 = (np.arctanh(c5) - np.arctanh(c1)) / np.sqrt(1 / (n5 - 3) + 1 / (n1 - 3))
say(f"  2022-26 weekly vs daily: Fisher z = {z5:.2f}, p = {2*(1-norm.cdf(abs(z5))):.4f}")
rng = np.random.default_rng(1); vals = x.values; T = len(vals) // 21 * 21; blocks = vals[:T].reshape(-1, 21, 2); diffs = []
for _ in range(2000):
    b = blocks[rng.integers(0, len(blocks), len(blocks))]; dd = b.reshape(-1, 2); mmb = b.sum(1)
    diffs.append(np.corrcoef(mmb[:, 0], mmb[:, 1])[0, 1] - np.corrcoef(dd[:, 0], dd[:, 1])[0, 1])
diffs = np.array(diffs)
say(f"  2022-26 monthly minus daily corr, 21-day block bootstrap: mean {diffs.mean():+.3f}, 95% CI [{np.percentile(diffs,2.5):+.3f}, {np.percentile(diffs,97.5):+.3f}], share <= 0: {(diffs<=0).mean():.3f}")
for a_, b_ in [("1962", "1999"), ("2000", "2021"), ("2022", "2026")]:
    y_ = np.log1p(d.loc[a_:b_]); bg = y_["stock_ret"].abs() > 0.02
    say(f"  {a_}-{b_}: daily corr on big stock-move days (|r|>2%) {y_[bg]['stock_ret'].corr(y_[bg]['bond_ret']):+.2f} (n={bg.sum()}) vs other days {y_[~bg]['stock_ret'].corr(y_[~bg]['bond_ret']):+.2f}")
say("  Markov 'move together' probability by quarter since 2021:")
say(prob_hi.loc["2021":].resample("QE").mean().round(2).to_string())
open(os.path.join(OUT, "advanced_models_output.txt"), "w").write("\n".join(log) + "\n")
