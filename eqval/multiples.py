"""Justified multiples, Enterprise Value multiples, PEG, harmonic means.

All "justified" multiples are derived from the Gordon Growth Model.
Start from P_0 = D_1 / (r - g)  and divide both sides by the
denominator you care about.

Let
    b      = retention ratio
    1 - b  = payout ratio
    g      = growth rate (= b * ROE in single-stage)
    E_0    = trailing EPS,  E_1 = leading EPS
    B_0    = book value per share
    S_0    = sales per share

The closed-form justified multiples are:

    Justified P/E (leading)  =  (1 - b) / (r - g)
    Justified P/E (trailing) =  (1 - b)(1 + g) / (r - g)
    Justified P/B            =  (ROE - g) / (r - g)
    Justified P/S            =  (E_0 / S_0)(1 - b)(1 + g) / (r - g)        (using NM = E/S)
    Justified Div Yield      =  (r - g) / (1 + g)         (= reciprocal of trailing P/E times (1-b)... see notes)

Algebraic identity to test:

    trailing_P/E / leading_P/E  =  (1 + g)         (exact)

For Enterprise Value:

    EV          =  market_equity + market_debt + minority - cash
    EV/EBITDA   =  enterprise value / EBITDA

The CFA Level II reading also covers the **harmonic mean** for
aggregating multiples across a portfolio:

    HM(x_i)  =  N / sum(1 / x_i)
    weighted HM = 1 / sum( w_i / x_i )

The harmonic mean is the CORRECT aggregator for ratios like P/E
because it gives equal weight to dollars of earnings (rather than to
the ratios themselves).  Algebraic check: HM <= GM <= AM always
(strict whenever the x_i are not all equal).

PEG = (P/E) / (g * 100).  Lower PEG -> better growth-adjusted value.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


# ---------------------------------------------------------------------------
#  Justified multiples (single-stage Gordon-derived)
# ---------------------------------------------------------------------------

def justified_pe_leading(payout: float, r: float, g: float) -> float:
    """Justified leading P/E = (1 - b) / (r - g).

    (Here `payout` = 1 - b, and `b` = retention ratio.)"""
    if r <= g:
        raise ValueError(f"need r > g; got r={r}, g={g}")
    return payout / (r - g)


def justified_pe_trailing(payout: float, r: float, g: float) -> float:
    """Justified trailing P/E = (1 - b)(1 + g) / (r - g)."""
    if r <= g:
        raise ValueError(f"need r > g; got r={r}, g={g}")
    return payout * (1.0 + g) / (r - g)


def justified_pb(roe: float, r: float, g: float) -> float:
    """Justified P/B = (ROE - g) / (r - g)."""
    if r <= g:
        raise ValueError(f"need r > g")
    return (roe - g) / (r - g)


def justified_ps(net_margin: float, payout: float, r: float, g: float) -> float:
    """Justified P/S = (E_0/S_0) * (1 - b)(1 + g) / (r - g)
                    = net_margin * trailing P/E."""
    return net_margin * justified_pe_trailing(payout, r, g)


def justified_dividend_yield(r: float, g: float) -> float:
    """Justified dividend yield = D_1 / P_0 = (r - g)  (the GGM expressed
    as a yield).
    """
    return r - g


# ---------------------------------------------------------------------------
#  Enterprise Value
# ---------------------------------------------------------------------------

def enterprise_value(market_equity: float, market_debt: float,
                     cash: float = 0.0,
                     minority_interest: float = 0.0,
                     preferred_equity: float = 0.0) -> float:
    """EV = MV(equity) + MV(debt) + minority + preferred - cash.

    The cash is netted because the buyer of the firm receives it on
    day one and can use it to retire debt."""
    return market_equity + market_debt + minority_interest + preferred_equity - cash


def ev_to_ebitda(market_equity: float, market_debt: float, ebitda: float,
                 cash: float = 0.0,
                 minority_interest: float = 0.0,
                 preferred_equity: float = 0.0) -> float:
    """EV / EBITDA -- the standard cross-capital-structure multiple."""
    ev = enterprise_value(market_equity, market_debt, cash,
                          minority_interest, preferred_equity)
    return ev / ebitda


# ---------------------------------------------------------------------------
#  PEG -- price/earnings-to-growth
# ---------------------------------------------------------------------------

def peg(pe_ratio: float, growth_pct_points: float) -> float:
    """PEG = P/E / g_in_percent_points.

    Convention: pass growth as a number like 12 for 12% (not 0.12).
    """
    if growth_pct_points <= 0:
        raise ValueError("growth must be positive to compute PEG")
    return pe_ratio / growth_pct_points


# ---------------------------------------------------------------------------
#  Harmonic mean for aggregating multiples
# ---------------------------------------------------------------------------

def simple_harmonic_mean(values: Sequence[float]) -> float:
    """HM = N / sum(1/x_i)."""
    vals = list(values)
    if not vals:
        raise ValueError("need at least one value")
    if any(v <= 0 for v in vals):
        raise ValueError("all values must be positive for the harmonic mean")
    return len(vals) / sum(1.0 / v for v in vals)


def weighted_harmonic_mean(values: Sequence[float], weights: Sequence[float]) -> float:
    """HM_w = 1 / sum(w_i / x_i)  where  sum(w_i) = 1.

    If the weights don't sum to 1, they're normalised internally.
    """
    if len(values) != len(weights):
        raise ValueError("values and weights must have equal length")
    if any(v <= 0 for v in values):
        raise ValueError("values must be positive")
    total_w = sum(weights)
    if total_w <= 0:
        raise ValueError("weights must sum to a positive number")
    norm_w = [w / total_w for w in weights]
    return 1.0 / sum(w / v for w, v in zip(norm_w, values))


# ---------------------------------------------------------------------------
#  Bundle
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class JustifiedMultiples:
    pe_leading:       float
    pe_trailing:      float
    pb:               float
    ps:               float
    dividend_yield:   float


def justified_multiples(payout: float, r: float, g: float,
                        roe: float, net_margin: float) -> JustifiedMultiples:
    """One-shot bundle of all five core justified multiples."""
    return JustifiedMultiples(
        pe_leading     = justified_pe_leading(payout, r, g),
        pe_trailing    = justified_pe_trailing(payout, r, g),
        pb             = justified_pb(roe, r, g),
        ps             = justified_ps(net_margin, payout, r, g),
        dividend_yield = justified_dividend_yield(r, g),
    )
