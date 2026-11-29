"""Step 3: exploratory analysis. Prints tables and saves them to 03_Exploratory/."""
import os, warnings, numpy as np, pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "03_Exploratory")
m = pd.read_csv(os.path.join(ROOT, "02_Data/clean/monthly_1962.csv"), index_col=0, parse_dates=True)
d = pd.read_csv(os.path.join(ROOT, "02_Data/clean/daily_1962.csv"), index_col=0, parse_dates=True)
lines = []
def say(x=""): print(x); lines.append(str(x))

# ---------- Table 2: summary statistics
cols = {"stock_ret": "Stock return (monthly, %)", "bond_ret": "Bond return (monthly, %)",
        "corr_roll36": "Stock-bond corr., 36m rolling", "rc_daily_month": "Stock-bond corr., daily within month",
        "rc_daily_quarter": "Stock-bond corr., daily within quarter",
        "infl_yoy": "CPI inflation (% y/y)", "core_yoy": "Core CPI inflation (% y/y)",
        "infl_vol36": "Headline inflation volatility (36m, pp)", "core_vol36": "Core inflation volatility (36m, pp)", "expinf_vol36": "Vol. of expected-inflation changes (36m, pp)", "mich_exp": "Expected inflation, Michigan (%)",
        "expinf10": "Expected inflation, Cleveland Fed 10y (%)", "real_rate_exante": "Real 10y rate, ex ante (%)",
        "implied_vol": "VIX/VXO (monthly avg.)", "realized_vol": "Realized S&P vol (% ann.)", "usrec": "Recession (0/1)"}
t = m[list(cols)].copy()
t[["stock_ret", "bond_ret"]] *= 100
ss = t.describe().T[["count", "mean", "50%", "std", "min", "max"]]
ss.index = [cols[c] for c in ss.index]; ss.columns = ["N", "Mean", "Median", "Std. dev.", "Min", "Max"]
ss["N"] = ss["N"].astype(int)
ss = ss.round(2); ss.to_csv(os.path.join(OUT, "table2_summary_stats.csv"))
say("TABLE 2. Summary statistics, monthly, 1962-01 to 2026-10"); say(ss.to_string())

# ---------- stationarity
say("\nSTATIONARITY TESTS (ADF: H0 = unit root; KPSS: H0 = stationary)")
rows = []
for c in ["rc_daily_month", "rc_daily_quarter", "corr_roll36", "infl_yoy", "infl_vol36", "core_vol36", "expinf_vol36", "expinf10", "real_rate_exante", "implied_vol", "realized_vol", "stock_ret", "bond_ret"]:
    s = m[c].dropna()
    adf_p = adfuller(s, autolag="AIC")[1]
    kp_p = kpss(s, regression="c", nlags="auto")[1]
    verdict = "stationary" if (adf_p < 0.05 and kp_p > 0.05) else ("unit root / persistent" if (adf_p > 0.05 and kp_p < 0.05) else "mixed: highly persistent")
    rows.append([cols.get(c, c), len(s), round(adf_p, 3), round(kp_p, 3), verdict, round(s.autocorr(1), 2)])
st = pd.DataFrame(rows, columns=["Series", "N", "ADF p", "KPSS p", "Verdict", "AR(1)"])
st.to_csv(os.path.join(OUT, "table_stationarity.csv"), index=False); say(st.to_string(index=False))

# ---------- correlation by inflation bucket (non-overlapping measures)
def bucket_table(var, bins, labels, title, fname):
    g = m.assign(b=pd.cut(m[var], bins=bins, labels=labels))
    out = g.groupby("b", observed=True).apply(lambda x: pd.Series({
        "Months": len(x),
        "Corr. of monthly returns": x["stock_ret"].corr(x["bond_ret"]),
        "Avg. daily-within-month corr.": x["rc_daily_month"].mean(),
        "Share of months with corr > 0": (x["rc_daily_month"] > 0).mean(),
        "Stock vol (% ann.)": x["stock_ret"].std() * np.sqrt(12) * 100,
        "Bond vol (% ann.)": x["bond_ret"].std() * np.sqrt(12) * 100,
        "60/40 vol (% ann.)": x["ret_6040"].std() * np.sqrt(12) * 100,
    })).round(2)
    out.to_csv(os.path.join(OUT, fname)); say("\n" + title); say(out.to_string())
    return out

