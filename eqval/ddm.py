"""Dividend Discount Models: Gordon, multi-stage, H-model.

A *Dividend Discount Model* values a stock as the present value of all
future dividends it will pay:

    V_0 = sum_{t=1..inf}  D_t / (1 + r)^t

The full perpetual sum is intractable without structure on D_t.  The
CFA-standard structures, from simplest to richest:

  1. **Gordon Growth Model** (GGM, Gordon 1962)
        Assume D grows at constant rate g forever:

            V_0 = D_1 / (r - g)        where D_1 = D_0 * (1 + g)

        Requires r > g.  Famous closed form.  Underestimates value if
        early growth is much higher than the perpetual g.

  2. **Two-stage growth**
        High-growth period of length n at rate g_S, then perpetual
        growth at g_L:

            V_0 = sum_{t=1..n}  D_0 * (1+g_S)^t / (1+r)^t
                +   [D_n+1 / (r - g_L)] / (1+r)^n

  3. **Three-stage growth**
        Three explicit periods (high, transition with linearly decaying
        g, mature) discounted period-by-period.  Generalises naturally
        if you have a forecast vector.

  4. **H-Model** (Fuller-Hsia 1984)
        Closed-form approximation where the growth rate decays linearly
        from g_S to g_L over a HALF-life of H years (so total decay
        period is 2H):

            V_0  =  [ D_0 * (1 + g_L) ] / (r - g_L)        <- GGM at long-run g
                 +  [ D_0 * H * (g_S - g_L) ] / (r - g_L)  <- linear-decay bonus

     Property the tests verify: when g_S = g_L, the H-model collapses
     to GGM exactly.

This module also exposes a generic `discrete_ddm` that takes an
arbitrary dividend forecast vector + terminal value -- useful when
the structure doesn't fit a closed form.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


# ---------------------------------------------------------------------------
#  Gordon Growth Model
# ---------------------------------------------------------------------------

def ggm(d1: float, r: float, g: float) -> float:
    """V_0 = D_1 / (r - g).  Requires r > g."""
    if r <= g:
        raise ValueError(f"GGM requires r > g; got r={r}, g={g}")
    return d1 / (r - g)


def ggm_from_d0(d0: float, r: float, g: float) -> float:
    """GGM where you have the most recent dividend D_0 instead of D_1."""
    return ggm(d1=d0 * (1.0 + g), r=r, g=g)


# ---------------------------------------------------------------------------
#  Generic discrete DDM with terminal value
# ---------------------------------------------------------------------------

def discrete_ddm(dividends: Sequence[float], r: float,
                 terminal_value: float = 0.0) -> float:
    """V_0 = sum_{t=1..N} D_t / (1+r)^t  +  TV_N / (1+r)^N.

    `dividends` is the sequence [D_1, D_2, ..., D_N].  `terminal_value`
    is the value of the stock at the END of period N (typically a GGM
    on the long-run growth phase).
    """
    if r <= -1.0:
        raise ValueError("discount rate must exceed -100%")
    n = len(dividends)
    pv = sum(d / (1.0 + r) ** (t + 1) for t, d in enumerate(dividends))
    pv += terminal_value / (1.0 + r) ** n
    return pv


# ---------------------------------------------------------------------------
#  Two-stage DDM
# ---------------------------------------------------------------------------

def two_stage_ddm(d0: float, r: float,
                  g_short: float, n_short: int,
                  g_long: float) -> float:
    """Two-stage: g_short for n_short years, then g_long forever.

    Internally builds the explicit forecast and a terminal GGM at year n_short.
    """
    if r <= g_long:
        raise ValueError(f"need r > g_long; got r={r}, g_long={g_long}")
    if n_short < 0:
        raise ValueError("n_short must be >= 0")

    # Build the explicit dividend forecast for years 1..n_short
    dividends = []
    d_t = d0
    for _ in range(n_short):
        d_t *= (1.0 + g_short)
        dividends.append(d_t)

    # Terminal value at end of stage 1: GGM on D_{n+1} = D_n * (1 + g_long)
    d_n_plus_1 = (dividends[-1] if dividends else d0) * (1.0 + g_long)
    tv = ggm(d1=d_n_plus_1, r=r, g=g_long)

    return discrete_ddm(dividends=dividends, r=r, terminal_value=tv)


# ---------------------------------------------------------------------------
#  Three-stage DDM
# ---------------------------------------------------------------------------

def three_stage_ddm(d0: float, r: float,
                    g_high: float, n_high: int,
                    n_transition: int,
                    g_long: float) -> float:
    """Three-stage: g_high for n_high years, then linear decay over
    n_transition years from g_high to g_long, then g_long forever.

    The transition phase uses LINEAR decay of g_t (a discrete version
    of what the H-model approximates in closed form).
    """
    if r <= g_long:
        raise ValueError("need r > g_long")
    if n_high < 0 or n_transition < 1:
        raise ValueError("n_high >= 0 and n_transition >= 1 required")

    dividends = []
    d_t = d0
    # High stage
    for _ in range(n_high):
        d_t *= (1.0 + g_high)
        dividends.append(d_t)
    # Transition stage: linearly decay g from g_high toward g_long
    for k in range(1, n_transition + 1):
        # Interpolate so that after n_transition steps we reach g_long
        frac = k / n_transition
        g_t = g_high + (g_long - g_high) * frac
        d_t *= (1.0 + g_t)
        dividends.append(d_t)
    # Terminal GGM at end of transition
    d_next = d_t * (1.0 + g_long)
    tv = ggm(d1=d_next, r=r, g=g_long)
    return discrete_ddm(dividends=dividends, r=r, terminal_value=tv)


# ---------------------------------------------------------------------------
#  H-Model (Fuller-Hsia)
# ---------------------------------------------------------------------------

def h_model(d0: float, r: float, g_short: float, g_long: float,
            h_half_life: float) -> float:
    """H-Model closed-form valuation:

        V_0 = D_0 * (1 + g_L) / (r - g_L)
            + D_0 * H * (g_S - g_L) / (r - g_L)

    where H is the **half-life** of the linear decay.  The total length
    of the transition is 2H.

    Algebraic identity: H-model with g_S = g_L collapses to GGM exactly.
    """
    if r <= g_long:
        raise ValueError(f"need r > g_long; got r={r}, g_long={g_long}")
    if h_half_life < 0:
        raise ValueError("h_half_life must be >= 0")
    long_run = d0 * (1.0 + g_long) / (r - g_long)
    bonus    = d0 * h_half_life * (g_short - g_long) / (r - g_long)
    return long_run + bonus


# ---------------------------------------------------------------------------
#  Implied required return from price (inversion of GGM)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ImpliedReturn:
    required_return: float          # r implied by price
    dividend_yield:  float
    growth:          float          # the g assumed


def implied_required_return(price: float, d1: float, g: float) -> ImpliedReturn:
    """Solve GGM for r:    r = D_1 / P_0 + g.

    The market's implied required return = dividend yield + growth.
    Useful for cross-checking analyst inputs against the market quote.
    """
    if price <= 0:
        raise ValueError("price must be positive")
    dy = d1 / price
    return ImpliedReturn(required_return=dy + g, dividend_yield=dy, growth=g)
