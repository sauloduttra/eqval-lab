"""Tests for HPR/alpha and the DDM family."""
from __future__ import annotations

import math

import pytest

from eqval import (
    alpha,
    discrete_ddm,
    expected_holding_period_return,
    ggm,
    ggm_from_d0,
    h_model,
    hpr,
    implied_required_return,
    three_stage_ddm,
    two_stage_ddm,
)


# ----- HPR -------------------------------------------------------------

def test_hpr_decomposition_adds_up():
    """HPR == dividend yield + capital gain yield (identity)."""
    h = hpr(price_now=100, price_then=110, dividend=5)
    assert math.isclose(h.dividend_yield + h.capital_gain_yield, h.hpr, rel_tol=1e-12)
    assert math.isclose(h.dividend_yield, 0.05, rel_tol=1e-12)
    assert math.isclose(h.capital_gain_yield, 0.10, rel_tol=1e-12)
    assert math.isclose(h.hpr, 0.15, rel_tol=1e-12)


def test_hpr_zero_dividend():
    """Pure capital gain: HPR equals price change percent."""
    h = hpr(100, 120, 0)
    assert h.dividend_yield == 0.0
    assert math.isclose(h.hpr, 0.20, rel_tol=1e-12)


def test_alpha_zero_when_fairly_priced():
    assert alpha(intrinsic_value=50, market_price=50) == 0.0


def test_alpha_positive_when_undervalued():
    a = alpha(intrinsic_value=60, market_price=50)
    assert math.isclose(a, 0.20, rel_tol=1e-12)
    assert a > 0


def test_alpha_negative_when_overvalued():
    a = alpha(intrinsic_value=40, market_price=50)
    assert math.isclose(a, -0.20, rel_tol=1e-12)
    assert a < 0


def test_expected_holding_period_return_decomposition():
    """The three components must sum to the total."""
    er = expected_holding_period_return(
        market_price=100, intrinsic_value=110,
        expected_dividend=4, required_return=0.10,
    )
    assert math.isclose(er.income_return + er.growth_return + er.convergence_return,
                        er.total, rel_tol=1e-12)


# ----- GGM -------------------------------------------------------------

def test_ggm_simple_value():
    """D_1 = 2, r = 10%, g = 5% -> V = 2 / 0.05 = 40."""
    assert math.isclose(ggm(d1=2.0, r=0.10, g=0.05), 40.0, rel_tol=1e-12)


def test_ggm_rejects_growth_above_or_equal_rate():
    with pytest.raises(ValueError):
        ggm(d1=2, r=0.10, g=0.10)
    with pytest.raises(ValueError):
        ggm(d1=2, r=0.10, g=0.12)


def test_ggm_from_d0_consistent_with_ggm():
    """ggm_from_d0(D_0) must equal ggm(D_0 * (1 + g))."""
    d0, r, g = 2.0, 0.10, 0.05
    assert math.isclose(ggm_from_d0(d0, r, g),
                        ggm(d0 * (1.0 + g), r, g), rel_tol=1e-12)


def test_ggm_zero_growth_equals_perpetuity():
    """V = D / r when g = 0 (perpetuity formula)."""
    assert math.isclose(ggm(d1=5, r=0.10, g=0.0), 50.0, rel_tol=1e-12)


# ----- Discrete DDM ----------------------------------------------------

def test_discrete_ddm_no_dividends_no_terminal_is_zero():
    assert discrete_ddm(dividends=[], r=0.10, terminal_value=0.0) == 0.0


def test_discrete_ddm_just_terminal_value():
    """V = TV / (1+r)^N where N = 0 -> TV itself."""
    assert math.isclose(discrete_ddm([], 0.10, terminal_value=100.0),
                        100.0, rel_tol=1e-12)


# ----- Two-stage and Three-stage DDM -----------------------------------

def test_two_stage_with_zero_high_growth_years_collapses_to_ggm():
    """n_short = 0 means stage 1 doesn't exist -> pure GGM at g_long."""
    d0 = 2.0
    r  = 0.10
    g_long = 0.04
    val_two = two_stage_ddm(d0=d0, r=r, g_short=0.20, n_short=0, g_long=g_long)
    val_ggm = ggm_from_d0(d0, r, g_long)
    assert math.isclose(val_two, val_ggm, rel_tol=1e-12)


def test_two_stage_higher_g_short_gives_higher_value():
    """Holding everything else fixed, higher near-term growth -> higher value."""
    common = dict(d0=2.0, r=0.10, n_short=5, g_long=0.04)
    v_lo = two_stage_ddm(g_short=0.08, **common)
    v_hi = two_stage_ddm(g_short=0.15, **common)
    assert v_hi > v_lo


def test_three_stage_with_zero_transition_length_rejected():
    """Need at least one transition year."""
    with pytest.raises(ValueError):
        three_stage_ddm(d0=2.0, r=0.10, g_high=0.15, n_high=3,
                        n_transition=0, g_long=0.04)


# ----- H-Model ---------------------------------------------------------

def test_h_model_collapses_to_ggm_when_growth_rates_equal():
    """If g_short == g_long, the linear-decay bonus term is zero
    and the H-model reduces to plain GGM at g_long."""
    d0, r, g = 2.0, 0.10, 0.05
    val_h   = h_model(d0=d0, r=r, g_short=g, g_long=g, h_half_life=5)
    val_ggm = ggm_from_d0(d0, r, g)
    assert math.isclose(val_h, val_ggm, rel_tol=1e-12)


def test_h_model_higher_initial_growth_higher_value():
    """Larger g_short -> larger linear-decay bonus -> higher V."""
    common = dict(d0=2.0, r=0.10, g_long=0.04, h_half_life=5)
    v_lo = h_model(g_short=0.08, **common)
    v_hi = h_model(g_short=0.15, **common)
    assert v_hi > v_lo


def test_h_model_zero_half_life_collapses_to_ggm():
    """H = 0 means no transition -- straight to g_long."""
    d0, r, g_long = 2.0, 0.10, 0.04
    val_h   = h_model(d0=d0, r=r, g_short=0.15, g_long=g_long, h_half_life=0)
    val_ggm = ggm_from_d0(d0, r, g_long)
    assert math.isclose(val_h, val_ggm, rel_tol=1e-12)


# ----- Implied required return -----------------------------------------

def test_implied_required_return_equals_dy_plus_g():
    """r = D_1/P + g.  Pure algebraic decomposition of the GGM."""
    r = implied_required_return(price=40, d1=2, g=0.05)
    assert math.isclose(r.required_return, 0.05 + 2/40, rel_tol=1e-12)
    assert math.isclose(r.required_return, 0.10, rel_tol=1e-12)


def test_implied_required_return_recovers_ggm():
    """If r' is the implied required return at price P given (D_1, g),
    then GGM at r' must price the stock at exactly P -- round trip."""
    P, D1, g = 40.0, 2.0, 0.05
    r_imp = implied_required_return(price=P, d1=D1, g=g).required_return
    P_back = ggm(d1=D1, r=r_imp, g=g)
    assert math.isclose(P_back, P, rel_tol=1e-12)
