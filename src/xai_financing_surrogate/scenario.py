from . import rwanda_inputs as CASE
from .model import make_capex_data, make_k1_k2

N_PERIODS = CASE.N_PERIODS
DATA_YEARS = CASE.DATA_YEARS

# Final model version (v4c): every change of the model audit switched on
FINAL_SWITCHES = dict(
    dividends=True, cash_carryover=True, wc_cash_sign=True,
    existing_network=True, capex_cap=True, exclude_legacy_return=True,
)


def extend(values: list, n_periods: int, growth_pct: float = 0.0) -> list:
    """Extend a yearly series beyond the data years at a constant growth rate."""
    growth = 1 + growth_pct / 100
    extra = [values[-1] * growth ** k for k in range(1, n_periods - len(values) + 1)]
    return list(values) + extra


def fixed_params(n_periods: int = N_PERIODS) -> dict:
    """Case inputs that are not negotiated."""
    # Regressions and total capex come from the data years; capex scales with the horizon
    demand_base, k1, k2 = make_k1_k2(CASE.TECHNO, DATA_YEARS)
    capex_total = make_capex_data(CASE.TECHNO, DATA_YEARS) * n_periods / DATA_YEARS
    return {
        'capex_total':          capex_total,
        'demand_base':          demand_base,
        'K1':                   k1,
        'K2':                   k2,
        'rab_t0':               demand_base / k1,   # existing network sized to serve the base demand
        'cost_upstream_data':   dict(enumerate(extend(CASE.UPSTREAM, n_periods, CASE.UPSTREAM_GROWTH))),
        'ntlosses_data':        {t: v / 100 for t, v in enumerate(extend(CASE.NTL, n_periods))},
        'days_receivable_data': dict(enumerate(extend(CASE.DAYS_REC, n_periods))),
        'days_payable_data':    dict(enumerate(extend(CASE.DAYS_PAY, n_periods))),
        'TAXRATE':              CASE.TAX_RATE / 100,
        'N_PERIODS':            n_periods,
    }


def tariff_path(tariff_y1: float, n_periods: int = N_PERIODS) -> dict:
    """Tariff grows with inflation from its first-year value."""
    growth = 1 + CASE.INFLATION / 100
    return {t: tariff_y1 * growth ** t for t in range(n_periods)}


def build_params(
    pct_debt: float,
    cost_debt: float,
    equity_premium: float,
    grace_period: int,
    amortization_period: int,
    pct_grants: float,
    years_realisation: int,
    tariff_y1: float,
    n_periods: int = N_PERIODS,
) -> dict:
    """Full parameter set for build_model from the 8 negotiation inputs."""
    return fixed_params(n_periods) | {
        'pct_debt':            pct_debt,
        'pct_equity':          1 - pct_debt,
        'cost_debt':           cost_debt,
        'cost_equity':         cost_debt + equity_premium,
        'grace_period':        grace_period,
        'amortization_period': amortization_period,
        'pct_grants':          pct_grants,
        'years_realisation':   years_realisation,
        'TARIFF':              tariff_path(tariff_y1, n_periods),
    }