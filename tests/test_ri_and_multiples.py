"""Tests for residual-income valuation and the multiples module
(justified P/E, P/B, P/S, EV/EBITDA, PEG, harmonic means)."""
from __future__ import annotations

import math
import statistics

import pytest

from eqval import (
    enterprise_value,
    ev_to_ebitda,
    justified_dividend_yield,
    justified_multiples,
    justified_pb,
    justified_pb_ri,
    justified_pe_leading,
    justified_pe_trailing,
    justified_ps,
    peg,
    residual_income,
    ri_valuation,
    ri_value_single_stage,
    simple_harmonic_mean,
    weighted_harmonic_mean,
)


# ----- Residual Income valuation ---------------------------------------

def test_residual_income_per_period():
    """RI_t = E_t - r * B_{t-1}.  Hand-check: 50 - 0.10 * 400 = 10."""
    assert math.isclose(residual_income(earnings=50, cost_of_equity=0.10,
                                        beginning_book=400),
                        10.0, rel_tol=1e-12)


def test_ri_valuation_zero_excess_returns_equals_book():
    """If each year's earnings exactly equal r * B_{t-1}, every RI is
    zero -> V_0 = B_0 (book value)."""
    b0 = 100.0
    r = 0.10
    earnings    = [10.0, 10.0, 10.0]      # = r * 100 every year (B doesn't grow)
    book_values = [100.0, 100.0, 100.0]
    v = ri_valuation(b0=b0, earnings=earnings, book_values=book_values,
                     cost_of_equity=r)
    assert math.isclose(v, b0, abs_tol=1e-12)


def test_ri_single_stage_pb_one_when_roe_equals_re():
    """ROE = r -> P/B = 1 (firm earns exactly its cost of equity)."""
    assert math.isclose(justified_pb_ri(roe=0.10, cost_of_equity=0.10, growth=0.0),
                        1.0, rel_tol=1e-12)


def test_ri_single_stage_pb_above_one_when_roe_above_re():
    """ROE > r -> P/B > 1 (firm creates value)."""
    pb = justified_pb_ri(roe=0.15, cost_of_equity=0.10, growth=0.05)
    assert pb > 1.0
    # (0.15 - 0.05) / (0.10 - 0.05) = 0.10 / 0.05 = 2.0
    assert math.isclose(pb, 2.0, rel_tol=1e-12)


def test_ri_value_single_stage_matches_b0_times_pb():
    """V = B_0 * P/B by definition of P/B; sanity test."""
    b0 = 500.0
    roe, r, g = 0.18, 0.12, 0.05
    v = ri_value_single_stage(b0=b0, roe=roe, cost_of_equity=r, growth=g)
    pb = justified_pb_ri(roe=roe, cost_of_equity=r, growth=g)
    assert math.isclose(v, b0 * pb, rel_tol=1e-12)


def test_ri_single_stage_pb_matches_multiples_formula():
    """The same P/B formula lives in `multiples.justified_pb`; both
    derivations must agree to FP precision."""
    roe, r, g = 0.18, 0.12, 0.05
    pb_ri    = justified_pb_ri  (roe=roe, cost_of_equity=r, growth=g)
    pb_multi = justified_pb     (roe=roe, r=r, g=g)
    assert math.isclose(pb_ri, pb_multi, rel_tol=1e-12)


# ----- Justified multiples ---------------------------------------------

def test_trailing_pe_equals_leading_pe_times_one_plus_g():
    """Algebraic identity: trailing P/E = leading P/E * (1 + g).

    Comes directly from E_0 = E_1 / (1 + g)."""
    payout, r, g = 0.40, 0.10, 0.05
    pe_l = justified_pe_leading (payout=payout, r=r, g=g)
    pe_t = justified_pe_trailing(payout=payout, r=r, g=g)
    assert math.isclose(pe_t, pe_l * (1.0 + g), rel_tol=1e-12)


def test_justified_pe_increases_in_payout():
    """Holding r and g constant, higher payout (lower retention)
    raises P/E."""
    common = dict(r=0.10, g=0.05)
    assert (justified_pe_leading(payout=0.6, **common)
            > justified_pe_leading(payout=0.4, **common))


def test_justified_pe_increases_as_g_approaches_r():
    """As g -> r, P/E -> infinity (the GGM is breaking down)."""
    pe_lo = justified_pe_leading(payout=0.40, r=0.10, g=0.04)
    pe_hi = justified_pe_leading(payout=0.40, r=0.10, g=0.09)
    assert pe_hi > pe_lo


