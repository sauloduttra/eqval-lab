# eqval-lab

An **equity valuation toolkit from first principles** in pure Python.
Covers the full CFA Level II *Equity Valuation* curriculum -- 7 modules,
**69/69 tests** verifying algebraic identities, every closed form
derived from its definition in the docstring, no black-box
dependencies (stdlib only; pytest just for the test suite).

```
$ pytest tests/
=========================== 69 passed in 0.12s ============================
```

## Why this exists

Equity valuation is a graveyard of formulas that *look* independent
but are actually nested algebraic restatements of two or three core
relationships:

  * `V = D_1 / (r - g)`  -- Gordon growth (with countless variants)
  * `V_0 = B_0 + PV(residual income)`  -- the book-plus-RI restatement
  * `FCFF`/`FCFE`        -- the cashflow-to-claim-holders identity

Every CFA Level II multiple, every DDM variant, every private-company
discount, can be derived from these three and tested by **checking
that the algebraic identity holds**.  That's the whole point of this
repo: each function is ~20-30 lines from the definition, and each
test is the identity that proves it -- not a comparison against
another library.

## The 7 modules

| Module | Topic | Headline functions |
|---|---|---|
| `returns.py` | Holding-period return, alpha (V vs P), expected return decomposition | `hpr`, `alpha`, `expected_holding_period_return` |
| `ddm.py` | Gordon, two-stage, three-stage, H-Model, implied return | `ggm`, `two_stage_ddm`, `three_stage_ddm`, `h_model`, `implied_required_return` |
| `pvgo.py` | Present value of growth opportunities | `pvgo`, `pvgo_from_fundamentals` |
| `fcf.py` | FCFF/FCFE from NI/CFO/EBIT/EBITDA — 5 paths must agree | `fcff_from_*`, `fcfe_from_*`, `compute_panel` |
| `ri_valuation.py` | Residual-income valuation + single-stage P/B closed form | `ri_valuation`, `justified_pb_ri`, `ri_value_single_stage` |
| `multiples.py` | Justified P/E lead/trail, P/B, P/S, Div Yield, EV/EBITDA, PEG, **harmonic means** | `justified_*`, `enterprise_value`, `ev_to_ebitda`, `peg`, `simple_harmonic_mean`, `weighted_harmonic_mean` |
| `private.py` | VC method, pre/post-money + dilution, DLOC/DLOM stacking, CCM, Excess Earnings | `vc_method`, `post_money`, `stacked_discount`, `capitalized_cash_flow`, `excess_earnings_method` |

## API in 30 seconds

```python
from eqval import (
    hpr, alpha,                                                  # returns
    ggm, two_stage_ddm, h_model,                                 # DDM
    pvgo, pvgo_from_fundamentals,                                # PVGO
    compute_panel,                                                # FCFF/FCFE all paths
    ri_value_single_stage, justified_pb_ri,                       # RI valuation
    justified_pe_leading, justified_pe_trailing, peg,             # multiples
    simple_harmonic_mean, weighted_harmonic_mean,                 # aggregating ratios
    vc_method, stacked_discount, capitalized_cash_flow,           # private
)

# Gordon Growth Model
print(ggm(d1=2.0, r=0.10, g=0.05))         # 40.0

# H-Model collapses to GGM when growth rates equal
print(h_model(d0=2.0, r=0.10, g_short=0.05, g_long=0.05, h_half_life=5))
# == ggm_from_d0(2.0, 0.10, 0.05)

# All 5 FCFF paths agree for a self-consistent firm
panel = compute_panel(net_income=119, ncc=100, dep=100, interest=30,
                      tax_rate=0.30, ebit=200, ebitda=300, cfo=199,
                      fc_inv=80, wc_inv=20, net_borrowing=10)
# panel.fcff_from_ni == panel.fcff_from_cfo == panel.fcff_from_ebit
#                   == panel.fcff_from_ebitda  (to FP precision)

# VC Method
vc = vc_method(investment=5.0, exit_earnings=4.0, exit_multiple=15.0,
               target_irr=0.40, years_to_exit=5)
print(vc.required_ownership_pct)             # ~44.8%

# DLOC + DLOM stacked correctly
print(stacked_discount(dloc=0.20, dlom=0.25))   # 0.40, NOT 0.45
```

## The algebraic identities we actually test

Each of the 69 tests is an **algebraic identity** the formula must
satisfy.  Highlights (full list in `tests/`):

### DDM
- GGM with `g = 0` collapses to the perpetuity `V = D / r`
- **H-Model with `g_short = g_long` collapses to GGM exactly** (the
  linear-decay bonus term vanishes)
- H-Model with `H = 0` collapses to GGM
- Two-stage with `n_short = 0` collapses to GGM at the long-run rate
- Implied required return: `r = D_1/P + g`, round-trips via GGM at `r`

### PVGO
- **PVGO = 0 when ROE = r** (every reinvested dollar has zero NPV,
  even though growth `g = b·ROE > 0`)
- PVGO > 0 when ROE > r (value-creating growth)
- PVGO < 0 when ROE < r (value-destroying growth)

