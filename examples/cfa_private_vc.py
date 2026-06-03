"""CFA Level II -- private-company valuation: VC method + DLOC/DLOM
+ pre-money/post-money + Capitalized Cash Flow Method."""
from __future__ import annotations

from eqval import (
    apply_private_discounts,
    capitalized_cash_flow,
    excess_earnings_method,
    post_money,
    stacked_discount,
    vc_method,
)

# ---- VC method --------------------------------------------------------
print("=" * 70)
print("  Venture Capital Method")
print("=" * 70)
res = vc_method(investment=5.0, exit_earnings=4.0,
                exit_multiple=15.0, target_irr=0.40,
                years_to_exit=5)
print(f"  Investment              : $5.0M")
print(f"  Expected exit earnings  : $4.0M in 5 years")
print(f"  Exit multiple           : 15x")
print(f"  Target IRR              : 40%")
print()
print(f"  Exit value              : ${res.exit_value:.2f}M")
print(f"  Post-money today        : ${res.post_money_value_today:.4f}M")
print(f"  Pre-money today         : ${res.pre_money_value_today:.4f}M")
print(f"  Required VC ownership   : {res.required_ownership_pct:.2%}")
print(f"  Founders' ownership     : {res.founders_ownership_pct:.2%}")

# ---- pre-money / post-money sanity ------------------------------------
print()
print("=" * 70)
print("  Pre/post-money identity:  post = pre + investment")
print("=" * 70)
pre = 8.0
inv = 2.0
print(f"  pre-money  = ${pre}M")
print(f"  investment = ${inv}M")
print(f"  post-money = ${post_money(pre, inv)}M     (= pre + investment)")

# ---- DLOC + DLOM stacking ---------------------------------------------
print()
print("=" * 70)
print("  DLOC + DLOM -- stacked, NOT additive")
print("=" * 70)
dloc, dlom = 0.20, 0.25
total = stacked_discount(dloc=dloc, dlom=dlom)
v = 100.0
print(f"  DLOC = {dloc:.0%},  DLOM = {dlom:.0%}")
print(f"  Naive add        : {dloc + dlom:.0%}     <- WRONG")
print(f"  Stacked correctly: {total:.0%}     (= 1 - (1-DLOC)(1-DLOM))")
print(f"  Value of $100 stake after both discounts: ${apply_private_discounts(v, dloc, dlom):.2f}")

# ---- CCM --------------------------------------------------------------
print()
print("=" * 70)
print("  Capitalized Cash Flow Method (single-stage perpetuity)")
print("=" * 70)
cf, r, g = 100.0, 0.12, 0.04
print(f"  CF_1 = ${cf:.0f},  r = {r:.0%},  g = {g:.0%}")
print(f"  V = CF_1 / (r - g) = ${capitalized_cash_flow(cf_next=cf, r=r, g=g):.2f}")

# ---- Excess Earnings Method -------------------------------------------
print()
print("=" * 70)
print("  Excess Earnings Method (tangible + intangible)")
print("=" * 70)
e = excess_earnings_method(
    total_earnings=120.0, tangible_asset_value=500.0,
    required_return_tangible=0.10, required_return_intangible=0.20,
    intangible_growth=0.0,
)
print(f"  Total earnings              : ${e.tangible_value * 0.10 + e.excess_earnings:.0f}   (=120)")
print(f"  Tangible asset value        : ${e.tangible_value:.0f}")
print(f"  Required return on tangible : 10%")
print(f"  Excess earnings             : ${e.excess_earnings:.0f}   (= 120 - 10%*500)")
print(f"  Required return on intang.  : 20%   (higher: intangibles riskier)")
print(f"  Intangible value            : ${e.intangible_value:.0f}   (= 70 / 0.20)")
print(f"  TOTAL FIRM VALUE            : ${e.total_value:.0f}   (= 500 + 350)")
