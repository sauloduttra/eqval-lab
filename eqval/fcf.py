"""Free Cash Flow: FCFF and FCFE via FIVE different paths.

The CFA Level II reading lists multiple ways to arrive at the same
FCFF (Free Cash Flow to the Firm) and FCFE (Free Cash Flow to Equity)
number, depending on which line you start from in the financials.
They MUST all produce the same answer when fed consistent inputs;
that algebraic identity is what the tests verify.

Symbols
-------

  NI         net income
  NCC        non-cash charges (typically Dep + Amort)
  Int        interest expense
  t          marginal corporate tax rate
  FCInv      fixed capital investment (capex - sale of fixed assets)
  WCInv      working-capital investment (Delta non-cash WC)
  CFO        cash flow from operations
  Borrowing  net new borrowing
                = new debt issued - debt repaid
  EBIT, EBITDA, Dep   the usual

The five canonical formulas:

    FCFF = NI    + NCC + Int*(1-t) - FCInv - WCInv          # from NI
    FCFF = CFO         + Int*(1-t) - FCInv                  # from CFO  (WCInv already in CFO)
    FCFF = EBIT*(1-t)  + Dep       - FCInv - WCInv          # from EBIT
    FCFF = EBITDA*(1-t) + Dep*t    - FCInv - WCInv          # from EBITDA
    FCFF = sum_components (the statement-of-cash-flows path)

    FCFE = FCFF - Int*(1-t) + Borrowing                     # from FCFF
    FCFE = NI   + NCC       - FCInv - WCInv + Borrowing     # from NI
    FCFE = CFO  - FCInv     + Borrowing                     # from CFO

Note: in the EBITDA path the term `Dep * t` is the *tax shield* on
depreciation that was implicitly removed when we took (1-t) on
EBITDA -- restoring it gives the after-tax cashflow correctly.

When the inputs are derived consistently from a single
income-and-cashflow statement, all paths must agree EXACTLY (no
algebraic approximation, just bookkeeping rearrangements).  Test suite:
build a synthetic firm and verify all five FCFF computations are equal
to floating-point precision.
"""
from __future__ import annotations

from dataclasses import dataclass


# ---------------------------------------------------------------------------
#  FCFF -- five paths
# ---------------------------------------------------------------------------

def fcff_from_ni(net_income: float, ncc: float, interest: float,
                 tax_rate: float, fc_inv: float, wc_inv: float) -> float:
    """FCFF = NI + NCC + Int*(1-t) - FCInv - WCInv."""
    return net_income + ncc + interest * (1.0 - tax_rate) - fc_inv - wc_inv


def fcff_from_cfo(cfo: float, interest: float, tax_rate: float,
                  fc_inv: float) -> float:
    """FCFF = CFO + Int*(1-t) - FCInv.

    CFO already contains NI + NCC - WCInv, so WCInv does NOT appear
    explicitly here.
    """
    return cfo + interest * (1.0 - tax_rate) - fc_inv


def fcff_from_ebit(ebit: float, tax_rate: float, dep: float,
                   fc_inv: float, wc_inv: float) -> float:
    """FCFF = EBIT*(1-t) + Dep - FCInv - WCInv.

    Uses Dep instead of NCC because the EBIT path doesn't include
    amortisation of intangibles separately."""
    return ebit * (1.0 - tax_rate) + dep - fc_inv - wc_inv


def fcff_from_ebitda(ebitda: float, tax_rate: float, dep: float,
                     fc_inv: float, wc_inv: float) -> float:
    """FCFF = EBITDA*(1-t) + Dep*t - FCInv - WCInv.

    The Dep*t term restores the depreciation tax shield that
    EBITDA*(1-t) implicitly stripped off."""
    return ebitda * (1.0 - tax_rate) + dep * tax_rate - fc_inv - wc_inv


# ---------------------------------------------------------------------------
#  FCFE -- two main paths
# ---------------------------------------------------------------------------

def fcfe_from_fcff(fcff: float, interest: float, tax_rate: float,
                   net_borrowing: float) -> float:
    """FCFE = FCFF - Int*(1-t) + Borrowing.

    Subtract after-tax interest (debt's share of FCFF) and add net new
    debt issuance to arrive at the cashflow available to equity."""
    return fcff - interest * (1.0 - tax_rate) + net_borrowing


def fcfe_from_ni(net_income: float, ncc: float, fc_inv: float,
                 wc_inv: float, net_borrowing: float) -> float:
    """FCFE = NI + NCC - FCInv - WCInv + Borrowing."""
    return net_income + ncc - fc_inv - wc_inv + net_borrowing


def fcfe_from_cfo(cfo: float, fc_inv: float, net_borrowing: float) -> float:
    """FCFE = CFO - FCInv + Borrowing."""
    return cfo - fc_inv + net_borrowing


# ---------------------------------------------------------------------------
#  Bundle: full panel of FCFF/FCFE outputs for cross-checking
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FCFPanel:
    """All paths to FCFF and FCFE, computed from the same input set.
    For a self-consistent firm, all the `*_fcff_*` fields must be
    equal and all the `*_fcfe_*` fields must be equal."""
    fcff_from_ni:     float
    fcff_from_cfo:    float
    fcff_from_ebit:   float
    fcff_from_ebitda: float
    fcfe_from_fcff:   float
    fcfe_from_ni:     float
    fcfe_from_cfo:    float


def compute_panel(*, net_income: float, ncc: float, dep: float,
                  interest: float, tax_rate: float,
                  ebit: float, ebitda: float, cfo: float,
                  fc_inv: float, wc_inv: float,
                  net_borrowing: float) -> FCFPanel:
    """Compute FCFF/FCFE via all available paths and return the panel.

    Used for the headline cross-path identity test.
    """
    fcff_a = fcff_from_ni    (net_income, ncc,    interest, tax_rate, fc_inv, wc_inv)
    fcff_b = fcff_from_cfo   (cfo,                interest, tax_rate, fc_inv)
    fcff_c = fcff_from_ebit  (ebit,   tax_rate, dep,        fc_inv, wc_inv)
    fcff_d = fcff_from_ebitda(ebitda, tax_rate, dep,        fc_inv, wc_inv)
    fcfe_a = fcfe_from_fcff(fcff_a, interest, tax_rate, net_borrowing)
    fcfe_b = fcfe_from_ni  (net_income, ncc, fc_inv, wc_inv, net_borrowing)
    fcfe_c = fcfe_from_cfo (cfo, fc_inv, net_borrowing)
    return FCFPanel(
        fcff_from_ni=fcff_a, fcff_from_cfo=fcff_b,
        fcff_from_ebit=fcff_c, fcff_from_ebitda=fcff_d,
        fcfe_from_fcff=fcfe_a, fcfe_from_ni=fcfe_b, fcfe_from_cfo=fcfe_c,
    )
