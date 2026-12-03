"""Check whether the cost-of-debt paradox survives once grants earn no regulated return.

Sweeps the cost of debt of the reference deal with the final model (v4d) and with
the grant fix on top (v4e), and saves the comparison as a figure.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from pyomo.environ import SolverFactory, value

from xai_financing_surrogate.model import build_model
from xai_financing_surrogate.scenario import FINAL_SWITCHES, build_params

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REFERENCE_DEAL = dict(
    pct_debt=0.8, cost_debt=0.08, equity_premium=0.08, grace_period=5,
    amortization_period=25, pct_grants=0.13, years_realisation=5, tariff_y1=0.15,
)

VERSIONS = {
    "v4d (grants earn the WACC)": FINAL_SWITCHES,
    "v4e (grants earn no return)": FINAL_SWITCHES | {"exclude_grant_return": True},
}

COSTS_OF_DEBT = np.round(np.arange(0.02, 0.151, 0.01), 2)


def solve_total_debt(deal, switches):
    model = build_model(**build_params(**deal), **switches)
    SolverFactory("appsi_highs").solve(model)
    return value(model.obj)


if __name__ == "__main__":
    results = {name: [] for name in VERSIONS}

    print(f"{'cost of debt':<14}" + "".join(f"{name:>30}" for name in VERSIONS))
    for cost in COSTS_OF_DEBT:
        deal = REFERENCE_DEAL | {"cost_debt": cost}
        row = []
        for name, switches in VERSIONS.items():
            debt = solve_total_debt(deal, switches)
            results[name].append(debt)
            row.append(debt)
        print(f"{cost:<14.2f}" + "".join(f"{debt:>30.1f}" for debt in row))

    fig, ax = plt.subplots(figsize=(6, 4))
    for (name, debts), color in zip(results.items(), ["grey", "tab:blue"]):
        ax.plot(COSTS_OF_DEBT * 100, debts, marker="o", color=color, label=name)
    ax.set_xlabel("Cost of debt (%)")
    ax.set_ylabel("Total debt (M$)")
    ax.set_title("Reference deal: cost of debt sweep in Pyomo")
    ax.legend()
    fig.tight_layout()

    output = PROJECT_ROOT / "figures" / "grant_return_check.png"
    fig.savefig(output, dpi=200, bbox_inches="tight")
    print(f"\nFigure saved to {output}")