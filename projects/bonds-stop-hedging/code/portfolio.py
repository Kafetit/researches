"""Step 6: portfolio application (H5). Is a 60/40 portfolio riskier when inflation is high?

Regimes are assigned with information known in advance: core CPI inflation of the
PREVIOUS month (t-1), so no look-ahead. Main split = the 2.45% tipping point from Step 4.
A. 60/40 risk by regime: vol, stock/bond vol, correlation, diversification benefit,
   worst month, worst 12-month return, share of months both fall, bond cushion in bad stock months.
B. Variance decomposition: how much of the extra risk comes from the correlation itself.
C. Block-bootstrap test that 60/40 vol is higher above the tipping point.
D. Bond weight needed to keep 60/40-level risk, and minimum-variance bond weight, by regime.
E. Markov regime (Step 5) split (smoothed probabilities -> uses hindsight, labelled as such).
F. Horizon: risk implied by daily data (x sqrt 21) vs actual monthly risk.
"""
import os, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "06_Portfolio"); os.makedirs(OUT, exist_ok=True)
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
dly = pd.read_csv(os.path.join(ROOT, "02_Data/clean/daily_1962.csv"), index_col=0, parse_dates=True)
mk = pd.read_csv(os.path.join(ROOT, "05_Advanced_Models/markov_prob_move_together.csv"), index_col=0, parse_dates=True)
log = []
def say(x=""): print(x); log.append(str(x))
rng = np.random.default_rng(20261128)
TH = 2.45

d = m[["stock_ret", "bond_ret", "ret_6040", "core_yoy", "infl_yoy"]].copy()
d["core_lag"] = d["core_yoy"].shift(1)
d["markov"] = mk["prob_move_together"].reindex(d.index)
d = d.dropna(subset=["stock_ret", "bond_ret", "core_lag"])
d["w12"] = (1 + d["ret_6040"]).rolling(12).apply(np.prod, raw=True).shift(-11) - 1   # next 12 months from t
say(f"Sample: {d.index[0]:%Y-%m} to {d.index[-1]:%Y-%m}, N = {len(d)} months")

def stats(x, label):
    s, b, p = x["stock_ret"], x["bond_ret"], x["ret_6040"]
    vs, vb, vp = s.std()*np.sqrt(12), b.std()*np.sqrt(12), p.std()*np.sqrt(12)
    rho = s.corr(b)
    bad = s < s.quantile(0.10) if len(x) > 0 else s < 0
    bad = s < -0.04
    cum = (1 + p).cumprod(); dd = (cum / cum.cummax() - 1).min()
    return {"regime": label, "months": len(x),
            "6040_return_ann_%": 100*((1+p).prod()**(12/len(x))-1),
            "6040_vol_%": 100*vp, "stock_vol_%": 100*vs, "bond_vol_%": 100*vb, "corr": rho,
            "diversification_benefit_%": 100*(1 - vp/(0.6*vs + 0.4*vb)),
            "6040_sharpe_proxy": ((1+p).prod()**(12/len(x))-1)/vp,
            "worst_month_%": 100*p.min(),
            "worst_12m_from_regime_month_%": 100*x["w12"].min(),
            "max_drawdown_chained_%": 100*dd,
            "pct_months_both_down": 100*((s < 0) & (b < 0)).mean(),
            "bad_stock_months_(<-4%)": int(bad.sum()),
            "avg_bond_ret_in_bad_stock_months_%": 100*b[bad].mean(),
            "pct_bad_stock_months_bonds_also_down": 100*(b[bad] < 0).mean()}

# ---------------------------------------------------------------- A. by regime
say("\nTABLE 11. 60/40 risk by inflation regime (regime = previous month's core CPI)")
rows = [stats(d, "All months")]
rows.append(stats(d[d.core_lag <= TH], f"Below tipping point (core <= {TH}%)"))
rows.append(stats(d[d.core_lag > TH], f"Above tipping point (core > {TH}%)"))
bins = [-np.inf, 2, 3, 4, 6, np.inf]; labs = ["<2%", "2-3%", "3-4%", "4-6%", ">6%"]
d["bucket"] = pd.cut(d.core_lag, bins, labels=labs)
for l in labs: rows.append(stats(d[d.bucket == l], f"Core {l}"))
t11 = pd.DataFrame(rows).set_index("regime")
t11.to_csv(os.path.join(OUT, "table11_6040_by_regime.csv"), float_format="%.3f")
with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.2f}".format):
    say(t11.T.to_string())

