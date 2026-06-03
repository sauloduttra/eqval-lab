"""Tests for PVGO and the 5-path FCF identity."""
from __future__ import annotations

import math

import pytest

from eqval import (
    compute_panel,
    fcfe_from_cfo,
    fcfe_from_fcff,
    fcfe_from_ni,
    fcff_from_cfo,
    fcff_from_ebit,
    fcff_from_ebitda,
    fcff_from_ni,
    pvgo,
    pvgo_from_fundamentals,
    value_with_pvgo,
)


# ----- PVGO -----------------------------------------------------------

def test_pvgo_zero_when_price_equals_no_growth_value():
    """If P_0 = E_1 / r, the firm is being priced as a pure perpetuity
    on next-year earnings -> no value being assigned to growth."""
    r, e1 = 0.10, 5.0
    p = e1 / r          # = 50
    res = pvgo(price=p, forward_eps=e1, required_return=r)
    assert math.isclose(res.pvgo, 0.0, abs_tol=1e-12)
    assert math.isclose(res.no_growth_value, 50.0, rel_tol=1e-12)


def test_pvgo_positive_when_market_pays_premium_over_perpetuity():
    """Price > E_1/r means the market is assigning positive value to growth."""
    res = pvgo(price=80, forward_eps=5, required_return=0.10)
    assert res.pvgo > 0
    assert math.isclose(res.pvgo, 80 - 50, rel_tol=1e-12)
    assert math.isclose(res.pvgo_fraction, 30/80, rel_tol=1e-12)


def test_pvgo_round_trip_via_value_with_pvgo():
    """value_with_pvgo(no_growth_value, PVGO) must reproduce the original price."""
    r, e1, P = 0.10, 5.0, 80.0
    res = pvgo(price=P, forward_eps=e1, required_return=r)
    assert math.isclose(value_with_pvgo(res.no_growth_value, res.pvgo),
                        P, rel_tol=1e-12)


def test_pvgo_zero_when_reinvesting_at_required_return():
    """If ROE = r, each retained dollar has NPV exactly 0 -> PVGO is 0
    even though growth g = b*ROE > 0.  Classic CFA L2 trap."""
    e1, r, roe, b = 5.0, 0.10, 0.10, 0.40
    pv = pvgo_from_fundamentals(e1=e1, r=r, roe=roe, b=b)
    assert math.isclose(pv, 0.0, abs_tol=1e-12)


def test_pvgo_positive_when_reinvesting_above_required_return():
    """ROE > r means positive NPV per retained dollar -> PVGO > 0."""
    pv = pvgo_from_fundamentals(e1=5.0, r=0.10, roe=0.15, b=0.40)
    assert pv > 0


def test_pvgo_negative_when_reinvesting_below_required_return():
    """ROE < r means VALUE-DESTROYING growth -> negative PVGO.

    The firm would be more valuable as a pure dividend-payer."""
    pv = pvgo_from_fundamentals(e1=5.0, r=0.10, roe=0.05, b=0.40)
    assert pv < 0


# ----- FCF: 5-path identity ------------------------------------------

def test_all_fcff_paths_agree_for_self_consistent_firm():
    """Synthetic firm with EBIT-consistent inputs.  All 4 FCFF paths
    must return the same number to floating-point precision.

    Setup (in $M, 1-period snapshot):
      Sales       = 1000   (not used directly)
      EBITDA      =  300
      Dep         =  100  -> EBIT = 200
      Int         =   30   (interest expense)
      EBT         =  170   (= EBIT - Int)
      Tax rate    =   30%
      Tax         =   51   (= 0.3 * 170)
      NI          =  119   (= EBT - tax)
      NCC         =  100   (= Dep, no other non-cash items)
      WCInv       =   20
      FCInv       =   80
      Net borrowing = 10
      CFO = NI + NCC - WCInv = 119 + 100 - 20 = 199
    """
    inputs = dict(
        net_income=119.0,
        ncc=100.0,
        dep=100.0,
        interest=30.0,
        tax_rate=0.30,
        ebit=200.0,
        ebitda=300.0,
        cfo=199.0,
        fc_inv=80.0,
        wc_inv=20.0,
        net_borrowing=10.0,
    )
    panel = compute_panel(**inputs)
    # All four FCFF paths agree exactly
    vals = [panel.fcff_from_ni, panel.fcff_from_cfo,
            panel.fcff_from_ebit, panel.fcff_from_ebitda]
    for a, b in zip(vals[:-1], vals[1:]):
        assert math.isclose(a, b, rel_tol=1e-12)


def test_all_fcfe_paths_agree_for_self_consistent_firm():
    """Same firm, FCFE paths must agree."""
    inputs = dict(
        net_income=119.0, ncc=100.0, dep=100.0,
        interest=30.0, tax_rate=0.30, ebit=200.0,
        ebitda=300.0, cfo=199.0, fc_inv=80.0, wc_inv=20.0,
        net_borrowing=10.0,
    )
    panel = compute_panel(**inputs)
    a, b, c = panel.fcfe_from_fcff, panel.fcfe_from_ni, panel.fcfe_from_cfo
    assert math.isclose(a, b, rel_tol=1e-12)
    assert math.isclose(b, c, rel_tol=1e-12)


def test_fcfe_equals_fcff_minus_after_tax_interest_plus_borrowing():
    """The defining identity:  FCFE = FCFF - Int*(1-t) + Borrowing."""
    fcff = 100.0
    int_, t, borr = 30.0, 0.30, 10.0
    fcfe = fcfe_from_fcff(fcff=fcff, interest=int_, tax_rate=t,
                          net_borrowing=borr)
    # 100 - 30*0.7 + 10 = 100 - 21 + 10 = 89
    assert math.isclose(fcfe, 89.0, rel_tol=1e-12)


def test_fcff_ebit_vs_ebitda_paths_agree_algebraically():
    """A direct test that the two BIT paths give the same answer
    independent of compute_panel: EBITDA*(1-t) + Dep*t == EBIT*(1-t) + Dep
    requires EBITDA = EBIT + Dep, which is the definition.  Let's
    verify with explicit numbers."""
    ebit = 200.0
    dep  = 100.0
    ebitda = ebit + dep            # by definition
    t = 0.30
    fc, wc = 80.0, 20.0
    a = fcff_from_ebit  (ebit=ebit,     tax_rate=t, dep=dep, fc_inv=fc, wc_inv=wc)
    b = fcff_from_ebitda(ebitda=ebitda, tax_rate=t, dep=dep, fc_inv=fc, wc_inv=wc)
    assert math.isclose(a, b, rel_tol=1e-12)
