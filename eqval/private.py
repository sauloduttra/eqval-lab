"""Private-company valuation: VC method, pre/post money, DLOC/DLOM,
Capitalized Cash Flow Method, Excess Earnings Method.

  1. **Venture Capital Method**

     Investors target an exit-year valuation, discount it back at a
     high required IRR, and back out a pre-money valuation today.

         Exit value at year n  =  earnings_n * exit_multiple
         Required ownership %   =  investment / [Exit value / (1+IRR)^n]
                                =  investment / post_money_value_today

         post_money_value_today  =  Exit_n / (1 + IRR)^n
         pre_money_value_today   =  post_money_value_today - investment

         founders' stake after round  =  pre_money / post_money

  2. **Pre-money / Post-money over multiple rounds**

         post_money_round_k  =  pre_money_round_k  +  investment_k
         dilution           =  1 - (pre_money / post_money)

     Stacked dilution across rounds is multiplicative on the founder's
     stake.

  3. **DLOC** (Discount for Lack of Control) and **DLOM** (Discount for
     Lack of Marketability)

     The two discounts are STACKED multiplicatively, not added:

         total_discount  =  1 - (1 - DLOC) * (1 - DLOM)
         discounted_value =  V * (1 - DLOC) * (1 - DLOM)

     E.g. 20% DLOC + 25% DLOM is NOT 45% off, it's 40% off
     (1 - 0.80 * 0.75 = 0.40).

  4. **Capitalized Cash Flow Method (CCM)**

         V  =  CF_1 / (r - g)            (a Gordon-style perpetuity on
                                          firm or equity cashflow)

     Use when growth is stable enough that a single-stage perpetuity
     is a reasonable approximation.

  5. **Excess Earnings Method**

         Step 1: value of TANGIBLE assets is fair market value.
         Step 2: excess earnings  =  total earnings - (r_t * tangible_assets)
                                     (earnings above the required return on
                                      tangible capital)
         Step 3: intangible value  =  excess_earnings / (r_i - g)
                                     (capitalised at the intangibles'
                                      required return)
         Step 4: total firm value  =  tangible + intangible
"""
from __future__ import annotations

from dataclasses import dataclass


# ---------------------------------------------------------------------------
#  Venture Capital Method
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class VCResult:
    exit_value:               float
    post_money_value_today:   float
    pre_money_value_today:    float
    required_ownership_pct:   float
    founders_ownership_pct:   float


def vc_method(investment: float, exit_earnings: float,
              exit_multiple: float, target_irr: float,
              years_to_exit: int) -> VCResult:
    """Standard VC backsolve.

      exit_value     = earnings_at_exit * exit_multiple
      post_money_now = exit_value / (1 + IRR)^n
      pre_money_now  = post_money - investment
      required_pct   = investment / post_money
      founders_pct   = pre_money / post_money
    """
    if years_to_exit < 1:
        raise ValueError("years_to_exit must be >= 1")
    if target_irr <= -1.0:
        raise ValueError("invalid IRR")
    if investment <= 0:
        raise ValueError("investment must be positive")
    exit_value = exit_earnings * exit_multiple
    post_money = exit_value / (1.0 + target_irr) ** years_to_exit
    pre_money  = post_money - investment
    return VCResult(
        exit_value             = exit_value,
        post_money_value_today = post_money,
        pre_money_value_today  = pre_money,
        required_ownership_pct = investment / post_money,
        founders_ownership_pct = pre_money / post_money,
    )


# ---------------------------------------------------------------------------
#  Pre-money / post-money rounds
# ---------------------------------------------------------------------------

def post_money(pre_money_value: float, investment: float) -> float:
    """post = pre + investment.  The defining accounting identity of a
    financing round."""
    return pre_money_value + investment


def dilution_from_round(pre_money_value: float, investment: float) -> float:
    """dilution = investment / post_money.

    The fraction of existing-shareholder ownership transferred to the
    new investor in this round.
    """
    return investment / post_money(pre_money_value, investment)


def stacked_founder_ownership(post_money_round1: float, pre_money_round1: float,
                              additional_dilutions: list[float]) -> float:
    """Founder stake after all the rounds, applying each round's
    dilution multiplicatively.

    `additional_dilutions` is a list of (1 - new_money_share) factors
    for each later round.  Stake at end =
        (pre_money_round1 / post_money_round1) * prod(1 - dilution_k).
    """
    stake = pre_money_round1 / post_money_round1
    for d in additional_dilutions:
        stake *= (1.0 - d)
    return stake


# ---------------------------------------------------------------------------
#  DLOC + DLOM stacked
# ---------------------------------------------------------------------------

def stacked_discount(dloc: float, dlom: float) -> float:
    """total discount = 1 - (1 - DLOC) * (1 - DLOM).

    The two haircuts apply in sequence, NOT additively."""
    if not (0.0 <= dloc <= 1.0):
        raise ValueError("DLOC must be in [0, 1]")
    if not (0.0 <= dlom <= 1.0):
        raise ValueError("DLOM must be in [0, 1]")
    return 1.0 - (1.0 - dloc) * (1.0 - dlom)


def apply_private_discounts(value: float, dloc: float, dlom: float) -> float:
    """Value after both private-company discounts:
            V * (1 - DLOC) * (1 - DLOM).
    """
    return value * (1.0 - dloc) * (1.0 - dlom)


# ---------------------------------------------------------------------------
#  Capitalized Cash Flow Method (CCM)
# ---------------------------------------------------------------------------

def capitalized_cash_flow(cf_next: float, r: float, g: float) -> float:
    """CCM:  V = CF_1 / (r - g).  Single-stage perpetuity.

    For FIRM value use FCFF and WACC; for EQUITY value use FCFE and
    cost of equity."""
    if r <= g:
        raise ValueError(f"need r > g; got r={r}, g={g}")
    return cf_next / (r - g)


# ---------------------------------------------------------------------------
#  Excess Earnings Method
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ExcessEarningsResult:
    tangible_value:    float
    excess_earnings:   float
    intangible_value:  float
    total_value:       float


def excess_earnings_method(
    total_earnings:               float,
    tangible_asset_value:         float,
    required_return_tangible:     float,
    required_return_intangible:   float,
    intangible_growth:            float = 0.0,
) -> ExcessEarningsResult:
    """Excess earnings = total_earnings - r_t * tangible_assets.

    Total value = tangible value + (excess earnings) / (r_i - g_i).

    The two required returns reflect the fact that intangibles are
    riskier (higher r_i) than tangibles.
    """
    if required_return_intangible <= intangible_growth:
        raise ValueError("need r_intangible > intangible_growth")
    excess = total_earnings - required_return_tangible * tangible_asset_value
    intang = excess / (required_return_intangible - intangible_growth)
    return ExcessEarningsResult(
        tangible_value   = tangible_asset_value,
        excess_earnings  = excess,
        intangible_value = intang,
        total_value      = tangible_asset_value + intang,
    )
