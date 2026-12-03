"""Sanity checks for the auction model. Run from the project root:  python -m pytest -q"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from model import OfferStack, VRRCurve, clear, load_parameters, stack_for_year, vrr_for_year  # noqa: E402

P = load_parameters()


@pytest.mark.parametrize("year", list(P.index))
def test_capped_auction_reproduces_actual_price(year):
    """With the collar, every modeled auction cleared at the cap; the model must match."""
    r = clear(stack_for_year(year), vrr_for_year(year, True), P.loc[year].frr_mw)
    assert r.price == pytest.approx(P.loc[year].actual_price, abs=0.01)


def test_2028_shortfall_and_charges():
    r = clear(stack_for_year("2028/29"), vrr_for_year("2028/29", True), P.loc["2028/29"].frr_mw)
    assert r.shortfall == pytest.approx(6831.3, abs=5)          # PJM: 6,831.3 MW
    assert r.annual_cost_bn == pytest.approx(16.4, abs=0.05)    # PJM: $16.4 billion


@pytest.mark.parametrize("year", list(P.index))
def test_uncapped_price_within_3pct_of_pjm(year):
    r = clear(stack_for_year(year), vrr_for_year(year, False), P.loc[year].frr_mw)
    assert r.price == pytest.approx(P.loc[year].pjm_uncapped_price, rel=0.03)


def test_vrr_curve_shape():
    v = VRRCurve(rr=100.0, p1_pct=0.99, p1_price=500, p2_pct=1.015, p2_price=250, p3_pct=1.06)
    assert v.price(90) == pytest.approx(500)            # flat left of point 1
    assert v.price(101.5) == pytest.approx(250)         # kink
    assert np.isnan(v.price(107))                       # no demand past the foot
    capped = VRRCurve(100.0, 0.99, 500, 1.015, 250, 1.06, cap=325, floor=175)
    assert capped.price(90) == pytest.approx(325)
    assert capped.price(105.9) == pytest.approx(175)


def test_more_demand_never_lowers_price():
    st = stack_for_year("2028/29")
    base = vrr_for_year("2028/29", False)
    prices = [clear(st, base.with_rr(rr), P.loc["2028/29"].frr_mw).price
              for rr in np.linspace(135_000, 160_000, 11)]
    assert all(b >= a - 1e-9 for a, b in zip(prices, prices[1:]))


def test_offer_sets_price_when_step_crosses_curve():
    """A horizontal supply step crossing the demand curve sets the price."""
    v = VRRCurve(rr=100.0, p1_pct=0.99, p1_price=500, p2_pct=1.015, p2_price=250, p3_pct=1.06)
    st = OfferStack(np.array([0.0, 300.0]), np.array([95.0, 20.0]))
    r = clear(st, v, frr_mw=0.0)
    assert r.price == pytest.approx(300.0)
    assert 99.0 < r.rpm_cleared < 101.5
