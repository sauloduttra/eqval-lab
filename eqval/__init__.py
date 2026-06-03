"""eqval: equity valuation toolkit from first principles."""
from eqval.returns import (
    ExpectedReturn,
    HPRComponents,
    alpha,
    expected_holding_period_return,
    hpr,
)
from eqval.ddm import (
    ImpliedReturn,
    discrete_ddm,
    ggm,
    ggm_from_d0,
    h_model,
    implied_required_return,
    three_stage_ddm,
    two_stage_ddm,
)
from eqval.pvgo import (
    PVGOResult,
    pvgo,
    pvgo_from_fundamentals,
    value_with_pvgo,
)
from eqval.fcf import (
    FCFPanel,
    compute_panel,
    fcfe_from_cfo,
    fcfe_from_fcff,
    fcfe_from_ni,
    fcff_from_cfo,
    fcff_from_ebit,
    fcff_from_ebitda,
    fcff_from_ni,
)
from eqval.ri_valuation import (
    justified_pb_ri,
    residual_income,
    ri_valuation,
    ri_value_single_stage,
)
from eqval.multiples import (
    JustifiedMultiples,
    enterprise_value,
    ev_to_ebitda,
    justified_dividend_yield,
    justified_multiples,
    justified_pb,
    justified_pe_leading,
    justified_pe_trailing,
    justified_ps,
    peg,
    simple_harmonic_mean,
    weighted_harmonic_mean,
)
from eqval.private import (
    ExcessEarningsResult,
    VCResult,
    apply_private_discounts,
    capitalized_cash_flow,
    dilution_from_round,
    excess_earnings_method,
    post_money,
    stacked_discount,
    stacked_founder_ownership,
    vc_method,
)

__version__ = "0.1.0"
