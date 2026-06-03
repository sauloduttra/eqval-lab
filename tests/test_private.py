"""Tests for private-company valuation: VC method, pre/post money,
DLOC/DLOM stacking, CCM, Excess Earnings."""
from __future__ import annotations

import math

import pytest

from eqval import (
    apply_private_discounts,
    capitalized_cash_flow,
    dilution_from_round,
    excess_earnings_method,
    post_money,
    stacked_discount,
    stacked_founder_ownership,
    vc_method,
)


# ----- Pre/Post-money ---------------------------------------------------

def test_post_money_equals_pre_plus_investment():
    """The defining accounting identity."""
    assert math.isclose(post_money(pre_money_value=8_000_000, investment=2_000_000),
                        10_000_000, rel_tol=1e-12)


def test_dilution_equals_investment_over_post_money():
    """20% dilution if you invest $2M into a post-money $10M ($8M pre)."""
    d = dilution_from_round(pre_money_value=8_000_000, investment=2_000_000)
    assert math.isclose(d, 0.20, rel_tol=1e-12)


def test_dilution_zero_with_zero_investment():
    assert dilution_from_round(pre_money_value=8_000_000, investment=0) == 0.0


def test_stacked_founder_ownership_after_two_rounds():
    """Founder starts at 100%; series A dilutes 20%, series B dilutes
    15%.  Final stake = 1.0 * 0.80 * 0.85 = 0.68."""
    stake = stacked_founder_ownership(
        post_money_round1=10_000_000,
        pre_money_round1=10_000_000,            # founder owns 100% before first round
        additional_dilutions=[0.20, 0.15],
    )
    # Wait -- the helper applies BOTH dilutions: stake = (pre/post) * prod(1-d_k)
    # With pre_round1 == post_round1, the leading factor is 1, then 0.80 * 0.85.
    assert math.isclose(stake, 0.80 * 0.85, rel_tol=1e-12)
    assert math.isclose(stake, 0.68, rel_tol=1e-12)


# ----- VC method --------------------------------------------------------

def test_vc_method_known_value():
    """CFA-textbook example: invest $5M, expected exit earnings $4M in 5y,
    exit multiple 15x, target IRR 40%.

    Exit value = 60M
    Post-money today = 60 / 1.40^5 = 60 / 5.37824 = 11.156M
    Pre-money today = 11.156 - 5 = 6.156M
    Required ownership = 5 / 11.156 ~= 44.82%
    """
    res = vc_method(investment=5.0, exit_earnings=4.0,
                    exit_multiple=15.0, target_irr=0.40,
                    years_to_exit=5)
    assert math.isclose(res.exit_value, 60.0, rel_tol=1e-12)
    expected_post = 60.0 / (1.40 ** 5)
    assert math.isclose(res.post_money_value_today, expected_post, rel_tol=1e-9)
    assert math.isclose(res.pre_money_value_today,  expected_post - 5.0, rel_tol=1e-9)
    assert math.isclose(res.required_ownership_pct, 5.0 / expected_post, rel_tol=1e-9)


def test_vc_method_required_plus_founder_ownership_sums_to_one():
    """The two ownership fractions are by construction complementary."""
    res = vc_method(investment=3.0, exit_earnings=2.0, exit_multiple=20.0,
                    target_irr=0.50, years_to_exit=4)
    assert math.isclose(res.required_ownership_pct + res.founders_ownership_pct,
                        1.0, rel_tol=1e-12)


# ----- DLOC + DLOM stacked ---------------------------------------------

def test_stacked_discount_is_not_just_the_sum():
    """20% DLOC + 25% DLOM IS NOT 45% off, it's 40% off:
        1 - 0.8 * 0.75 = 0.4
    Classic CFA L2 trap."""
    total = stacked_discount(dloc=0.20, dlom=0.25)
    assert math.isclose(total, 0.40, rel_tol=1e-12)
    assert total != 0.45