# eras inside each regime (is it just the post-2000 era?)
say("\nTABLE 11b. Same split inside eras")
rows = []
for era, (a, b_) in {"1962-1999": ("1962", "1999"), "2000-2021": ("2000", "2021"), "2022-2026": ("2022", "2026")}.items():
    e = d.loc[a:b_]
    for lab, x in [("below", e[e.core_lag <= TH]), ("above", e[e.core_lag > TH])]:
        if len(x) >= 12:
            r = stats(x, f"{era} {lab}"); rows.append({k: r[k] for k in ["regime", "months", "6040_vol_%", "corr", "diversification_benefit_%", "avg_bond_ret_in_bad_stock_months_%"]})
t11b = pd.DataFrame(rows).set_index("regime"); t11b.to_csv(os.path.join(OUT, "table11b_by_era.csv"), float_format="%.3f")
say(t11b.round(2).to_string())

# ---------------------------------------------------------------- B. decomposition
lo, hi = d[d.core_lag <= TH], d[d.core_lag > TH]
def pvol(vs, vb, r): return np.sqrt(0.36*vs**2 + 0.16*vb**2 + 2*0.24*r*vs*vb)*np.sqrt(12)*100
vsL, vbL, rL = lo.stock_ret.std(), lo.bond_ret.std(), lo.stock_ret.corr(lo.bond_ret)
vsH, vbH, rH = hi.stock_ret.std(), hi.bond_ret.std(), hi.stock_ret.corr(hi.bond_ret)
base, full = pvol(vsL, vbL, rL), pvol(vsH, vbH, rH)
only_corr, only_vols = pvol(vsL, vbL, rH), pvol(vsH, vbH, rL)
say("\nVARIANCE DECOMPOSITION (60/40 vol, % a year)")
say(f"  Below tipping point (actual): {base:.2f}")
say(f"  Below-point vols + above-point correlation: {only_corr:.2f}  (correlation alone adds {only_corr-base:+.2f})")
say(f"  Above-point vols + below-point correlation: {only_vols:.2f}  (vols alone add {only_vols-base:+.2f})")
say(f"  Above tipping point (actual): {full:.2f}  (total change {full-base:+.2f})")
say(f"  If bonds still hedged (corr {rL:+.2f}) in high-inflation months, 60/40 vol would be {only_vols:.2f} instead of {full:.2f}")
pd.DataFrame({"case": ["below actual", "corr only", "vols only", "above actual"],
              "vol_6040": [base, only_corr, only_vols, full]}).to_csv(os.path.join(OUT, "table12_decomposition.csv"), index=False, float_format="%.3f")

# ---------------------------------------------------------------- C. bootstrap
say("\nBLOCK BOOTSTRAP (12-month blocks, 2000 reps): 60/40 vol above minus below")
def boot_diff(series_hi, series_lo, reps=2000, block=12):
    out = []
    for _ in range(reps):
        def draw(x):
            x = x.values; n = len(x); k = int(np.ceil(n/block))
            st = rng.integers(0, n-block+1, k)
            return np.concatenate([x[s:s+block] for s in st])[:n]
        out.append(draw(series_hi).std() - draw(series_lo).std())
    return np.array(out)*np.sqrt(12)*100
bd = boot_diff(hi.ret_6040, lo.ret_6040)
obs = (hi.ret_6040.std()-lo.ret_6040.std())*np.sqrt(12)*100
say(f"  Observed difference {obs:+.2f} pp; 95% CI [{np.percentile(bd,2.5):+.2f}, {np.percentile(bd,97.5):+.2f}]; share <= 0: {(bd<=0).mean():.3f}")
bc = []
for _ in range(2000):
    def draw(x):
        n = len(x); k = int(np.ceil(n/12)); st = rng.integers(0, n-12+1, k)
        return x.iloc[np.concatenate([np.arange(s, s+12) for s in st])[:n]]
    h, l = draw(hi), draw(lo)
    bc.append(h.stock_ret.corr(h.bond_ret) - l.stock_ret.corr(l.bond_ret))
bc = np.array(bc)
say(f"  Correlation above minus below {rH-rL:+.2f}; 95% CI [{np.percentile(bc,2.5):+.2f}, {np.percentile(bc,97.5):+.2f}]")

