"""Solve the Reference deal with every model version (cumulative switches)."""

from pyomo.environ import SolverFactory, value

from xai_financing_surrogate.model import build_model
from xai_financing_surrogate.scenario import build_params

REFERENCE_DEAL = dict(
    pct_debt=0.8, cost_debt=0.08, equity_premium=0.08, grace_period=5,
    amortization_period=25, pct_grants=0.13, years_realisation=5, tariff_y1=0.15,
)

# Each version changes some switches on top of the previous one
VERSIONS = [
    ("v1 dividends", {"dividends": True}),
    ("v2 cash carryover", {"cash_carryover": True}),
    ("v3 working capital sign", {"wc_cash_sign": True}),
    ("v4a existing network", {"existing_network": True}),
    ("v4b capex cap", {"capex_cap": True}),
    ("v4c legacy return paid out", {"pay_legacy_return": True}),
    ("v4d no return on legacy", {"pay_legacy_return": False, "exclude_legacy_return": True}),
    ("v4e no return on grants", {"pay_legacy_return": False, "exclude_legacy_return": True, "exclude_grant_return": True}),
]


def solve_total_debt(flags):
    model = build_model(**build_params(**REFERENCE_DEAL), **flags)
    SolverFactory("appsi_highs").solve(model)
    return value(model.obj)


if __name__ == "__main__":
    flags = {}
    print(f"{'v0 original model':<28} {solve_total_debt(flags):8.1f}")
    for name, changes in VERSIONS:
        flags.update(changes)
        print(f"{name:<28} {solve_total_debt(flags):8.1f}")