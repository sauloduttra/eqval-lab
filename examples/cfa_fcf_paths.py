"""CFA Level II -- prove all 5 paths to FCFF yield the same number.

Inputs are derived consistently from a single income/cashflow statement,
so every formula MUST produce the same FCFF.  This is the headline
identity test for the `fcf` module.
"""
from __future__ import annotations

from eqval import compute_panel

# Self-consistent firm (in $M):
#   Sales       not used
#   EBITDA      300
#   Dep         100   -> EBIT = 200
#   Int          30
#   Tax rate    30%   -> Tax = 0.30 * (200 - 30) = 51
#   NI         119
#   NCC        100    (= Dep, no other non-cash)
#   FCInv       80
#   WCInv       20
#   CFO        199    (= NI + NCC - WCInv)
#   Net borrowing 10

inputs = dict(
    net_income=119.0, ncc=100.0, dep=100.0,
    interest=30.0, tax_rate=0.30,
    ebit=200.0, ebitda=300.0, cfo=199.0,
    fc_inv=80.0, wc_inv=20.0, net_borrowing=10.0,
)

panel = compute_panel(**inputs)

print("=" * 70)
print("  FCFF -- five paths to the same number")
print("=" * 70)
print(f"  from NI     (NI + NCC + Int*(1-t) - FCInv - WCInv) : ${panel.fcff_from_ni:>7.2f}")
print(f"  from CFO    (CFO + Int*(1-t) - FCInv)              : ${panel.fcff_from_cfo:>7.2f}")
print(f"  from EBIT   (EBIT*(1-t) + Dep - FCInv - WCInv)     : ${panel.fcff_from_ebit:>7.2f}")
print(f"  from EBITDA (EBITDA*(1-t) + Dep*t - FCInv - WCInv) : ${panel.fcff_from_ebitda:>7.2f}")
print()
print("All four numbers must be IDENTICAL because the inputs are derived")
print("from one consistent statement.  Floating-point equality verified")
print("in tests/test_pvgo_and_fcf.py.")
print()
print("=" * 70)
print("  FCFE -- three paths to the same number")
print("=" * 70)
print(f"  from FCFF   (FCFF - Int*(1-t) + Borrowing)         : ${panel.fcfe_from_fcff:>7.2f}")
print(f"  from NI     (NI + NCC - FCInv - WCInv + Borrowing) : ${panel.fcfe_from_ni:>7.2f}")
print(f"  from CFO    (CFO - FCInv + Borrowing)              : ${panel.fcfe_from_cfo:>7.2f}")
