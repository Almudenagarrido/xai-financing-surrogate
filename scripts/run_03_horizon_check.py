"""Check why total debt vanishes with a 40-year horizon: tariff inflation vs flat costs."""

import matplotlib.pyplot as plt
from pyomo.environ import SolverFactory, value

from xai_financing_surrogate.data import PROJECT_ROOT
from xai_financing_surrogate.model import build_model
from xai_financing_surrogate.plotting import BLUE, MUTED, ORANGE, apply_style
from xai_financing_surrogate.scenario import build_params

REFERENCE_DEAL = dict(
    pct_debt=0.8, cost_debt=0.08, equity_premium=0.08, grace_period=5,
    amortization_period=25, pct_grants=0.13, years_realisation=5, tariff_y1=0.15,
)
# Latest model version (v4c): every switch on
SWITCHES = dict(
    dividends=True, cash_carryover=True, wc_cash_sign=True,
    existing_network=True, capex_cap=True, pay_legacy_return=True,
)


def solve(n_periods, inflated_tariff=True):
    params = build_params(**REFERENCE_DEAL, n_periods=n_periods)
    if not inflated_tariff:
        # Same first-year tariff, kept constant (everything in real terms)
        params["TARIFF"] = {t: REFERENCE_DEAL["tariff_y1"] for t in range(n_periods)}
    model = build_model(**params, **SWITCHES, big_m=1e5)
    SolverFactory("appsi_highs").solve(model)
    return model


def series(model, name):
    return [value(getattr(model, name)[t]) for t in model.T]


if __name__ == "__main__":
    runs = {
        "12 years, tariff with inflation": solve(12),
        "40 years, tariff with inflation": solve(40),
        "40 years, constant tariff": solve(40, inflated_tariff=False),
    }

    for label, model in runs.items():
        income, acos = series(model, "tariff_income"), series(model, "acofservice")
        surplus_years = [t for t in model.T if income[t] > acos[t] + 1e-6]
        first = surplus_years[0] if surplus_years else "never"
        print(f"{label:<34} total debt {value(model.obj):7.1f} | "
              f"tariff income > ACoS from year {first} | "
              f"service margin last year {series(model, 'service_margin')[-1]:7.1f}")

    # Figure: tariff income vs cost of service, and where the investment goes
    apply_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
    inflated, constant = runs["40 years, tariff with inflation"], runs["40 years, constant tariff"]

    ax1.plot(series(inflated, "tariff_income"), color=BLUE, label="Tariff income")
    ax1.plot(series(inflated, "acofservice"), color=ORANGE, label="Allowed cost of service (ACoS)")
    ax1.set(title="40 years, tariff with inflation", xlabel="Year", ylabel="M$")
    ax1.legend(frameon=False)

    ax2.plot(series(inflated, "capex_data"), color=BLUE, label="Tariff with inflation")
    ax2.plot(series(constant, "capex_data"), color=MUTED, label="Constant tariff")
    ax2.set(title="New investment per year (40 years)", xlabel="Year", ylabel="M$")
    ax2.legend(frameon=False)

    fig.tight_layout()
    out = PROJECT_ROOT / "figures" / "horizon_inflation_check.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=150)
    print(f"Figure saved to {out}")