### FCFF / FCFE
- **All four FCFF paths (NI, CFO, EBIT, EBITDA) agree to FP precision**
  when inputs come from a single consistent statement
- All three FCFE paths agree similarly
- Identity: `FCFE = FCFF − Int·(1−t) + Net Borrowing`

### Residual Income
- RI valuation reduces to book value when each period's RI is zero
- Single-stage P/B = (ROE − g) / (r − g)
- **ROE = r → P/B = 1** (firm earns exactly its cost of equity)
- `justified_pb_ri` and `justified_pb` (from `multiples`) agree

### Justified multiples
- **`trailing P/E = leading P/E · (1 + g)`** (exact, by definition)
- P/S = net margin × trailing P/E
- Justified Div Yield = r − g

### Harmonic mean
- HM of equal values = the value
- HM ≤ GM ≤ AM (strict whenever values differ)
- Aggregating P/E across two stocks (10 and 50): AM = 30 (wrong),
  HM = 16.67 (right answer for ratio aggregation)

### Private valuation
- `post = pre + investment`
- `required_ownership + founders_ownership = 1` by construction
- **`stacked_discount(20%, 25%) = 40%`** (not 45% — multiplicative, not additive)
- Excess Earnings: `total_value = tangible + intangible` decomposition adds up

## CFA worked examples

```bash
PYTHONPATH=. python examples/cfa_ddm_models.py     # GGM vs 2-stage vs 3-stage vs H
PYTHONPATH=. python examples/cfa_fcf_paths.py      # prove all FCFF paths agree
PYTHONPATH=. python examples/cfa_multiples.py      # justified multiples + harmonic mean
PYTHONPATH=. python examples/cfa_private_vc.py     # VC method + DLOC/DLOM + CCM + Excess Earnings
```

Example output from `cfa_ddm_models.py`:

```
  GGM (only g_long)              : $ 34.6667
  Two-stage  (5y g_hi -> g_lo)   : $ 56.1268
  Three-stage (5y hi + 5y decay) : $ 75.8412
  H-Model  (H = 5 yrs half-life) : $ 56.6667

  H-Model (g_short = g_long = 4%) : $ 34.6667
  GGM                              : $ 34.6667    <- identical
```

Example output from `cfa_multiples.py` showing why harmonic mean is the
right aggregator:

```
  Individual P/Es           : [10.0, 25.0, 40.0]
  Arithmetic mean           : 25.0000     <- WRONG aggregator
  Geometric mean            : 21.5443
  Simple harmonic mean      : 18.1818     <- correct (equal weight)
  Weighted harmonic mean    : 14.9254     <- correct (cap-weighted)
```

## Quick start

```bash
pip install -r requirements.txt       # just pytest
pytest tests/                         # 69 passed in ~0.1s
PYTHONPATH=. python examples/cfa_ddm_models.py
```

## What's intentionally NOT here yet

  * **v0.2.0** Empirical multi-factor regressions on real returns to
    estimate r (would use `tinystat`'s OLS as a dependency)
  * **v0.2.0 alt** Heston / Hull-White stochastic-vol intrinsic-value
    estimation (cross-link to `convexity-lab`'s Heston implementation)
  * **v0.3.0** Multi-period continuing-value with persistence factor
    omega already in the code but no closed-form CV helper yet
  * **v0.3.0 alt** Leveraged buyout (LBO) waterfall fed by `corpfin-lab`'s
    capital-structure module

## Related repos

  * [`tinystat`](https://github.com/sauloduttra/tinystat) -- stats
    toolkit; the OLS for empirical multi-factor models lives there.
  * [`corpfin-lab`](https://github.com/sauloduttra/corpfin-lab) --
    corporate finance toolkit covering WACC, MM, DuPont, M&A. The
    `cost_of_equity` module there provides the `r` that this repo
    uses as the required return.
  * [`convexity-lab`](https://github.com/sauloduttra/convexity-lab) --
    derivatives pricing; consumes the CAPM/cost-of-equity outputs
    that `corpfin-lab` produces and that `eqval-lab` plugs into DDMs.

Together the three CFA-aligned repos form a coherent stack:
**`corpfin-lab` provides `r` → `eqval-lab` discounts cashflows with `r`
to value the equity → `convexity-lab` prices derivatives on that
equity**.

## References

  * **Gordon, M. J. (1962).** *The Investment, Financing, and
    Valuation of the Corporation.*  Irwin.
  * **Fuller, R. J. & Hsia, C. (1984).** *A Simplified Common Stock
    Valuation Model.*  FAJ 40(5).  (The H-Model.)
  * **Ohlson, J. A. (1995).** *Earnings, Book Values, and Dividends
    in Equity Valuation.*  Contemporary Accounting Research 11(2).
  * **Damodaran, A.** *Investment Valuation* (3rd ed., Wiley, 2012).
    The reference book for justified multiples and private-company
    valuation.
  * **CFA Institute (2024).** *Level II Curriculum, Vol. 4: Equity
    Investments.*  Readings on free cash flow valuation, market-based
    valuation, residual income, and private-company valuation.
