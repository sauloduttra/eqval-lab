"""CFA Level II -- justified multiples + harmonic mean for aggregation."""
from __future__ import annotations

import statistics

from eqval import (
    enterprise_value,
    ev_to_ebitda,
    justified_multiples,
    peg,
    simple_harmonic_mean,
    weighted_harmonic_mean,
)

# ---- Single firm justified multiples ----------------------------------
print("=" * 64)
print("  Justified multiples for one firm")
print("=" * 64)
payout = 0.40            # b = 0.60, ROE * b = g
r      = 0.10
g      = 0.06            # so ROE = g / b = 0.10
roe    = g / (1 - payout)
nm     = 0.08

m = justified_multiples(payout=payout, r=r, g=g, roe=roe, net_margin=nm)
print(f"  payout = {payout:.0%}, r = {r:.0%}, g = {g:.0%}, ROE = {roe:.4%}, NM = {nm:.0%}")
print()
print(f"  Justified leading P/E   = {m.pe_leading:.4f}")
print(f"  Justified trailing P/E  = {m.pe_trailing:.4f}     (= leading * (1+g))")
print(f"  Justified P/B           = {m.pb:.4f}")
print(f"  Justified P/S           = {m.ps:.4f}     (= NM * trailing P/E)")
print(f"  Justified Div Yield     = {m.dividend_yield:.4%}     (= r - g)")
print(f"  PEG = leading P/E / g%  = {peg(pe_ratio=m.pe_leading, growth_pct_points=g*100):.4f}")

# ---- Enterprise Value -------------------------------------------------
print()
print("=" * 64)
print("  Enterprise value and EV/EBITDA")
print("=" * 64)
mv_eq, mv_d, cash, ebitda = 1000, 400, 50, 150
print(f"  MV equity   = ${mv_eq}     MV debt  = ${mv_d}     cash = ${cash}")
print(f"  EV          = ${enterprise_value(mv_eq, mv_d, cash):.0f}")
print(f"  EBITDA      = ${ebitda}")
print(f"  EV/EBITDA   = {ev_to_ebitda(mv_eq, mv_d, ebitda, cash):.4f}")

# ---- Harmonic mean of P/E across a portfolio --------------------------
print()
print("=" * 64)
print("  Aggregating P/E across a portfolio of 3 stocks")
print("=" * 64)
pes = [10.0, 25.0, 40.0]
weights_eq = [1/3, 1/3, 1/3]
weights_w  = [0.50, 0.30, 0.20]       # market-cap weighted

print(f"  Individual P/Es           : {pes}")
print(f"  Arithmetic mean           : {statistics.fmean(pes):.4f}     <- WRONG aggregator")
print(f"  Geometric mean            : {statistics.geometric_mean(pes):.4f}")
print(f"  Simple harmonic mean      : {simple_harmonic_mean(pes):.4f}     <- correct (equal weight)")
print(f"  Weighted harmonic mean    : {weighted_harmonic_mean(pes, weights_w):.4f}     <- correct (cap-weighted)")
print()
print("  The harmonic mean is the right aggregator because P/E is a ratio")
print("  where earnings (the denominator) is what we ultimately care about.")