# ---------------------------------------------------------------- D. weights
say("\nBOND WEIGHTS BY REGIME")
rows = []
for lab, x in [("Below tipping point", lo), ("Above tipping point", hi), ("All", d)]:
    vs, vb, r = x.stock_ret.std(), x.bond_ret.std(), x.stock_ret.corr(x.bond_ret)
    w = np.linspace(0, 1, 1001)  # stock weight
    vol = np.sqrt(w**2*vs**2 + (1-w)**2*vb**2 + 2*w*(1-w)*r*vs*vb)*np.sqrt(12)*100
    target = pvol(vsL, vbL, rL)     # the risk of a 60/40 in the below-point regime
    ok = w[vol <= target]
    rows.append({"regime": lab, "min_variance_stock_weight_%": 100*w[vol.argmin()], "min_variance_vol_%": vol.min(),
                 "max_stock_weight_for_low_regime_6040_risk_%": 100*ok.max() if len(ok) else np.nan})
t13 = pd.DataFrame(rows).set_index("regime"); t13.to_csv(os.path.join(OUT, "table13_weights.csv"), float_format="%.2f")
say(f"  Target = 60/40 vol in the low-inflation regime ({target:.2f}%)")
say(t13.round(2).to_string())

# ---------------------------------------------------------------- E. Markov
say("\nBY MARKOV REGIME (smoothed probabilities from Step 5; uses hindsight, descriptive only)")
mx = d.dropna(subset=["markov"])
rows = [stats(mx[mx.markov <= 0.5], "Hedge regime (p<=0.5)"), stats(mx[mx.markov > 0.5], "Move-together regime (p>0.5)")]
t14 = pd.DataFrame(rows).set_index("regime"); t14.to_csv(os.path.join(OUT, "table14_markov_regime.csv"), float_format="%.3f")
say(t14[["months", "6040_vol_%", "corr", "diversification_benefit_%", "worst_month_%", "avg_bond_ret_in_bad_stock_months_%"]].round(2).to_string())

# ---------------------------------------------------------------- F. horizon
say("\nHORIZON: 60/40 vol implied by daily data (x sqrt(252)) vs actual monthly vol (x sqrt(12))")
dl = dly.dropna().copy(); dl["p"] = 0.6*dl.stock_ret + 0.4*dl.bond_ret
dl["core_lag"] = d["core_lag"].reindex(dl.index.to_period("M").to_timestamp("M")).values
rows = []
for lab, (a, b_) in {"1962-1999": ("1962", "1999"), "2000-2021": ("2000", "2021"), "2022-2026": ("2022", "2026"), "All": ("1962", "2026")}.items():
    dd_, mm_ = dl.loc[a:b_], d.loc[a:b_]
    vd = dd_.p.std()*np.sqrt(252)*100; vm = mm_.ret_6040.std()*np.sqrt(12)*100
    rows.append({"period": lab, "daily_implied_vol_%": vd, "monthly_actual_vol_%": vm, "ratio": vm/vd,
                 "daily_corr": dd_.stock_ret.corr(dd_.bond_ret), "monthly_corr": mm_.stock_ret.corr(mm_.bond_ret)})
for lab, sel in [("Below tipping point", lambda x: x.core_lag <= TH), ("Above tipping point", lambda x: x.core_lag > TH)]:
    dd_, mm_ = dl[sel(dl)], d[sel(d)]
    vd = dd_.p.std()*np.sqrt(252)*100; vm = mm_.ret_6040.std()*np.sqrt(12)*100
    rows.append({"period": lab, "daily_implied_vol_%": vd, "monthly_actual_vol_%": vm, "ratio": vm/vd,
                 "daily_corr": dd_.stock_ret.corr(dd_.bond_ret), "monthly_corr": mm_.stock_ret.corr(mm_.bond_ret)})
t15 = pd.DataFrame(rows).set_index("period"); t15.to_csv(os.path.join(OUT, "table15_horizon_risk.csv"), float_format="%.3f")
say(t15.round(3).to_string())

# 2022 check
y = d.loc["2022"]
say(f"\n2022: 60/40 {100*((1+y.ret_6040).prod()-1):+.1f}%, months both down {((y.stock_ret<0)&(y.bond_ret<0)).sum()} of 12, core inflation (lag) avg {y.core_lag.mean():.2f}%")
open(os.path.join(OUT, "portfolio_output.txt"), "w").write("\n".join(log))
