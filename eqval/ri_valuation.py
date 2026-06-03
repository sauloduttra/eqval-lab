"""Residual Income (RI) valuation.

The Residual Income model values equity as the CURRENT book value plus
the present value of all future "excess earnings" -- earnings ABOVE
the required return on equity:

    V_0  =  B_0  +  sum_{t=1..inf}  RI_t / (1 + r)^t

    where  RI_t  =  E_t  -  r * B_{t-1}    (the period's economic profit)

This is the same `residual_income` concept as in `corpfin-lab` but
arranged as a VALUATION model rather than a single-period performance
metric.  Two key advantages over DCF/DDM:

  * Most of the value typically lives in the book value (the "known"
    part), so the model is less sensitive to terminal-value assumptions
    than DDM is.
  * Works even when the firm pays no dividend or has negative FCF.

Closed-form **single-stage** result: if ROE and the retention ratio are
constant forever, the implied price-to-book is

    P/B  =  (ROE - g) / (r - g)             where  g = (1 - payout) * ROE

so the valuation simplifies to

    V_0  =  B_0 * (ROE - g) / (r - g)

When ROE = r, this gives P/B = 1 -- the firm earns exactly its cost
of equity and the market value equals book value.  Tests verify this.

Two-stage / multi-stage RI: explicit RI for n years plus a continuing
RI ("terminal RI") that decays at persistence factor omega (in [0, 1)).
omega = 0 means RI vanishes after the explicit period; omega close to 1
means the residual income persists.

    Continuing Value at year n  =  RI_{n+1} / (1 + r - omega)
"""
from __future__ import annotations

from typing import Sequence


# ---------------------------------------------------------------------------
#  Per-period residual income
# ---------------------------------------------------------------------------

def residual_income(earnings: float, cost_of_equity: float,
                    beginning_book: float) -> float:
    """RI_t = E_t - r * B_{t-1}.  Earnings ABOVE the equity charge."""
    return earnings - cost_of_equity * beginning_book


# ---------------------------------------------------------------------------
#  Discrete RI valuation (finite explicit period + terminal)
# ---------------------------------------------------------------------------

def ri_valuation(b0: float, earnings: Sequence[float],
                 book_values: Sequence[float],
                 cost_of_equity: float,
                 continuing_ri: float = 0.0,
                 persistence: float = 0.0) -> float:
    """V_0 = B_0 + sum_{t=1..n} RI_t / (1+r)^t  +  CV_n / (1+r)^n

    Inputs:
      b0              : current book value of equity (= B_0)
      earnings        : [E_1, E_2, ..., E_n] -- forecast earnings
      book_values     : [B_1, B_2, ..., B_n] -- forecast end-of-period book
      cost_of_equity  : r_e
      continuing_ri   : RI_{n+1} used to compute the continuing value
      persistence     : omega in [0, 1) -- how slowly RI decays beyond n.
                        omega=0 means RI dies after period n (continuing
                        value is just RI_{n+1} / (1+r)).
                        omega->1 means RI persists like a perpetuity.

    Note: pass `book_values[t]` = B_t at END of year t.  RI_t uses the
    book at the START of t which is book_values[t-1] (or b0 for t=1).
    """
    if cost_of_equity <= persistence:
        # otherwise continuing value blows up
        if continuing_ri != 0:
            raise ValueError("need r > persistence for continuing-value formula")
    if len(earnings) != len(book_values):
        raise ValueError("earnings and book_values must have the same length")

    n = len(earnings)
    pv = b0
    prev_book = b0
    for t, e_t in enumerate(earnings, start=1):
        ri_t = residual_income(e_t, cost_of_equity, prev_book)
        pv += ri_t / (1.0 + cost_of_equity) ** t
        prev_book = book_values[t - 1]

    # Continuing value at end of explicit period
    if continuing_ri:
        cv = continuing_ri / (1.0 + cost_of_equity - persistence)
        pv += cv / (1.0 + cost_of_equity) ** n

    return pv


# ---------------------------------------------------------------------------
#  Single-stage closed form: P/B = (ROE - g) / (r - g)
# ---------------------------------------------------------------------------

def justified_pb_ri(roe: float, cost_of_equity: float, growth: float) -> float:
    """P/B = (ROE - g) / (r - g).  Standard CFA L2 closed form.

    Identity: ROE = r -> P/B = 1 (firm earns exactly its required return
    and trades at book).
    """
    if cost_of_equity <= growth:
        raise ValueError(f"need r > g; got r={cost_of_equity}, g={growth}")
    return (roe - growth) / (cost_of_equity - growth)


def ri_value_single_stage(b0: float, roe: float, cost_of_equity: float,
                          growth: float) -> float:
    """V_0 = B_0 * (ROE - g) / (r - g).  Single-stage RI valuation."""
    return b0 * justified_pb_ri(roe, cost_of_equity, growth)
