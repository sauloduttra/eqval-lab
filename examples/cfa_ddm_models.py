"""CFA Level II -- compare 4 DDM variants on the same firm.

A growth company with recent dividend $2.00, required return 10%.
Three growth scenarios baked into the same numbers:

  * high near-term growth (15%) for 5 years
  * transition over 5 more years
  * mature steady-state at 4%

GGM uses just the mature 4%.  Two-stage uses high then mature.
Three-stage adds the linear transition.  H-Model approximates the
linear-decay path in closed form.

The four valuations should be ordered:

  GGM (lowest, ignores high-growth phase)
   < two-stage     (captures explicit 5y of 15%)
   < three-stage   (also captures the slowing transition)
                    (H-Model approximates three-stage)
"""
from __future__ import annotations

from eqval import ggm_from_d0, h_model, three_stage_ddm, two_stage_ddm

d0   = 2.00
r    = 0.10
g_hi = 0.15
g_lo = 0.04

print("=" * 70)
print("  Same firm, four DDM models")
print("=" * 70)
print(f"  D_0 = ${d0:.2f},  r = {r:.0%},  g_short = {g_hi:.0%},  g_long = {g_lo:.0%}")
print()

v_ggm   = ggm_from_d0(d0, r, g_lo)
v_two   = two_stage_ddm(d0=d0, r=r, g_short=g_hi, n_short=5, g_long=g_lo)
v_three = three_stage_ddm(d0=d0, r=r, g_high=g_hi, n_high=5,
                          n_transition=5, g_long=g_lo)
v_h     = h_model(d0=d0, r=r, g_short=g_hi, g_long=g_lo, h_half_life=5)

print(f"  GGM (only g_long)              : ${v_ggm:>8.4f}")
print(f"  Two-stage  (5y g_hi -> g_lo)   : ${v_two:>8.4f}")
print(f"  Three-stage (5y hi + 5y decay) : ${v_three:>8.4f}")
print(f"  H-Model  (H = 5 yrs half-life) : ${v_h:>8.4f}")
print()
print("Reading the table:")
print("  - GGM lowest because it discards the explicit high-growth phase")
print("  - Two-stage captures the 5 years at 15% growth -> larger valuation")
print("  - Three-stage adds the 5-year transition -> a bit larger still")
print("  - H-Model is a closed-form approximation to three-stage")
print()
print("If g_short == g_long, the H-Model collapses to GGM exactly:")
v_h_equal = h_model(d0=d0, r=r, g_short=g_lo, g_long=g_lo, h_half_life=5)
print(f"  H-Model (g_short = g_long = 4%) : ${v_h_equal:>8.4f}")
print(f"  GGM                              : ${v_ggm:>8.4f}    <- identical")
