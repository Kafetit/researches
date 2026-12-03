"""
Runs every analysis in the paper and writes figures (outputs/figures) and the
data behind each figure (outputs/tables). Run from the project root:

    python src/analysis.py

Sections
  A. Descriptive history of the auction
  B. Back-test of the auction model against PJM's published results
  C. Data-center counterfactual (calibration + attribution)
  D. Price and shortfall as a function of data-center load
  E. Market power: pivotal suppliers and the incentive to withhold
  F. Backstop auction design: payment rule, cost allocation, forecast risk
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style  # noqa: E402
from model import (DATA, ROOT, OfferStack, clear, load_parameters,  # noqa: E402
                   stack_2028, stack_for_year, vrr_for_year)

import matplotlib.pyplot as plt  # noqa: E402

FIG = ROOT / "outputs" / "figures"
TAB = ROOT / "outputs" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
style.apply()

P = load_parameters()
DC = pd.read_csv(DATA / "datacenter_load.csv").set_index("delivery_year")
OTHER = pd.read_csv(DATA / "other_inputs.csv").set_index("parameter")["value"].astype(float)
YEARS = list(P.index)                      # 2026/27, 2027/28, 2028/29
MAX_SCALE = 325.0 / 260.0                  # highest offer-price scale consistent with
                                           # every offer clearing below the 2028/29 cap
RNG = np.random.default_rng(20261018)
RESULTS: dict = {}


def save(fig, name):
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


# ============================================================================
# A. Descriptive history
# ============================================================================
def section_a():
    h = pd.read_csv(DATA / "bra_history.csv")
    h.to_csv(TAB / "fig01_fig02_bra_history.csv", index=False)

    # Figure 1: clearing price history
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = np.arange(len(h))
    ax.bar(x, h.rto_clearing_price_usd_mw_day, width=0.62, color=style.BLUE,
           label="Actual RTO clearing price", zorder=2)
    m = h.uncapped_simulated_price.notna()
    ax.scatter(x[m], h.uncapped_simulated_price[m], s=60, color=style.ORANGE, zorder=3,
               edgecolor=style.SURFACE, linewidth=2, label="PJM simulation without the price collar")
    for xi, v in zip(x[m], h.uncapped_simulated_price[m]):
        ax.annotate(f"${v:,.0f}", (xi, v), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=8.5, color=style.INK_2)
    for xi, v in zip(x[-4:], h.rto_clearing_price_usd_mw_day.iloc[-4:]):
        ax.annotate(f"${v:,.0f}", (xi, v), textcoords="offset points", xytext=(0, -14),
                    ha="center", fontsize=8.5, color="white")
    ax.set_xticks(x, h.delivery_year, rotation=0, fontsize=8.5)
    ax.set_ylabel("$/MW-day (UCAP)")
    ax.set_ylim(0, 640)
    ax.set_title("Figure 1. PJM capacity prices, 2018/19 to 2028/29 delivery years")
    ax.legend(loc="upper left")
    style.note(fig, "Source: PJM 2028/2029 BRA Report (Table 2 and Appendix); PJM 2026/2027 BRA results presentation.")
    save(fig, "fig01_price_history.png")

    # Figure 2: reserve margin vs target
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(x, h.total_reserve_margin_pct, color=style.BLUE, marker="o", ms=6,
            label="Procured reserve margin (RPM + FRR)")
    ax.plot(x, h.target_irm_pct, color=style.ORANGE, marker="o", ms=6,
            label="Target installed reserve margin")
    ax.annotate(f"{h.total_reserve_margin_pct.iloc[-1]:.1f}%", (x[-1], h.total_reserve_margin_pct.iloc[-1]),
                textcoords="offset points", xytext=(6, -12), fontsize=8.5, color=style.INK_2)
    ax.annotate(f"{h.target_irm_pct.iloc[-1]:.0f}%", (x[-1], h.target_irm_pct.iloc[-1]),
                textcoords="offset points", xytext=(6, 4), fontsize=8.5, color=style.INK_2)
    ax.set_xticks(x, h.delivery_year, fontsize=8.5)
    ax.set_ylabel("Percent above forecast peak")
    ax.set_ylim(10, 26)
    ax.set_title("Figure 2. Reserve margins fell below target in the last two auctions")
    ax.legend(loc="lower left")
    style.note(fig, "Source: PJM 2028/2029 BRA Report, Table 2. Reserve margins converted to ICAP by PJM.")
    save(fig, "fig02_reserve_margin.png")

    # Figure 3: data-center load in the forecast
    d = DC.reset_index()
    d.to_csv(TAB / "fig03_datacenter_load.csv", index=False)
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    x = np.arange(len(d))
    w = 0.36
    ax.bar(x - w / 2 - 0.01, d.dc_load_above_embedded_mw / 1000, w, color=style.BLUE,
           label="Above load already embedded in history", zorder=2)
    ax.bar(x + w / 2 + 0.01, d.dc_load_all_mw / 1000, w, color=style.ORANGE,
           label="All data-center load", zorder=2)
    for xi, v in zip(x, d.dc_load_above_embedded_mw / 1000):
        ax.annotate(f"{v:.1f}", (xi - w / 2, v), textcoords="offset points", xytext=(0, 3),
                    ha="center", fontsize=8.5, color=style.INK_2)
    for xi, v in zip(x, d.dc_load_all_mw / 1000):
        ax.annotate(f"{v:.1f}", (xi + w / 2, v), textcoords="offset points", xytext=(0, 3),
                    ha="center", fontsize=8.5, color=style.INK_2)
    ax.set_xticks(x, [f"{y} BRA" for y in d.delivery_year])
    ax.set_ylabel("GW in peak load forecast")
    ax.set_ylim(0, 25)
    ax.set_title("Figure 3. Data-center load in PJM's peak forecast, by auction")
    ax.legend(loc="upper left")
    style.note(fig, "Source: Monitoring Analytics, Market Monitor Report, July 27, 2026.")
    save(fig, "fig03_datacenter_load.png")


# ============================================================================
# B. Back-test
# ============================================================================
def section_b(scale: float):
    rows = []
    for y in YEARS:
        p = P.loc[y]
        st = stack_for_year(y, scale)
        capped = clear(st, vrr_for_year(y, True), p.frr_mw)
        uncapped = clear(st, vrr_for_year(y, False), p.frr_mw)
        rows.append(dict(
            delivery_year=y,
            pjm_capped_price=p.actual_price, model_capped_price=round(capped.price, 2),
            pjm_uncapped_price=p.pjm_uncapped_price, model_uncapped_price=round(uncapped.price, 2),
            uncapped_error_pct=round(100 * (uncapped.price / p.pjm_uncapped_price - 1), 1),
            pjm_cost_bn=pd.read_csv(DATA / "bra_history.csv").set_index("delivery_year").loc[y, "cleared_times_price_usd_bn"],
            model_cost_bn=round(capped.annual_cost_bn, 2),
            model_pct_of_rr=round(100 * capped.pct_of_rr, 2),
            model_shortfall_mw=round(capped.shortfall, 0),
        ))
    bt = pd.DataFrame(rows)
    bt.to_csv(TAB / "fig04_backtest.csv", index=False)
    RESULTS["backtest"] = bt.to_dict(orient="records")

    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    x = np.arange(len(bt))
    w = 0.36
    ax.bar(x - w / 2 - 0.01, bt.pjm_uncapped_price, w, color=style.BLUE, label="PJM simulation", zorder=2)
    ax.bar(x + w / 2 + 0.01, bt.model_uncapped_price, w, color=style.ORANGE, label="This model", zorder=2)
    for xi, a, b, e in zip(x, bt.pjm_uncapped_price, bt.model_uncapped_price, bt.uncapped_error_pct):
        ax.annotate(f"${a:,.0f}", (xi - w / 2, a), textcoords="offset points", xytext=(0, 3), ha="center",
                    fontsize=8.5, color=style.INK_2)
        ax.annotate(f"${b:,.0f} ({e:+.1f}%)", (xi + w / 2, b), textcoords="offset points", xytext=(0, 3),
                    ha="center", fontsize=8.5, color=style.INK_2)
    ax.set_xticks(x, [f"{y} BRA" for y in bt.delivery_year])
    ax.set_ylabel("$/MW-day (UCAP)")
    ax.set_ylim(0, 650)
    ax.set_title("Figure 4. Back-test: clearing prices without the collar")
    ax.legend(loc="upper left")
    style.note(fig, "With the collar, the model reproduces all three actual prices exactly (each cleared at the cap). "
               "Sources: PJM BRA reports; author's model.")
    save(fig, "fig04_backtest.png")
    return bt


# ============================================================================
# C. Data-center counterfactual
# ============================================================================
def dc_attribution(year: str, scale: float, dc_mw: float) -> dict:
    p = P.loc[year]
    st = stack_for_year(year, scale)
    v = vrr_for_year(year, True)
    base = clear(st, v, p.frr_mw)
    rr_cf = p.reliability_requirement_mw - dc_mw * p.forecast_pool_requirement
    cf = clear(st, v.with_rr(rr_cf), p.frr_mw)
    return dict(base_price=base.price, base_cost_bn=base.annual_cost_bn,
                cf_rr=rr_cf, cf_price=cf.price, cf_cleared=cf.rpm_cleared,
                cf_cost_bn=cf.annual_cost_bn,
                attributed_bn=base.annual_cost_bn - cf.annual_cost_bn)


def calibrate_scale(target_bn: float) -> float:
    """Find the offer-price scale for which the 2028/29 counterfactual
    (removing data-center load above embedded levels) reproduces the market
    monitor's published attribution. Attribution falls as offers rise, so
    bisection on [0, MAX_SCALE] works."""
    dc = DC.loc["2028/29", "dc_load_above_embedded_mw"]
    lo, hi = 0.0, MAX_SCALE
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if dc_attribution("2028/29", mid, dc)["attributed_bn"] > target_bn:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def section_c():
    target = DC.loc["2028/29", "imm_dc_attributed_cost_usd_bn"]
    scale = calibrate_scale(target)
    RESULTS["calibrated_scale"] = scale
    rows = []
    for y in YEARS:
        for label, col in [("above embedded", "dc_load_above_embedded_mw"), ("all", "dc_load_all_mw")]:
            dc = DC.loc[y, col]
            r_cal = dc_attribution(y, scale, dc)
            r_low_offers = dc_attribution(y, 0.0, dc)          # all offers at $0: supply vertical
            r_high_offers = dc_attribution(y, MAX_SCALE, dc)   # highest offers consistent with data
            rows.append(dict(delivery_year=y, dc_definition=label, dc_mw=dc,
                             cf_price_calibrated=round(r_cal["cf_price"], 1),
                             cf_cleared_mw_calibrated=round(r_cal["cf_cleared"], 0),
                             attributed_bn_calibrated=round(r_cal["attributed_bn"], 2),
                             attributed_bn_low_offer_bound=round(r_low_offers["attributed_bn"], 2),
                             attributed_bn_high_offer_bound=round(r_high_offers["attributed_bn"], 2),
                             base_cost_bn=round(r_cal["base_cost_bn"], 2),
                             imm_estimate_bn=DC.loc[y, "imm_dc_attributed_cost_usd_bn"]))
    att = pd.DataFrame(rows)
    att.to_csv(TAB / "fig06_dc_attribution.csv", index=False)
    RESULTS["attribution"] = att.to_dict(orient="records")

    # Figure 5: attribution by year (above-embedded definition), range + IMM
    a = att[att.dc_definition == "above embedded"].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.5, 3.9))
    x = np.arange(len(a))
    ax.bar(x, a.attributed_bn_calibrated, 0.5, color=style.BLUE, zorder=2,
           label="This model (calibrated offer prices)")
    lo = a[["attributed_bn_low_offer_bound", "attributed_bn_high_offer_bound"]].min(axis=1)
    hi = a[["attributed_bn_low_offer_bound", "attributed_bn_high_offer_bound"]].max(axis=1)
    ax.vlines(x, lo, hi, color=style.INK_2, linewidth=1.4, zorder=3, label="Range across offer-price assumptions")
    ax.hlines(lo, x - 0.08, x + 0.08, color=style.INK_2, linewidth=1.4, zorder=3)
    ax.hlines(hi, x - 0.08, x + 0.08, color=style.INK_2, linewidth=1.4, zorder=3)
    m = a.imm_estimate_bn.notna()
    ax.scatter(x[m] + 0.32, a.imm_estimate_bn[m], s=64, color=style.ORANGE, zorder=4,
               edgecolor=style.SURFACE, linewidth=2, label="Market monitor estimate")
    for xi, v in zip(x, a.attributed_bn_calibrated):
        ax.annotate(f"${v:.1f}B", (xi, v), textcoords="offset points", xytext=(-24, 3),
                    ha="center", fontsize=8.5, color=style.INK_2)
    for xi, v in zip(x[m], a.imm_estimate_bn[m]):
        ax.annotate(f"${v:.1f}B", (xi + 0.32, v), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=8.5, color=style.INK_2)
    ax.set_xticks(x, [f"{y} BRA" for y in a.delivery_year])
    ax.set_ylabel("$ billion per delivery year")
    ax.set_ylim(0, 10)
    ax.set_title("Figure 6. Capacity charges attributable to data-center load")
    ax.legend(loc="upper left", fontsize=8.5)
    style.note(fig, "Counterfactual removes data-center load above embedded levels from the forecast. The model is calibrated "
               "to the 2028/29 market monitor figure; 2026/27 and 2027/28 are out of sample. 2027/28 IMM value from a secondary source.")
    save(fig, "fig06_dc_attribution.png")

    # Figure 6: supply and demand, 2028/29
    p = P.loc["2028/29"]
    st = stack_2028(scale)
    v_cap = vrr_for_year("2028/29", True)
    v_unc = vrr_for_year("2028/29", False)
    dc = DC.loc["2028/29", "dc_load_above_embedded_mw"]
    v_cf = v_cap.with_rr(p.reliability_requirement_mw - dc * p.forecast_pool_requirement)
    q = np.linspace(110_000, 170_000, 2000)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.plot(q / 1000, v_unc.price(q), color=style.MUTED, linewidth=1.4, label="Demand curve without collar")
    ax.plot(q / 1000, v_cap.price(q), color=style.BLUE, label="Demand curve with collar (actual)")
    ax.plot(q / 1000, v_cf.price(q), color=style.AQUA, label="Demand curve without data-center growth")
    finite = np.isfinite(st.price)
    cum = np.concatenate([[0], np.cumsum(st.mw[finite])]) + p.frr_mw
    pr = np.concatenate([[st.price[finite][0]], st.price[finite]])
    ax.step(cum / 1000, pr, where="pre", color=style.ORANGE, label="Stylized supply (RPM offers + FRR)")
    base = clear(st, v_cap, p.frr_mw)
    cf = clear(st, v_cf, p.frr_mw)
    ax.scatter([base.total_committed / 1000], [base.price], s=70, color=style.BLUE, zorder=5,
               edgecolor=style.SURFACE, linewidth=2)
    ax.annotate(f"Actual: ${base.price:.0f}, {base.shortfall:,.0f} MW short",
                (base.total_committed / 1000, base.price), xytext=(14, -75), textcoords="offset points",
                fontsize=8.5, color=style.INK_2, arrowprops=dict(arrowstyle="-", color=style.MUTED, lw=0.8))
    ax.scatter([cf.total_committed / 1000], [cf.price], s=70, color=style.AQUA, zorder=5,
               edgecolor=style.SURFACE, linewidth=2)
    ax.annotate(f"Counterfactual: ${cf.price:.0f}", (cf.total_committed / 1000, cf.price),
                xytext=(-130, -38), textcoords="offset points", fontsize=8.5, color=style.INK_2,
                arrowprops=dict(arrowstyle="-", color=style.MUTED, lw=0.8))
    ax.axvline(p.reliability_requirement_mw / 1000, color=style.AXIS, linewidth=0.8, zorder=0)
    ax.text(p.reliability_requirement_mw / 1000 + 0.4, 30, "Reliability requirement", fontsize=8, color=style.MUTED, va="bottom")
    ax.set_xlim(118, 170)
    ax.set_ylim(0, 620)
    ax.set_xlabel("Total committed capacity, GW UCAP (RPM + FRR)")
    ax.set_ylabel("$/MW-day (UCAP)")
    ax.set_title("Figure 5. The 2028/29 auction and the no-data-center counterfactual")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.86), fontsize=8.5)
    style.note(fig, "Supply offers are stylized (individual offers are not public). Sources: PJM planning parameters and BRA report; Brattle (2025) VRR filing; author's model.")
    save(fig, "fig05_supply_demand_2028.png")
    pd.DataFrame({"q_total_mw": q, "vrr_uncapped": v_unc.price(q), "vrr_capped": v_cap.price(q),
                  "vrr_no_dc_growth": v_cf.price(q)}).to_csv(TAB / "fig05_demand_curves.csv", index=False)
    pd.DataFrame({"cum_q_total_mw": cum[1:], "offer_price": st.price[finite]}).to_csv(
        TAB / "fig05_supply_stack.csv", index=False)
    return scale


# ============================================================================
# D. Price and shortfall vs data-center load
# ============================================================================
def section_d(scale: float):
    p = P.loc["2028/29"]
    dc_actual = DC.loc["2028/29", "dc_load_above_embedded_mw"]
    rr_no_dc = p.reliability_requirement_mw - dc_actual * p.forecast_pool_requirement
    st = stack_2028(scale)
    xs = np.arange(0, 30_001, 250)
    rows = []
    for x in xs:
        rr = rr_no_dc + x * p.forecast_pool_requirement
        c = clear(st, vrr_for_year("2028/29", True).with_rr(rr), p.frr_mw)
        u = clear(st, vrr_for_year("2028/29", False).with_rr(rr), p.frr_mw)
        rows.append(dict(dc_gw=x / 1000, price_capped=c.price, price_uncapped=u.price,
                         shortfall_mw=c.shortfall, cost_capped_bn=c.annual_cost_bn,
                         cost_uncapped_bn=u.annual_cost_bn))
    s = pd.DataFrame(rows)
    s.to_csv(TAB / "fig07_price_vs_dc_load.csv", index=False)

    # regime boundaries
    first_above_floor = s.loc[s.price_capped > p.collar_floor + 0.5, "dc_gw"].min()
    first_at_cap = s.loc[s.price_capped >= p.collar_cap - 0.01, "dc_gw"].min()
    first_short = s.loc[s.shortfall_mw > 1, "dc_gw"].min()
    band = s[(s.dc_gw >= first_above_floor) & (s.dc_gw <= first_at_cap)]
    slope = np.polyfit(band.dc_gw, band.cost_capped_bn, 1)[0] if len(band) > 2 else np.nan
    RESULTS["regimes"] = dict(first_above_floor_gw=first_above_floor, first_at_cap_gw=first_at_cap,
                              first_shortfall_gw=first_short, cost_slope_bn_per_gw_in_band=slope,
                              actual_dc_gw=dc_actual / 1000)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.0))
    ax = axes[0]
    ax.plot(s.dc_gw, s.price_uncapped, color=style.ORANGE, label="Without collar")
    ax.plot(s.dc_gw, s.price_capped, color=style.BLUE, label="With collar (actual rules)")
    ax.axvline(dc_actual / 1000, color=style.AXIS, linewidth=0.8)
    ax.text(dc_actual / 1000 + 0.3, 40, "2028/29\nforecast", fontsize=8, color=style.MUTED)
    ax.set_xlabel("Data-center load added to forecast, GW")
    ax.set_ylabel("$/MW-day (UCAP)")
    ax.set_ylim(0, 620)
    ax.set_title("(a) Clearing price")
    ax.legend(loc="upper left", fontsize=8.5)
    ax = axes[1]
    ax.plot(s.dc_gw, s.shortfall_mw / 1000, color=style.BLUE)
    ax.axvline(dc_actual / 1000, color=style.AXIS, linewidth=0.8)
    ax.set_xlabel("Data-center load added to forecast, GW")
    ax.set_ylabel("GW below reliability requirement")
    ax.set_title("(b) Reliability shortfall (with collar)")
    fig.suptitle("Figure 7. How data-center load moves the 2028/29 auction through three regimes",
                 x=0.01, ha="left", fontsize=11.5, fontweight="bold", color=style.INK)
    style.note(fig, "Holds 2028/29 supply fixed and adds data-center load (scaled by the forecast pool requirement) to the reliability requirement. Author's model.")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig07_price_vs_dc_load.png")
    return s


# ============================================================================
# E. Market power
# ============================================================================
def supplier_profit_after_withholding(st: OfferStack, share: float, withhold_mw: float,
                                      vrr, frr: float):
    """Supplier owns `share` of every offer block (a diversified portfolio).
    It withholds `withhold_mw` of its highest-priced MW (those with the least
    margin), the rest of the market offers as before. Returns
    (price, supplier cleared MW, supplier profit $/day). Offer prices serve as a
    proxy for avoidable cost, so profit = sum over cleared MW of (price - offer)."""
    own = st.mw * share
    other = st.mw * (1 - share)
    # remove withheld MW from the supplier's highest-priced blocks first
    own_after = own.copy()
    remaining = withhold_mw
    finite_idx = np.nonzero(np.isfinite(st.price))[0][::-1]
    for i in finite_idx:
        take = min(own_after[i], remaining)
        own_after[i] -= take
        remaining -= take
        if remaining <= 0:
            break
    new = OfferStack(st.price.copy(), other + own_after)
    res = clear(new, vrr, frr)
    # allocate cleared MW block by block (pro rata within a partially cleared block)
    cum = np.cumsum(new.mw)
    start = cum - new.mw
    cleared_block = np.clip(res.rpm_cleared - start, 0, new.mw)
    frac = np.divide(cleared_block, new.mw, out=np.zeros_like(new.mw), where=new.mw > 0)
    own_cleared = own_after * frac
    fin = np.isfinite(new.price)
    profit = float(np.sum(own_cleared[fin] * (res.price - new.price[fin])))
    return res.price, float(own_cleared.sum()), profit


def section_e(scale: float):
    p = P.loc["2028/29"]
    dc_actual = DC.loc["2028/29", "dc_load_above_embedded_mw"]
    rr_no_dc = p.reliability_requirement_mw - dc_actual * p.forecast_pool_requirement
    st = stack_2028(scale)
    total_supply = float(st.mw[np.isfinite(st.price)].sum()) + p.frr_mw
    shares = [0.08, 0.13, 0.18]
    top3 = 0.29                       # stylized: 13% + 9% + 7%
    xs = np.arange(0, 30_001, 1000)
    w_grid = np.arange(0, 8001, 250)
    rows = []
    for x in xs:
        rr = rr_no_dc + x * p.forecast_pool_requirement
        for collar in (True, False):
            v = vrr_for_year("2028/29", collar).with_rr(rr)
            for s in shares:
                base_price, _, base_profit = supplier_profit_after_withholding(st, s, 0.0, v, p.frr_mw)
                best = (0.0, base_price, base_profit)
                for w in w_grid[1:]:
                    pr, _, prof = supplier_profit_after_withholding(st, s, w, v, p.frr_mw)
                    if prof > best[2] + 1e-6:
                        best = (w, pr, prof)
                rows.append(dict(dc_gw=x / 1000, collar=collar, share=s, rr=rr,
                                 competitive_price=base_price, optimal_withholding_mw=best[0],
                                 price_with_withholding=best[1],
                                 price_uplift=best[1] - base_price,
                                 profit_gain_musd_per_year=(best[2] - base_profit) * 365 / 1e6,
                                 rsi_largest=(total_supply - s * (total_supply - p.frr_mw)) / rr,
                                 rsi_top3=(total_supply - top3 * (total_supply - p.frr_mw)) / rr))
    mp = pd.DataFrame(rows)
    mp.to_csv(TAB / "fig08_market_power.csv", index=False)
    RESULTS["market_power_peak"] = (
        mp[mp.collar].groupby("share").apply(
            lambda g: g.loc[g.price_uplift.idxmax(), ["dc_gw", "price_uplift", "optimal_withholding_mw"]].to_dict()
        ).to_dict())
    RESULTS["market_power_at_actual"] = (
        mp[(mp.collar) & (np.isclose(mp.dc_gw, 16.0))][["share", "price_uplift", "optimal_withholding_mw"]]
        .to_dict(orient="records"))

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.0))
    ax = axes[0]
    for s, c in zip(shares, style.SERIES):
        g = mp[(mp.collar) & (mp.share == s)]
        ax.plot(g.dc_gw, g.profit_gain_musd_per_year, color=c, marker="o", ms=4, label=f"Supplier holds {s:.0%} of offers")
    ax.axvline(dc_actual / 1000, color=style.AXIS, linewidth=0.8)
    ax.set_xlabel("Data-center load added to forecast, GW")
    ax.set_ylabel("Extra profit from withholding, $M per year")
    ax.set_title("(a) Gain from withholding (with collar)")
    ax.legend(loc="upper right", fontsize=8)
    ax = axes[1]
    g = mp[(mp.collar) & (mp.share == 0.13)]
    ax.plot(g.dc_gw, g.rsi_largest, color=style.BLUE, label="Without largest supplier (13%)")
    ax.plot(g.dc_gw, g.rsi_top3, color=style.ORANGE, label="Without three largest (29%)")
    ax.axhline(1.0, color=style.INK_2, linewidth=0.8)
    ax.text(30, 0.99, "Below 1: the excluded supplier(s) are pivotal", fontsize=8, color=style.INK_2, va="top", ha="right")
    ax.set_ylim(0.6, 1.05)
    ax.axvline(dc_actual / 1000, color=style.AXIS, linewidth=0.8)
    ax.set_xlabel("Data-center load added to forecast, GW")
    ax.set_ylabel("Residual supply / reliability requirement")
    ax.set_title("(b) Residual supply index")
    ax.legend(loc="lower left", fontsize=8)
    fig.suptitle("Figure 8. Market power rises, then disappears behind the price cap",
                 x=0.01, ha="left", fontsize=11.5, fontweight="bold", color=style.INK)
    style.note(fig, "Stylized portfolios: the supplier owns the same share of every offer block and withholds its highest-priced MW. "
               "Ignores PJM's must-offer and offer-cap mitigation, so it measures the structural incentive those rules exist to block.")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig08_market_power.png")
    return mp


# ============================================================================
# F. Backstop auction design
# ============================================================================
def pay_as_bid_bid_function(n_others: int, q: int, lo: float, hi: float, draws: int = 200_000):
    """Symmetric equilibrium bid for single-unit sellers in a pay-as-bid
    procurement auction with independent costs ~ U[lo, hi]:
        b(c) = E[Y | Y > c],
    where Y is the q-th lowest cost among the other n_others sellers. (By
    revenue equivalence, this equals the expected uniform-price payment when the
    price is set by the first rejected offer.)"""
    u = np.sort(RNG.uniform(lo, hi, size=(draws, n_others)), axis=1)
    y = np.sort(u[:, q - 1])
    cs = np.linspace(lo, hi, 201)
    # E[Y | Y > c] via sorted tail means
    tail_sum = np.cumsum(y[::-1])[::-1]
    idx = np.searchsorted(y, cs, side="right")
    bids = np.where(idx < draws, tail_sum[np.minimum(idx, draws - 1)] / np.maximum(draws - idx, 1), hi)
    return cs, bids


def section_f(scale: float):
    lo, hi = OTHER["ct_net_cone_low"], OTHER["ct_net_cone_high"]       # Brattle +/-40% range
    cap = OTHER["rbp_max_weighted_avg_price"]
    unit_mw = 170.0
    q_units = int(round(OTHER["rbp_target_mw"] / unit_mw))             # ~40 units
    n_units = 60
    sims = 20_000
    cs, bids = pay_as_bid_bid_function(n_units - 1, q_units, lo, hi)

    base_costs = RNG.uniform(lo, hi, size=(sims, n_units))   # common random numbers for every case

    def run(large_units: int, withhold: int):
        """Returns per-sim (uniform competitive, uniform w/ withholding, pay-as-bid) avg price paid.
        The first `large_units` projects belong to one large seller."""
        costs = base_costs
        large = np.zeros(n_units, bool)
        large[:large_units] = True
        # uniform price, truthful bids, price = first rejected offer
        srt = np.sort(costs, axis=1)
        p_uni = srt[:, q_units]
        # uniform price with the large firm withholding its `withhold` highest-cost units (bid at cap)
        c2 = costs.copy()
        if large_units and withhold:
            lc = c2[:, :large_units]
            order = np.argsort(-lc, axis=1)[:, :withhold]
            rows = np.arange(sims)[:, None]
            lc[rows, order] = cap
            c2[:, :large_units] = lc
        srt2 = np.sort(c2, axis=1)
        p_uni_w = np.minimum(srt2[:, q_units], cap)
        # large firm profit under uniform with withholding (for choosing withhold level)
        win2 = c2 < srt2[:, [q_units]]
        prof_large = np.sum(np.where(win2[:, :large_units], p_uni_w[:, None] - costs[:, :large_units], 0), axis=1)
        # pay-as-bid: everyone bids b(c); buyer pays own bids of the q lowest
        b = np.interp(costs, cs, bids)
        b_sorted = np.sort(b, axis=1)[:, :q_units]
        p_pab = b_sorted.mean(axis=1)
        return p_uni, p_uni_w, p_pab, prof_large

    rows = []
    dist = {}
    for share_units in [0, 6, 10, 14]:
        best_w, best_profit = 0, -np.inf
        for w in range(0, share_units + 1):
            _, _, _, prof = run(share_units, w)
            if prof.mean() > best_profit:
                best_w, best_profit = w, prof.mean()
        p_uni, p_uni_w, p_pab, _ = run(share_units, best_w)
        rows.append(dict(large_firm_units=share_units,
                         large_firm_share_of_target=round(share_units / q_units, 2),
                         optimal_units_withheld=best_w,
                         uniform_competitive_mean=p_uni.mean(), uniform_competitive_sd=p_uni.std(),
                         uniform_strategic_mean=p_uni_w.mean(), uniform_strategic_sd=p_uni_w.std(),
                         pay_as_bid_mean=p_pab.mean(), pay_as_bid_sd=p_pab.std()))
        if share_units == 10:
            dist = dict(uniform_competitive=p_uni, uniform_strategic=p_uni_w, pay_as_bid=p_pab)
    fmt = pd.DataFrame(rows)
    fmt.to_csv(TAB / "fig09_backstop_formats.csv", index=False)
    RESULTS["backstop_formats"] = fmt.to_dict(orient="records")
    RESULTS["backstop_setup"] = dict(unit_mw=unit_mw, q_units=q_units, n_units=n_units,
                                     cost_lo=lo, cost_hi=hi, sims=sims)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.0))
    ax = axes[0]
    data = [dist["uniform_competitive"], dist["pay_as_bid"], dist["uniform_strategic"]]
    labels = ["Uniform price,\ncompetitive bids", "Pay-as-bid", "Uniform price,\nlarge seller withholds"]
    bp = ax.boxplot(data, tick_labels=labels, widths=0.45, patch_artist=True, showfliers=False,
                    medianprops=dict(color=style.INK, linewidth=1.4))
    for patch, c in zip(bp["boxes"], [style.BLUE, style.AQUA, style.ORANGE]):
        patch.set_facecolor(c)
        patch.set_edgecolor(c)
        patch.set_alpha(0.85)
    for el in ["whiskers", "caps"]:
        for line in bp[el]:
            line.set_color(style.INK_2)
    ax.set_ylabel("Average price paid, $/MW-day")
    ax.set_title("(a) Distribution, largest seller at 25%")
    ax.tick_params(axis="x", labelsize=8.5)
    ax = axes[1]
    x = fmt.large_firm_share_of_target * 100
    ax.plot(x, fmt.uniform_competitive_mean, color=style.BLUE, marker="o", ms=6, label="Uniform, competitive (hidden under pay-as-bid)")
    ax.plot(x, fmt.pay_as_bid_mean, color=style.AQUA, marker="o", ms=6, label="Pay-as-bid")
    ax.plot(x, fmt.uniform_strategic_mean, color=style.ORANGE, marker="o", ms=6, label="Uniform, strategic withholding")
    ax.set_xlabel("Largest seller's share of the procurement target, %")
    ax.set_ylabel("Mean price paid, $/MW-day")
    ax.set_title("(b) Mean cost as seller concentration rises")
    ax.set_ylim(320, 340)
    last = fmt.iloc[-1]
    ax.annotate(f"+{100 * (last.uniform_strategic_mean / last.uniform_competitive_mean - 1):.1f}%",
                (x.iloc[-1], last.uniform_strategic_mean), textcoords="offset points", xytext=(-8, 6),
                ha="right", fontsize=8.5, color=style.INK_2)
    ax.legend(loc="upper left", fontsize=8)
    fig.suptitle("Figure 9. Backstop auction format: cost to consumers under alternative payment rules",
                 x=0.01, ha="left", fontsize=11.5, fontweight="bold", color=style.INK)
    style.note(fig, f"Monte Carlo ({sims:,} draws): {n_units} projects of {unit_mw:.0f} MW compete for {q_units} slots; "
               f"levelized costs uniform on \\${lo:.0f}-\\${hi:.0f}/MW-day (Brattle's +/-40% Net CONE range).")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig09_backstop_formats.png")

    # ---- cost allocation and residential bills
    load_mwh = OTHER["pjm_annual_load_2025"] * 1000
    kwh = OTHER["avg_residential_consumption_2024"]
    rbp_price = fmt.loc[fmt.large_firm_units == 0, "uniform_competitive_mean"].iloc[0]
    rbp_cost = rbp_price * OTHER["rbp_target_mw"] * 365
    bra_total = 16.4e9
    bra_dc = DC.loc["2028/29", "imm_dc_attributed_cost_usd_bn"] * 1e9

    def per_month(dollars):
        return dollars / load_mwh * kwh / 1000

    alloc = pd.DataFrame([
        dict(item="2028/29 BRA charges, all", annual_cost_bn=bra_total / 1e9, residential_usd_month=per_month(bra_total)),
        dict(item="  of which attributed to data centers (IMM)", annual_cost_bn=bra_dc / 1e9, residential_usd_month=per_month(bra_dc)),
        dict(item="Backstop: shared by all load", annual_cost_bn=rbp_cost / 1e9, residential_usd_month=per_month(rbp_cost)),
        dict(item="Backstop: 50/50 hybrid", annual_cost_bn=rbp_cost / 1e9, residential_usd_month=per_month(0.5 * rbp_cost)),
        dict(item="Backstop: assigned to large loads", annual_cost_bn=rbp_cost / 1e9, residential_usd_month=0.0),
    ])
    alloc.to_csv(TAB / "fig10_bill_impacts.csv", index=False)
    RESULTS["allocation"] = alloc.to_dict(orient="records")
    RESULTS["rbp_price_assumed"] = rbp_price
    RESULTS["rbp_cost_bn_per_year"] = rbp_cost / 1e9

    # ---- forecast risk: capacity bought for forecast large load that never arrives
    term = OTHER["rbp_max_term_years"]
    risk_rows = []
    for realized in [1.0, 0.9, 0.8, 0.7, 0.6]:
        unneeded = (1 - realized) * rbp_cost            # $/yr bought for load that did not appear
        risk_rows.append(dict(
            realized_share_of_forecast=realized,
            unneeded_cost_musd_per_year=unneeded / 1e6,
            unneeded_cost_bn_over_term=unneeded * term / 1e9,
            residential_usd_month_if_shared=per_month(unneeded),
            residential_usd_month_if_assigned_with_collateral=0.0))
    risk = pd.DataFrame(risk_rows)
    risk.to_csv(TAB / "table_forecast_risk.csv", index=False)
    RESULTS["forecast_risk"] = risk.to_dict(orient="records")

    fig, ax = plt.subplots(figsize=(8, 3.6))
    y = np.arange(len(alloc))[::-1]
    colors = [style.BLUE, style.BLUE_LIGHT, style.ORANGE, style.ORANGE, style.ORANGE]
    ax.barh(y, alloc.residential_usd_month, color=colors, height=0.55, zorder=2)
    for yi, v in zip(y, alloc.residential_usd_month):
        ax.annotate(f"${v:.2f}", (v, yi), textcoords="offset points", xytext=(4, -3), fontsize=8.5, color=style.INK_2)
    ax.set_yticks(y, alloc.item.str.strip())
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("$ per month for a household using 865 kWh")
    ax.set_xlim(0, max(alloc.residential_usd_month) * 1.2)
    ax.set_title("Figure 10. Who pays: residential bill impact under each allocation rule")
    style.note(fig, "Energy-weighted average; actual allocation uses peak-load contributions and retail hedges. "
               "Backstop assumes the full 6,831 MW is bought at the simulated competitive price. Sources: IMM; EIA; author's model.")
    save(fig, "fig10_bill_impacts.png")
    return fmt, alloc, risk


def main():
    section_a()
    scale = section_c()
    section_b(scale)
    section_d(scale)
    section_e(scale)
    section_f(scale)
    def clean(o):
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (float, np.floating)):
            return None if np.isnan(o) else float(o)
        if isinstance(o, np.integer):
            return int(o)
        return o
    with open(ROOT / "outputs" / "key_results.json", "w") as f:
        json.dump(clean(RESULTS), f, indent=2, default=str)
    print(json.dumps({k: RESULTS[k] for k in ["calibrated_scale", "regimes", "rbp_price_assumed",
                                               "rbp_cost_bn_per_year"]}, indent=2, default=float))


if __name__ == "__main__":
    main()