b_lvl = bucket_table("infl_yoy", [-5, 2, 3, 4, 6, 20], ["< 2%", "2-3%", "3-4%", "4-6%", "> 6%"],
                     "TABLE 4a. Stock-bond correlation by CPI inflation level (1962-2026)", "table4a_by_inflation_level.csv")
q = m["infl_vol36"].quantile([0, .25, .5, .75, 1]).values.copy(); q[0] -= 1; q[-1] += 1
b_vol = bucket_table("infl_vol36", q, ["Q1 (calmest)", "Q2", "Q3", "Q4 (most volatile)"],
                     "TABLE 4b. Stock-bond correlation by inflation volatility quartile (1962-2026)", "table4b_by_inflation_vol.csv")

q2 = m["core_vol36"].quantile([0, .25, .5, .75, 1]).values.copy(); q2[0] -= 1; q2[-1] += 1
b_cvol = bucket_table("core_vol36", q2, ["Q1 (calmest)", "Q2", "Q3", "Q4 (most volatile)"],
                     "TABLE 4b2. Stock-bond correlation by CORE inflation volatility quartile (1962-2026)", "table4b2_by_core_inflation_vol.csv")

# ---------- 2x2: level x uncertainty
med_l, med_v = m["infl_yoy"].median(), m["infl_vol36"].median()
g = m.assign(L=np.where(m["infl_yoy"] > 3, "Inflation > 3%", "Inflation <= 3%"),
             V=np.where(m["core_vol36"] > m["core_vol36"].median(), "Volatile core inflation", "Stable core inflation"))
two = g.groupby(["L", "V"]).apply(lambda x: pd.Series({"Months": len(x), "Corr. monthly returns": round(x["stock_ret"].corr(x["bond_ret"]), 2),
                                                        "Avg. daily corr.": round(x["rc_daily_month"].mean(), 2)}))
two.to_csv(os.path.join(OUT, "table4c_level_x_volatility.csv"))
say(f"\nTABLE 4c. Level (cut at 3%) x core-inflation volatility (cut at median {m['core_vol36'].median():.2f} pp)"); say(two.to_string())

# ---------- simple correlations of drivers with the non-overlapping correlation
say("\nCORRELATION OF EACH DRIVER WITH THE DAILY-WITHIN-MONTH STOCK-BOND CORRELATION (pairwise samples)")
drv = ["infl_yoy", "core_yoy", "infl_vol36", "core_vol36", "expinf_vol36", "mich_exp", "expinf10", "real_rate_exante", "real_rate_expost", "implied_vol", "realized_vol", "usrec", "y10_me", "fedfunds"]
cc = pd.DataFrame({"corr with rc_daily_month": [m[c].corr(m["rc_daily_month"]) for c in drv],
                   "corr with corr_roll36": [m[c].corr(m["corr_roll36"]) for c in drv],
                   "first month": [m[c].first_valid_index().strftime("%Y-%m") for c in drv]}, index=drv).round(2)
cc.to_csv(os.path.join(OUT, "table_driver_correlations.csv")); say(cc.to_string())

# ---------- decade table
say("\nBY DECADE")
dec = m.groupby((m.index.year // 10) * 10).apply(lambda x: pd.Series({
    "corr": x["stock_ret"].corr(x["bond_ret"]), "infl": x["infl_yoy"].mean(), "infl_vol": x["infl_vol36"].mean(), "core_vol": x["core_vol36"].mean(),
    "real_rate": x["real_rate_exante"].mean(), "vix_or_rvol": x["realized_vol"].mean()})).round(2)
dec.to_csv(os.path.join(OUT, "table_by_decade.csv")); say(dec.to_string())
open(os.path.join(OUT, "exploratory_output.txt"), "w").write("\n".join(lines))
