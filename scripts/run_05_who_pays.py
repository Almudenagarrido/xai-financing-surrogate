"""Who pays the reference deal as the tariff changes: consumers, government, and the debt.

Sweeps the year-1 tariff of the reference deal with the final model (v4d), adds up
over the horizon what consumers pay through the tariff and what the government pays
through subsidies, and saves the comparison as a figure.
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

TARIFFS = np.round(np.arange(0.08, 0.251, 0.01), 2)

BLUE = "#2A78D6"
ORANGE = "#EB6834"


def solve_who_pays(deal):
    model = build_model(**build_params(**deal), **FINAL_SWITCHES)
    SolverFactory("appsi_highs").solve(model)
    consumers = sum(value(model.tariff_income[t]) for t in model.T)
    government = sum(value(model.lt_subsidies[t]) for t in model.T)
    return consumers, government, value(model.obj)


if __name__ == "__main__":
    consumers, government, debts = [], [], []

    print(f"{'tariff':<8}{'consumers':>12}{'government':>12}{'debt':>10}")
    for tariff in TARIFFS:
        c, g, d = solve_who_pays(REFERENCE_DEAL | {"tariff_y1": tariff})
        consumers.append(c)
        government.append(g)
        debts.append(d)
        print(f"{tariff:<8.2f}{c:>12.1f}{g:>12.1f}{d:>10.1f}")

    fig, ax = plt.subplots(figsize=(5, 3.6))
    ax.bar(TARIFFS, consumers, width=0.008, color=BLUE, label="Consumers (tariff)")
    ax.bar(TARIFFS, government, width=0.008, bottom=consumers, color=ORANGE,
           label="Government (subsidies)")
    ax.plot(TARIFFS, debts, color="black", marker="o", markersize=4, label="Total debt")
    ax.set_xlabel("Year-1 tariff")
    ax.set_ylabel("M$ over the horizon")
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.13), ncol=3)
    ax.set_xticks(np.arange(0.08, 0.26, 0.04))
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()

    output = PROJECT_ROOT / "figures" / "who_pays.png"
    fig.savefig(output, dpi=200, bbox_inches="tight")
    print(f"\nFigure saved to {output}")