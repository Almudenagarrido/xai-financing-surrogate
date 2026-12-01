"""Solve the TFG baseline case with every model version (cumulative switches)."""

from pyomo.environ import SolverFactory, value

from xai_financing_surrogate.model import build_model
from xai_financing_surrogate.scenario import build_params

TFG_CASE = dict(
    pct_debt=0.8, cost_debt=0.08, equity_premium=0.08, grace_period=5,
    amortization_period=25, pct_grants=0.13, years_realisation=5, tariff_y1=0.15,
)

# Each version switches on one more change on top of the previous one
SWITCHES = [
    ("v1 dividends", "dividends"),
    ("v2 cash carryover", "cash_carryover"),
    ("v3 working capital sign", "wc_cash_sign"),
    ("v4a existing network", "existing_network"),
    ("v4b capex cap", "capex_cap"),
    ("v4c legacy return", "pay_legacy_return"),
]


def solve_total_debt(flags):
    model = build_model(**build_params(**TFG_CASE), **flags)
    SolverFactory("appsi_highs").solve(model)
    return value(model.obj)


if __name__ == "__main__":
    flags = {}
    print(f"{'v0 original model':<26} {solve_total_debt(flags):8.1f}")
    for name, switch in SWITCHES:
        flags[switch] = True
        print(f"{name:<26} {solve_total_debt(flags):8.1f}")

    # Does the cash carryover matter once investment is capped?
    flags["cash_carryover"] = False
    print(f"{'v4c without carryover':<26} {solve_total_debt(flags):8.1f}")