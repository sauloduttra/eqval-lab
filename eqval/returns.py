"""Holding-period returns, alpha, and return decomposition.

The *holding-period return* (HPR) of an equity over a single period is

    HPR = (D_1 + P_1 - P_0) / P_0
        = (D_1 / P_0)        +  (P_1 - P_0) / P_0
          ^^^^^^^^^^^^^^         ^^^^^^^^^^^^^^^^^^^^
          dividend yield         capital gain yield

Two return concepts every CFA candidate has to disambiguate:

  * **Required return** (r) -- the return the market DEMANDS for bearing
    the risk of holding the asset (CAPM, multi-factor, build-up, ...).

  * **Expected return** -- the return the investor EXPECTS to earn given
    the current market price and the analyst's view of intrinsic value:

        E[r] = (D_1 + V_1 - P_0) / P_0      if held until convergence
             = D_1/P_0  +  (V_0 - P_0)/P_0  +  growth-driven price change
                          ^^^^^^^^^^^^^^^^
                          this gap is ALPHA

If the analyst's intrinsic value V_0 differs from the market price P_0,
there is an expected **convergence return**:

        alpha = (V_0 - P_0) / P_0

When P_0 = V_0 the security is fairly priced and alpha = 0 -- the
expected return equals the required return.  When V_0 > P_0 the asset
is undervalued and alpha > 0; the expected return temporarily exceeds
the required return until prices catch up.

This module exposes:

  * `hpr` and its components
  * `alpha` (convergence return = mispricing)
  * `expected_holding_period_return` -- full decomposition assuming
    convergence to intrinsic value over one period
"""
from __future__ import annotations

from dataclasses import dataclass


# ---------------------------------------------------------------------------
#  Holding-period return + decomposition
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class HPRComponents:
    dividend_yield:    float    # D_1 / P_0
    capital_gain_yield: float   # (P_1 - P_0) / P_0
    hpr:               float    # sum of the two


def hpr(price_now: float, price_then: float, dividend: float) -> HPRComponents:
    """HPR = D_1/P_0 + (P_1 - P_0)/P_0.

    `price_now`  = P_0  (current price)
    `price_then` = P_1  (price at end of holding period)
    `dividend`   = D_1  (cashflow received during the period)
    """
    if price_now <= 0:
        raise ValueError("current price must be positive")
    dy = dividend                / price_now
    cg = (price_then - price_now) / price_now
    return HPRComponents(dividend_yield=dy, capital_gain_yield=cg, hpr=dy + cg)


# ---------------------------------------------------------------------------
#  Alpha = convergence return = mispricing
# ---------------------------------------------------------------------------

def alpha(intrinsic_value: float, market_price: float) -> float:
    """alpha = (V_0 - P_0) / P_0.

    Positive alpha => stock is undervalued (analyst's V exceeds market P).
    Zero alpha     => fairly priced; expected return = required return.
    Negative alpha => overvalued; expected return below required return.
    """
    if market_price <= 0:
        raise ValueError("market price must be positive")
    return (intrinsic_value - market_price) / market_price


# ---------------------------------------------------------------------------
#  Expected return decomposition (CFA Level II framing)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ExpectedReturn:
    income_return:      float     # D_1 / P_0
    growth_return:      float     # = required_return - dividend_yield  if V0 = P0
    convergence_return: float     # alpha = (V_0 - P_0) / P_0
    total:              float


def expected_holding_period_return(
    market_price:    float,
    intrinsic_value: float,
    expected_dividend: float,
    required_return: float,
) -> ExpectedReturn:
    """Decompose the one-period expected HPR into 3 components.

    Suppose the analyst believes the stock will converge to V_0 over
    one period (mispricing corrected by year-end).  Then

        E[r]  =  D_1 / P_0           # income
               + (V_0 - P_0) / P_0   # convergence (= alpha)
               + (P_1 - V_0) / P_0   # growth-driven move in intrinsic value
                                       (zero if intrinsic value is stationary)

    Under steady-state conditions (no model error, no extra growth in V),
    the price moves from P_0 to V_0 across the period.  Then the
    "growth return" must equal the difference between required return
    and dividend yield -- the equilibrium relationship E[r] = r when
    P_0 = V_0.

    The function takes `required_return` and returns the *consistent*
    three-way split that totals to E[HPR] = income + convergence + growth.
    """
    if market_price <= 0:
        raise ValueError("market price must be positive")
    inc  = expected_dividend / market_price
    conv = alpha(intrinsic_value, market_price)
    # Once converged (P -> V), the residual return equals required - income
    grow = required_return - inc
    return ExpectedReturn(
        income_return=inc,
        growth_return=grow,
        convergence_return=conv,
        total=inc + grow + conv,
    )