def test_justified_ps_equals_margin_times_trailing_pe():
    """P/S = (E_0/S_0) * trailing P/E.  Equivalent restatement."""
    nm, payout, r, g = 0.08, 0.40, 0.10, 0.05
    ps_direct = justified_ps(net_margin=nm, payout=payout, r=r, g=g)
    pe_t = justified_pe_trailing(payout=payout, r=r, g=g)
    assert math.isclose(ps_direct, nm * pe_t, rel_tol=1e-12)


def test_justified_dividend_yield_is_r_minus_g():
    """For a GGM-priced stock:  D_1 / P_0 = r - g."""
    assert math.isclose(justified_dividend_yield(r=0.10, g=0.04),
                        0.06, rel_tol=1e-12)


def test_justified_multiples_bundle_consistent_with_individual_calls():
    """The bundle must equal piecewise computation."""
    payout, r, g, roe, nm = 0.40, 0.10, 0.05, 0.15, 0.08
    bundle = justified_multiples(payout=payout, r=r, g=g, roe=roe, net_margin=nm)
    assert math.isclose(bundle.pe_leading,
                        justified_pe_leading(payout, r, g), rel_tol=1e-12)
    assert math.isclose(bundle.pb,
                        justified_pb(roe, r, g), rel_tol=1e-12)


# ----- Enterprise Value and EV/EBITDA ----------------------------------

def test_enterprise_value_known_value():
    """EV = 1000 equity + 400 debt - 50 cash = 1350."""
    ev = enterprise_value(market_equity=1000, market_debt=400, cash=50)
    assert math.isclose(ev, 1350.0, rel_tol=1e-12)


def test_ev_to_ebitda_known_value():
    """EV/EBITDA = 1350 / 150 = 9.0."""
    assert math.isclose(
        ev_to_ebitda(market_equity=1000, market_debt=400, ebitda=150, cash=50),
        9.0, rel_tol=1e-12,
    )


# ----- PEG --------------------------------------------------------------

def test_peg_ratio_known_value():
    """P/E = 18, g = 12% -> PEG = 18 / 12 = 1.5."""
    assert math.isclose(peg(pe_ratio=18, growth_pct_points=12),
                        1.5, rel_tol=1e-12)


def test_peg_rejects_non_positive_growth():
    with pytest.raises(ValueError):
        peg(pe_ratio=18, growth_pct_points=0)
    with pytest.raises(ValueError):
        peg(pe_ratio=18, growth_pct_points=-1)


# ----- Harmonic means and the HM <= GM <= AM inequality ---------------

def test_harmonic_mean_of_equal_values_equals_the_value():
    """HM(x, x, ..., x) = x."""
    assert math.isclose(simple_harmonic_mean([10, 10, 10, 10]), 10.0, rel_tol=1e-12)


def test_harmonic_mean_known_value():
    """HM(2, 4) = 2 / (1/2 + 1/4) = 2 / 0.75 = 8/3."""
    assert math.isclose(simple_harmonic_mean([2.0, 4.0]),
                        8.0 / 3.0, rel_tol=1e-12)


def test_harmonic_geometric_arithmetic_inequality():
    """HM <= GM <= AM for any positive numbers, strict unless all equal."""
    xs = [10.0, 20.0, 30.0, 40.0]
    hm = simple_harmonic_mean(xs)
    gm = statistics.geometric_mean(xs)
    am = statistics.fmean(xs)
    assert hm < gm < am


def test_weighted_hm_with_equal_weights_equals_simple_hm():
    """When all w_i = 1/N, weighted HM reduces to simple HM."""
    xs = [10.0, 20.0, 30.0]
    eq_w = [1.0, 1.0, 1.0]
    assert math.isclose(weighted_harmonic_mean(xs, eq_w),
                        simple_harmonic_mean(xs), rel_tol=1e-12)


def test_weighted_hm_normalises_weights():
    """Passing weights summing to anything > 0 is fine; the function
    normalises internally."""
    xs = [10.0, 20.0, 30.0]
    w1 = [1.0, 2.0, 3.0]
    w2 = [10.0, 20.0, 30.0]   # same proportions, scaled 10x
    assert math.isclose(weighted_harmonic_mean(xs, w1),
                        weighted_harmonic_mean(xs, w2), rel_tol=1e-12)


def test_harmonic_mean_correct_for_aggregating_multiples():
    """Classic example: two stocks with P/E 10 and 50.
    Simple average says PE_avg = 30.
    Harmonic mean (the right one for aggregating ratios) gives
        2 / (1/10 + 1/50) = 2 / 0.12 = 16.667.
    The arithmetic mean overweights the higher multiple."""
    am = statistics.fmean([10.0, 50.0])
    hm = simple_harmonic_mean([10.0, 50.0])
    assert math.isclose(am, 30.0, rel_tol=1e-12)
    assert math.isclose(hm, 100.0 / 6.0, rel_tol=1e-12)
    assert hm < am
