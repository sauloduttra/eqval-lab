"""PVGO: Present Value of Growth Opportunities.

A stock's current price has two components:

  * The value of its EARNINGS POWER if it paid out everything as
    dividends and grew at zero -- the "no-growth value":

        E_1 / r       (a perpetuity at the required return r)

  * The PV of any **net positive-NPV reinvestment** it can make with
    retained earnings -- the present value of growth opportunities:

        PVGO = P_0 - E_1 / r

  =>  P_0  =  E_1 / r  +  PVGO

The decomposition tells you what fraction of the share price the market
is paying for "company is good at generating cash today" vs. "company
will grow profitable investments."  A mature utility may have PVGO
near zero; a fast-growing software firm may have PVGO be 80%+ of P_0.

Algebraic identity that the tests verify:

    If the firm reinvests at ROE == r (so each reinvested dollar has
    NPV exactly 0), then PVGO = 0 even when reported growth g > 0 --
    growth is not the same as VALUE creation.

The PVGO function takes the current price (the market's verdict) and
forward earnings; the consistency function recomputes P_0 from
fundamentals and PVGO to verify the round-trip.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PVGOResult:
    no_growth_value:  float        # E_1 / r
    pvgo:             float        # P_0 - E_1 / r
    pvgo_fraction:    float        # PVGO / P_0


def pvgo(price: float, forward_eps: float, required_return: float) -> PVGOResult:
    """Decompose `price` into a no-growth perpetuity + PVGO."""
    if required_return <= 0:
        raise ValueError("required_return must be positive")
    if price <= 0:
        raise ValueError("price must be positive")
    ng = forward_eps / required_return
    g  = price - ng
    return PVGOResult(no_growth_value=ng, pvgo=g, pvgo_fraction=g / price)


def value_with_pvgo(no_growth_value: float, pvgo_value: float) -> float:
    """P_0 = E_1/r + PVGO.  Round-trip helper."""
    return no_growth_value + pvgo_value


# ---------------------------------------------------------------------------
#  PVGO inferred from fundamentals (ROE, retention, growth, required return)
# ---------------------------------------------------------------------------

def pvgo_from_fundamentals(e1: float, r: float, roe: float, b: float) -> float:
    """Closed-form PVGO when the firm reinvests fraction b of earnings
    at return ROE forever:

        P_0   =  E_1 * (1 - b) / (r - b * ROE)             (Gordon on dividends)
        g     =  b * ROE
        PVGO  =  P_0 - E_1 / r

    With ROE = r, every retained dollar earns exactly the cost of
    capital -> NPV per dollar reinvested is 0 -> PVGO is 0 even though
    g = b * r > 0.  The identity is checked in the test suite.
    """
    g = b * roe
    if r <= g:
        raise ValueError(f"need r > g = b*ROE; got r={r}, g={g}")
    p0 = e1 * (1.0 - b) / (r - g)
    return p0 - e1 / r
