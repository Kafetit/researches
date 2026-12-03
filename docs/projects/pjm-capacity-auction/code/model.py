"""
Core model: a stylized, RTO-level version of PJM's Base Residual Auction (BRA).

Three building blocks:
  1. The demand side - PJM's Variable Resource Requirement (VRR) curve, a
     piecewise-linear, downward-sloping demand curve defined in $/MW-day (UCAP)
     against quantity expressed as a share of the Reliability Requirement (RR).
     An optional price collar (cap and floor) can be applied, as FERC approved
     for the 2026/27 through 2028/29 auctions.
  2. The supply side - a stack of sell offers. PJM does not publish individual
     offers, so we build a stylized stack from the published offered quantity by
     resource type and assumed offer-price bands (see data/supply_mix_2028_29.csv).
  3. A uniform-price clearing rule - every cleared MW is paid one price, set where
     supply meets demand.

All quantities are in MW of unforced capacity (UCAP). Prices are $/MW-day UCAP.
The model works at the RTO level and ignores locational constraints (in the
auctions we study, no LDA price-separated in the capped results).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# MW that is offered but cannot clear at any price on the curve in 2028/29
# (largely unmatched winter-only seasonal offers). PJM's no-cap simulation
# cleared 138,394.6 of 139,594.6 MW offered, leaving 1,200 MW uncleared.
NON_CLEARING_2028 = 139594.6 - 138394.6          # = 1,200 MW
# MW offered between the $325 cap and the $554.72 uncapped price in 2028/29
BETWEEN_CAP_AND_UNCAPPED_2028 = 138394.6 - 138317.8  # = 76.8 MW


# ----------------------------------------------------------------------------
# Demand: the VRR curve
# ----------------------------------------------------------------------------
@dataclass
class VRRCurve:
    """Piecewise-linear VRR curve plus an optional price collar."""
    rr: float                      # Reliability Requirement, MW UCAP (RTO, incl. FRR)
    p1_pct: float                  # quantity of point 1 as share of RR (e.g. 0.99)
    p1_price: float                # price at point 1 (the curve's cap)
    p2_pct: float
    p2_price: float
    p3_pct: float                  # "foot" of the curve; no demand beyond this
    p3_price: float = 0.0
    cap: float | None = None       # collar cap (None = no collar)
    floor: float | None = None     # collar floor

    def price(self, q_total) -> np.ndarray:
        """VRR price at total committed capacity q_total (RPM + FRR), MW.

        Returns np.nan where q exceeds the foot of the curve (no demand there).
        """
        x = np.asarray(q_total, dtype=float) / self.rr
        xs = [self.p1_pct, self.p2_pct, self.p3_pct]
        ys = [self.p1_price, self.p2_price, self.p3_price]
        p = np.interp(x, xs, ys)                 # flat at p1_price to the left
        if self.cap is not None:
            p = np.minimum(p, self.cap)
        if self.floor is not None:
            p = np.maximum(p, self.floor)
        p = np.where(x > self.p3_pct + 1e-12, np.nan, p)
        return p

    def with_rr(self, rr: float) -> "VRRCurve":
        return VRRCurve(rr, self.p1_pct, self.p1_price, self.p2_pct, self.p2_price,
                        self.p3_pct, self.p3_price, self.cap, self.floor)

    def uncapped(self) -> "VRRCurve":
        return VRRCurve(self.rr, self.p1_pct, self.p1_price, self.p2_pct,
                        self.p2_price, self.p3_pct, self.p3_price, None, None)


def load_parameters() -> pd.DataFrame:
    return pd.read_csv(DATA / "planning_parameters.csv").set_index("delivery_year")


def vrr_for_year(year: str, collar: bool = True, params: pd.DataFrame | None = None) -> VRRCurve:
    p = (params if params is not None else load_parameters()).loc[year]
    return VRRCurve(
        rr=p.reliability_requirement_mw,
        p1_pct=p.vrr_p1_pct_rr, p1_price=p.vrr_p1_price,
        p2_pct=p.vrr_p2_pct_rr, p2_price=p.vrr_p2_price,
        p3_pct=p.vrr_p3_pct_rr, p3_price=p.vrr_p3_price,
        cap=p.collar_cap if collar else None,
        floor=p.collar_floor if collar else None,
    )


# ----------------------------------------------------------------------------
# Supply: a stylized offer stack
# ----------------------------------------------------------------------------
@dataclass
class OfferStack:
    """Sorted sell offers. Each row is a block of MW offered at one price.

    `owner` lets the market-power analysis assign blocks to suppliers.
    """
    price: np.ndarray
    mw: np.ndarray
    owner: np.ndarray = field(default=None)

    def __post_init__(self):
        order = np.argsort(self.price, kind="stable")
        self.price = np.asarray(self.price, float)[order]
        self.mw = np.asarray(self.mw, float)[order]
        if self.owner is None:
            self.owner = np.zeros(len(self.price), dtype=int)
        else:
            self.owner = np.asarray(self.owner)[order]

    @property
    def total(self) -> float:
        return float(self.mw.sum())

    def remove(self, mask: np.ndarray) -> "OfferStack":
        keep = ~mask
        return OfferStack(self.price[keep], self.mw[keep], self.owner[keep])


def build_stack(total_clearable_mw: float,
                price_scale: float = 1.0,
                steps_per_type: int = 40,
                extra_blocks: list[tuple[float, float]] | None = None) -> OfferStack:
    """Build an offer stack whose clearable quantity equals `total_clearable_mw`.

    The resource mix comes from PJM's 2028/29 offered UCAP by type (RPM + FRR);
    it is rescaled to the requested total. Within each type, offers are spread
    evenly between the assumed low and high prices (multiplied by
    `price_scale`, the single calibration parameter).

    extra_blocks: list of (price, MW) blocks appended as-is (e.g. the small
    quantity offered above the cap, or non-clearing seasonal offers).
    """
    mix = pd.read_csv(DATA / "supply_mix_2028_29.csv")
    share = mix.offered_ucap_mw_rpm_plus_frr / mix.offered_ucap_mw_rpm_plus_frr.sum()
    prices, mws = [], []
    for s, lo, hi in zip(share, mix.assumed_offer_low_usd_mw_day, mix.assumed_offer_high_usd_mw_day):
        mw_type = s * total_clearable_mw
        # midpoints of equal-MW slices across [lo, hi]
        grid = lo + (hi - lo) * (np.arange(steps_per_type) + 0.5) / steps_per_type
        prices.append(grid * price_scale)
        mws.append(np.full(steps_per_type, mw_type / steps_per_type))
    for p, q in (extra_blocks or []):
        prices.append(np.array([p]))
        mws.append(np.array([q]))
    return OfferStack(np.concatenate(prices), np.concatenate(mws))


def stack_2028(price_scale: float = 1.0) -> OfferStack:
    """Offer stack for the 2028/29 RTO auction, consistent with PJM's report:
    138,317.8 MW clear below the $325 cap, 76.8 MW sit between the cap and the
    $554.72 uncapped price, and 1,200 MW do not clear at any price on the curve.
    """
    p = load_parameters().loc["2028/29"]
    clearable_below_cap = p.rpm_cleared_mw
    return build_stack(
        clearable_below_cap, price_scale,
        extra_blocks=[(440.0, BETWEEN_CAP_AND_UNCAPPED_2028), (np.inf, NON_CLEARING_2028)],
    )


def stack_for_year(year: str, price_scale: float = 1.0) -> OfferStack:
    """Offer stack for any modeled year. For years other than 2028/29 we keep the
    2028/29 shape and set the clearable quantity to that year's cleared MW; the
    remainder of offered MW is treated as non-clearing. This keeps the back-test
    focused on the demand-curve mechanics, which drive price in these auctions."""
    if year == "2028/29":
        return stack_2028(price_scale)
    p = load_parameters().loc[year]
    non_clearing = max(p.rpm_offered_mw - p.rpm_cleared_mw, 0.0)
    return build_stack(p.rpm_cleared_mw, price_scale, extra_blocks=[(np.inf, non_clearing)])


# ----------------------------------------------------------------------------
# Clearing
# ----------------------------------------------------------------------------
@dataclass
class ClearingResult:
    price: float          # $/MW-day UCAP
    rpm_cleared: float    # MW UCAP cleared in the auction (excl. FRR)
    total_committed: float  # RPM + FRR
    rr: float
    shortfall: float      # max(RR - total_committed, 0)

    @property
    def annual_cost_bn(self) -> float:
        """Cleared MW x price x 365 days, $ billion (PJM's headline metric)."""
        return self.price * self.rpm_cleared * 365 / 1e9

    @property
    def pct_of_rr(self) -> float:
        return self.total_committed / self.rr


def _demand(vrr: VRRCurve, q_total: float) -> float:
    """Demand price at q_total; -inf beyond the foot (no demand there)."""
    p = float(vrr.price(q_total))
    return -np.inf if np.isnan(p) else p


def clear(stack: OfferStack, vrr: VRRCurve, frr_mw: float) -> ClearingResult:
    """Uniform-price clearing of an offer stack against a VRR curve.

    Walk up the offer stack. An offer block clears while its price is at or
    below the demand-curve price. Three cases end the walk:
      * the next block is priced above the demand curve at the current
        quantity -> the demand curve sets the price (supply is "vertical");
      * a block is partly needed -> it clears up to the point where the demand
        curve falls to its price, and that offer sets the price;
      * every block clears -> the demand curve at total supply sets the price.
    Quantity can never exceed the foot of the curve. With a collar, the price
    is bounded by the cap and the floor (built into the VRR curve).
    """
    foot_rpm = vrr.p3_pct * vrr.rr - frr_mw          # max RPM quantity with demand
    q = 0.0
    price = None
    for p_k, mw_k in zip(stack.price, stack.mw):
        if q >= foot_rpm - 1e-9:
            break
        if p_k > _demand(vrr, q + frr_mw):           # demand-set price
            break
        q_end = min(q + mw_k, foot_rpm)
        if p_k <= _demand(vrr, q_end + frr_mw):      # whole block clears
            q = q_end
            continue
        # partial block: largest x in [q, q_end] with demand(x) >= p_k (bisection)
        lo, hi = q, q_end
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if _demand(vrr, mid + frr_mw) >= p_k:
                lo = mid
            else:
                hi = mid
        q = lo
        price = p_k
        break
    if price is None:
        d = vrr.price(min(q + frr_mw, vrr.p3_pct * vrr.rr))
        price = float(d)
    if vrr.floor is not None:
        price = max(price, vrr.floor)
    if vrr.cap is not None:
        price = min(price, vrr.cap)
    total = q + frr_mw
    return ClearingResult(price=price, rpm_cleared=q, total_committed=total,
                          rr=vrr.rr, shortfall=max(vrr.rr - total, 0.0))
