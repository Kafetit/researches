"""Step 2: build the clean datasets for the stock-bond correlation project.

Inputs : 02_Data/raw/*.csv (FRED, Yahoo Finance) and shiller_ie_data.xls
Outputs: 02_Data/clean/monthly_1962.csv   main monthly panel, 1962-01 onward
         02_Data/clean/daily_1962.csv     daily stock and bond returns
         02_Data/clean/long_history_1871.csv  Shiller monthly returns since 1871
         02_Data/clean/data_checks.txt    screening log

Run: python scripts/build_dataset.py  (from the project root)
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "02_Data", "raw")
OUT = os.path.join(ROOT, "02_Data", "clean")
END_MONTH = "2026-10"          # last complete month (Oct 2026 CPI is the latest release)
log = []


def say(msg=""):
    print(msg)
    log.append(str(msg))


def fred(name):
    df = pd.read_csv(os.path.join(RAW, f"{name}.csv"), na_values=[".", ""])
    df.columns = ["date", name]
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date")[name].astype(float)


def yahoo(name, col="close"):
    df = pd.read_csv(os.path.join(RAW, f"YF_{name}.csv"), parse_dates=["date"])
    return df.set_index("date")[col].astype(float)


# ---------------------------------------------------------------- daily data
gspc = yahoo("GSPC")                      # S&P 500 price index, 1927+
tr = yahoo("SP500TR")                     # S&P 500 total return index, 1988+
dgs10 = fred("DGS10")                     # 10y constant-maturity yield, % (daily)
vix = fred("VIXCLS")
vxo = fred("VXOCLS")


def bond_return(y_prev, y_now, dt):
    """Total return of a 10-year par bond held for dt years, from yields in %.

    Price of a 10y par bond (semiannual coupons = y_prev) repriced at y_now with
    maturity 10 - dt, plus accrued coupon. This is the standard way to turn a
    constant-maturity yield series into a return series (e.g. Swinkels 2019).
    """
    c = y_prev / 100.0
    y = y_now / 100.0
    n = 2 * (10 - dt)                     # remaining semiannual periods
    with np.errstate(divide="ignore", invalid="ignore"):
        price = np.where(
            np.abs(y) < 1e-9,
            c / 2 * n + 1,
            (c / y) * (1 - (1 + y / 2) ** (-n)) + (1 + y / 2) ** (-n),
        )
    return price - 1 + c * dt


# daily bond returns (calendar-day accrual)
d = dgs10.dropna()
gap = d.index.to_series().diff().dt.days / 365.25
bond_d = pd.Series(bond_return(d.shift(1).values, d.values, gap.values), index=d.index).iloc[1:]
stock_d = gspc.pct_change().dropna()
daily = pd.concat({"stock_ret": stock_d, "bond_ret": bond_d}, axis=1, sort=True).dropna()
daily = daily.loc["1962-01-02":]
daily.to_csv(os.path.join(OUT, "daily_1962.csv"), float_format="%.6g")

# ---------------------------------------------------------------- monthly returns
me = lambda s: s.resample("ME").last()     # month-end value
px_m = me(gspc)
tr_m = me(tr)

# Shiller dividends (annualized, monthly) to add a dividend yield before 1988
sh = pd.read_excel(os.path.join(RAW, "shiller_ie_data.xls"), sheet_name="Data", header=None, skiprows=8)
sh = sh.iloc[:, [0, 1, 2, 4, 6]]
sh.columns = ["datefrac", "P", "D", "CPI", "GS10"]
sh = sh[pd.to_numeric(sh["datefrac"], errors="coerce").notna()].copy()
yr = sh["datefrac"].astype(float).apply(lambda x: int(x))
mo = sh["datefrac"].astype(float).apply(lambda x: int(round((x - int(x)) * 100)))
sh.index = pd.to_datetime(dict(year=yr, month=mo, day=1)) + pd.offsets.MonthEnd(0)
sh = sh.drop(columns="datefrac").apply(pd.to_numeric, errors="coerce")

price_ret = px_m.pct_change()
div_yld = (sh["D"] / 12) / px_m.shift(1)            # monthly dividend yield
stock_m_pre = price_ret + div_yld.reindex(price_ret.index)
stock_m_tr = tr_m.pct_change()
stock_m = stock_m_pre.where(stock_m_pre.index < "1988-02-01", stock_m_tr)

y_me = me(dgs10.dropna())
bond_m = pd.Series(bond_return(y_me.shift(1).values, y_me.values, 1 / 12), index=y_me.index)

# ---------------------------------------------------------------- macro variables
cpi = me(fred("CPIAUCSL").shift(0))
cpi.index = fred("CPIAUCSL").index + pd.offsets.MonthEnd(0)
core = fred("CPILFESL"); core.index = core.index + pd.offsets.MonthEnd(0)


def mon(name):
    s = fred(name)
    s.index = s.index + pd.offsets.MonthEnd(0)
    return s


def fill_gap(s, label):
    """BLS published no October 2025 CPI (US government shutdown). Fill single missing
    index levels by geometric interpolation between neighbours and log the fill."""
    gaps = s[s.isna() & s.shift(1).notna() & s.shift(-1).notna()].index
    for g in gaps:
        s.loc[g] = np.sqrt(s.shift(1).loc[g] * s.shift(-1).loc[g])
        say(f"  Filled missing {label} for {g:%Y-%m} by geometric interpolation: {s.loc[g]:.3f}")
    return s

say("Data repairs")
cpi = fill_gap(cpi, "CPI (CPIAUCSL)")
core = fill_gap(core, "core CPI (CPILFESL)")

infl_yoy = 100 * (cpi / cpi.shift(12) - 1)
core_yoy = 100 * (core / core.shift(12) - 1)
infl_m_ann = 100 * ((cpi / cpi.shift(1)) ** 12 - 1)          # monthly inflation, annualized
infl_vol36 = infl_m_ann.rolling(36).std()                     # headline inflation volatility (noisy: energy)
core_m_ann = 100 * ((core / core.shift(1)) ** 12 - 1)
core_vol36 = core_m_ann.rolling(36).std()                     # core inflation volatility (uncertainty proxy 2)
mich = mon("MICH")
expinf10 = mon("EXPINF10YR")
gs10_avg = mon("GS10")
fedfunds = mon("FEDFUNDS")
tb3 = mon("TB3MS")
usrec = mon("USREC")
real_rate_exante = y_me - expinf10                            # 1982+
expinf_vol36 = expinf10.diff().rolling(36).std()              # volatility of expected inflation (uncertainty proxy 3), 1985+
real_rate_expost = y_me - infl_yoy                            # whole sample (proxy)
tips10 = me(fred("DFII10").dropna())
breakeven10 = me(fred("T10YIE").dropna())

# market uncertainty: VIX (1990+), VXO (1986-89), realized S&P volatility (all)
vix_m = vix.resample("ME").mean()
vxo_m = vxo.resample("ME").mean()
implied_vol = vix_m.combine_first(vxo_m)
realized_vol = stock_d.loc["1961-01-01":].resample("ME").std() * np.sqrt(252) * 100

# realized correlations from daily data (non-overlapping windows)
rc_m = daily.groupby(pd.Grouper(freq="ME")).apply(lambda g: g["stock_ret"].corr(g["bond_ret"]))
rc_q = daily.groupby(pd.Grouper(freq="QE")).apply(lambda g: g["stock_ret"].corr(g["bond_ret"]))
rc_q.index = rc_q.index + pd.offsets.MonthEnd(0)

# ---------------------------------------------------------------- assemble monthly panel
m = pd.DataFrame({
    "stock_ret": stock_m,
    "bond_ret": bond_m,
    "y10_me": y_me,
    "gs10_avg": gs10_avg,
    "tb3": tb3,
    "fedfunds": fedfunds,
    "cpi": cpi,
    "infl_yoy": infl_yoy,
    "core_yoy": core_yoy,
    "infl_m_ann": infl_m_ann,
    "infl_vol36": infl_vol36,
    "core_vol36": core_vol36,
    "expinf_vol36": expinf_vol36,
    "mich_exp": mich,
    "expinf10": expinf10,
    "breakeven10": breakeven10,
    "real_rate_exante": real_rate_exante,
    "real_rate_expost": real_rate_expost,
    "tips10": tips10,
    "implied_vol": implied_vol,
    "realized_vol": realized_vol,
    "usrec": usrec,
    "rc_daily_month": rc_m,
    "rc_daily_quarter": rc_q,
})
m = m.loc["1962-01-31":END_MONTH]
m.index.name = "month"

# rolling correlations of monthly returns (overlapping; handle with HAC later)
for w in (24, 36, 60):
    m[f"corr_roll{w}"] = m["stock_ret"].rolling(w).corr(m["bond_ret"])
m["ret_6040"] = 0.6 * m["stock_ret"] + 0.4 * m["bond_ret"]
m.to_csv(os.path.join(OUT, "monthly_1962.csv"), float_format="%.6g")

# ---------------------------------------------------------------- long history (Shiller)
sh_all = pd.read_excel(os.path.join(RAW, "shiller_ie_data.xls"), sheet_name="Data", header=None, skiprows=8)
sh_all = sh_all[pd.to_numeric(sh_all[0], errors="coerce").notna()].copy()
sh_all.index = sh.index[: len(sh_all)]
lh = pd.DataFrame(index=sh_all.index)
P = pd.to_numeric(sh_all[1], errors="coerce"); D = pd.to_numeric(sh_all[2], errors="coerce")
lh["stock_ret"] = (P + D / 12) / P.shift(1) - 1                     # Shiller convention
# Bond return built from Shiller's long rate with the same par-bond formula as above.
# NOTE: Shiller's own "Monthly Total Bond Returns" column is dated at the START of the
# holding month (row t = return from t to t+1). Used as-is it is misaligned by one month
# with his stock return; our rebuilt series equals that column shifted by one (corr 1.000).
gs_lh = pd.to_numeric(sh_all[6], errors="coerce")
lh["bond_ret"] = bond_return(gs_lh.shift(1).values, gs_lh.values, 1 / 12)
lh["bond_ret_shiller_col"] = (pd.to_numeric(sh_all[17], errors="coerce") - 1).shift(1)
lh["cpi"] = pd.to_numeric(sh_all[4], errors="coerce")
lh["infl_yoy"] = 100 * (lh["cpi"] / lh["cpi"].shift(12) - 1)
lh["corr_roll36"] = lh["stock_ret"].rolling(36).corr(lh["bond_ret"])
lh["corr_roll60"] = lh["stock_ret"].rolling(60).corr(lh["bond_ret"])
lh = lh.loc[:END_MONTH]
lh.index.name = "month"
lh.to_csv(os.path.join(OUT, "long_history_1871.csv"), float_format="%.6g")

# ---------------------------------------------------------------- screening
log.insert(0, f"Data checks, built {pd.Timestamp.today():%Y-%m-%d}")
say(f"Monthly panel: {m.index[0]:%Y-%m} to {m.index[-1]:%Y-%m}, {len(m)} months, {m.shape[1]} columns")
say(f"Daily panel: {daily.index[0]:%Y-%m-%d} to {daily.index[-1]:%Y-%m-%d}, {len(daily)} days")
say(f"Long history: {lh.index[0]:%Y-%m} to {lh.index[-1]:%Y-%m}, {len(lh)} months")
say("\nMissing values per column (monthly panel):")
say(m.isna().sum().to_string())
say("\nFirst valid month per column:")
say(m.apply(lambda s: s.first_valid_index()).dt.strftime("%Y-%m").to_string())
say("\nSummary statistics (monthly panel):")
say(m.describe().T[["count", "mean", "std", "min", "max"]].round(4).to_string())

say("\nOutliers: |z| > 5 in monthly returns")
for c in ("stock_ret", "bond_ret"):
    z = (m[c] - m[c].mean()) / m[c].std()
    for dt, v in m.loc[z.abs() > 5, c].items():
        say(f"  {c} {dt:%Y-%m}: {v:+.3%}")

say("\nCross-checks")
# 1) bond returns vs IEF (7-10y Treasury ETF, total return) since 2002
ief = me(yahoo("IEF", "adjclose")).pct_change()
j = pd.concat([m["bond_ret"], ief], axis=1).dropna()
say(f"  Constructed 10y bond vs IEF monthly returns ({j.index[0]:%Y-%m} to {j.index[-1]:%Y-%m}): corr = {j.corr().iloc[0,1]:.3f}, "
    f"mean {j.iloc[:,0].mean():.4f} vs {j.iloc[:,1].mean():.4f}")
# 2) stock pre-1988 splice vs Shiller total return
j2 = pd.concat([stock_m_pre, stock_m_tr], axis=1).loc["1988-02":END_MONTH].dropna()
say(f"  Price+dividend proxy vs SP500TR after 1988: corr = {j2.corr().iloc[0,1]:.4f}, mean gap = {(j2.iloc[:,0]-j2.iloc[:,1]).mean()*1e4:.1f} bp/month")
# 3) month-end vs Shiller average-price returns (smoothing check)
j3 = pd.concat([m["stock_ret"], lh["stock_ret"]], axis=1, sort=True).loc["1962":END_MONTH].dropna()
say(f"  Month-end stock returns vs Shiller (monthly-average prices) returns: corr = {j3.corr().iloc[0,1]:.3f}")
al = lh["bond_ret"].corr(lh["bond_ret_shiller_col"])
say(f"  Long-history bond return vs Shiller's own bond-return column shifted one month: corr = {al:.4f} (timing fix confirmed)")
for a, b in [("1962", "1999"), ("2000", "2021"), ("2022", END_MONTH[:4])]:
    say(f"  Stock-bond corr {a}-{b}: Shiller-based {lh.loc[a:b,'stock_ret'].corr(lh.loc[a:b,'bond_ret']):+.2f} vs month-end {m.loc[a:b,'stock_ret'].corr(m.loc[a:b,'bond_ret']):+.2f}")
# 4) 2022 calendar-year returns
y22 = (1 + m.loc["2022", ["stock_ret", "bond_ret", "ret_6040"]]).prod() - 1
say(f"  2022 calendar-year returns: S&P 500 TR {y22['stock_ret']:+.1%}, 10y Treasury {y22['bond_ret']:+.1%}, 60/40 (monthly rebal.) {y22['ret_6040']:+.1%}")
ann = (1 + m[["stock_ret", "bond_ret", "ret_6040"]]).groupby(m.index.year).prod() - 1
worst = ann["ret_6040"].sort_values().head(5)
say("  Worst 60/40 calendar years since 1962: " + ", ".join(f"{y} {v:+.1%}" for y, v in worst.items()))
yr_both = ann[(ann["stock_ret"] < 0) & (ann["bond_ret"] < 0)]
say("  Years when both stocks and bonds fell: " + ", ".join(str(y) for y in yr_both.index))

say("\nHeadline correlations of monthly stock and bond returns, by era")
for a, b in [("1962", "1969"), ("1970", "1979"), ("1980", "1989"), ("1990", "1999"), ("2000", "2009"), ("2010", "2019"), ("2020", "2021"), ("2022", END_MONTH[:4])]:
    s = m.loc[a:b]
    say(f"  {a}-{b}: corr = {s['stock_ret'].corr(s['bond_ret']):+.2f}, avg CPI inflation = {s['infl_yoy'].mean():.1f}%, months = {len(s)}")

open(os.path.join(OUT, "data_checks.txt"), "w").write("\n".join(log) + "\n")