def test_stacked_discount_with_zero_components():
    assert stacked_discount(dloc=0.0, dlom=0.0) == 0.0
    assert math.isclose(stacked_discount(dloc=0.30, dlom=0.0), 0.30, rel_tol=1e-12)
    assert math.isclose(stacked_discount(dloc=0.0, dlom=0.40), 0.40, rel_tol=1e-12)


def test_apply_private_discounts_known_value():
    """V = 100, DLOC = 20%, DLOM = 25% -> 100 * 0.8 * 0.75 = 60."""
    v = apply_private_discounts(value=100, dloc=0.20, dlom=0.25)
    assert math.isclose(v, 60.0, rel_tol=1e-12)


def test_apply_private_discounts_consistent_with_stacked_discount():
    """V * (1 - total_discount) == V * (1 - DLOC) * (1 - DLOM)."""
    V = 100.0
    dloc, dlom = 0.20, 0.25
    via_stacked = V * (1.0 - stacked_discount(dloc, dlom))
    via_factors = apply_private_discounts(V, dloc, dlom)
    assert math.isclose(via_stacked, via_factors, rel_tol=1e-12)


def test_stacked_discount_rejects_out_of_range():
    with pytest.raises(ValueError):
        stacked_discount(dloc=-0.10, dlom=0.20)
    with pytest.raises(ValueError):
        stacked_discount(dloc=0.20, dlom=1.50)


# ----- Capitalized Cash Flow Method (CCM) ------------------------------

def test_ccm_zero_growth_equals_perpetuity():
    """V = CF / r at g = 0."""
    assert math.isclose(capitalized_cash_flow(cf_next=100, r=0.12, g=0.0),
                        100 / 0.12, rel_tol=1e-12)


def test_ccm_known_value():
    """CF_1 = 100, r = 12%, g = 4% -> V = 100 / 0.08 = 1250."""
    assert math.isclose(capitalized_cash_flow(cf_next=100, r=0.12, g=0.04),
                        1250.0, rel_tol=1e-12)


def test_ccm_rejects_growth_above_or_equal_rate():
    with pytest.raises(ValueError):
        capitalized_cash_flow(cf_next=100, r=0.05, g=0.10)


# ----- Excess Earnings Method ------------------------------------------

def test_excess_earnings_breakdown_adds_up():
    """total_value = tangible + intangible by construction."""
    res = excess_earnings_method(
        total_earnings=120.0,
        tangible_asset_value=500.0,
        required_return_tangible=0.10,
        required_return_intangible=0.20,
    )
    assert math.isclose(res.total_value, res.tangible_value + res.intangible_value,
                        rel_tol=1e-12)


def test_excess_earnings_zero_excess_means_intangible_zero():
    """If total earnings == r_t * tangible_assets, excess = 0
    -> intangible value = 0 -> total = tangible."""
    res = excess_earnings_method(
        total_earnings=50.0,                       # = 0.10 * 500
        tangible_asset_value=500.0,
        required_return_tangible=0.10,
        required_return_intangible=0.20,
    )
    assert math.isclose(res.excess_earnings, 0.0, abs_tol=1e-12)
    assert math.isclose(res.intangible_value, 0.0, abs_tol=1e-12)
    assert math.isclose(res.total_value, 500.0, rel_tol=1e-12)


def test_excess_earnings_positive_excess_lifts_value():
    """Earnings of 120 on 500 tangibles at 10% required:
       excess = 120 - 50 = 70
       intangible = 70 / (0.20 - 0) = 350
       total = 500 + 350 = 850."""
    res = excess_earnings_method(
        total_earnings=120.0,
        tangible_asset_value=500.0,
        required_return_tangible=0.10,
        required_return_intangible=0.20,
        intangible_growth=0.0,
    )
    assert math.isclose(res.excess_earnings, 70.0, rel_tol=1e-12)
    assert math.isclose(res.intangible_value, 350.0, rel_tol=1e-12)
    assert math.isclose(res.total_value, 850.0, rel_tol=1e-12)
