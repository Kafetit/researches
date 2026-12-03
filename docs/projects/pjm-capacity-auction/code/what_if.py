"""
What-if tool: re-run the 2028/29 auction under your own assumptions.

Examples (run from the project root):
    python src/what_if.py                          # actual 2028/29 auction
    python src/what_if.py --dc-gw 0                # no data-center growth above embedded load
    python src/what_if.py --dc-gw 25 --no-collar   # 25 GW of data centers, no price cap/floor
    python src/what_if.py --new-supply-gw 5        # 5 GW of new supply offered at $0
    python src/what_if.py --offer-scale 1.2        # suppliers offer 20% higher than the calibrated stack
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import ROOT, OfferStack, clear, load_parameters, stack_2028, vrr_for_year  # noqa: E402

ACTUAL_DC_MW = 16436  # data-center load above embedded levels in the 2028/29 forecast (IMM)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dc-gw", type=float, default=ACTUAL_DC_MW / 1000,
                    help="Data-center load in the forecast above embedded levels, GW (actual: 16.4)")
    ap.add_argument("--no-collar", action="store_true", help="Remove the $325 cap and $175 floor")
    ap.add_argument("--new-supply-gw", type=float, default=0.0, help="Extra supply offered at $0, GW UCAP")
    ap.add_argument("--offer-scale", type=float, default=None,
                    help="Multiply assumed offer prices (default: calibrated value from outputs/key_results.json)")
    a = ap.parse_args()

    scale = a.offer_scale
    if scale is None:
        kr = ROOT / "outputs" / "key_results.json"
        scale = json.load(open(kr))["calibrated_scale"] if kr.exists() else 1.0

    p = load_parameters().loc["2028/29"]
    rr = p.reliability_requirement_mw + (a.dc_gw * 1000 - ACTUAL_DC_MW) * p.forecast_pool_requirement
    st = stack_2028(scale)
    if a.new_supply_gw > 0:
        st = OfferStack(np.append(st.price, 0.0), np.append(st.mw, a.new_supply_gw * 1000))
    res = clear(st, vrr_for_year("2028/29", not a.no_collar).with_rr(rr), p.frr_mw)

    print(f"Offer-price scale:        {scale:.3f}")
    print(f"Data-center load:         {a.dc_gw:.1f} GW above embedded levels")
    print(f"Reliability requirement:  {rr:,.0f} MW UCAP")
    print(f"Collar:                   {'off' if a.no_collar else 'on ($175 floor, $325 cap)'}")
    print(f"Clearing price:           ${res.price:,.2f} /MW-day")
    print(f"Cleared in auction:       {res.rpm_cleared:,.0f} MW  (+ {p.frr_mw:,.0f} MW FRR)")
    print(f"Share of requirement:     {100 * res.pct_of_rr:.1f}%")
    print(f"Shortfall:                {res.shortfall:,.0f} MW")
    print(f"Annual auction charges:   ${res.annual_cost_bn:,.2f} billion")


if __name__ == "__main__":
    main()
