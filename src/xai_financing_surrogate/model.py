from pyomo.environ import (
    ConcreteModel, Set, Param, Var, Objective, Constraint,
    NonNegativeReals, Reals, Binary, minimize, SolverFactory, value
)

N_PERIODS = 10


def build_model(
    pct_debt: float,
    pct_equity: float,
    cost_debt: float,
    cost_equity: float,
    grace_period: int,
    amortization_period: int,
    capex_total: float = 0.0,
    cost_upstream_data: dict[int, float] | None = None,
    years_realisation: int = 8,
    ntlosses_data: dict[int, float] | None = None,
    days_receivable_data: dict[int, float] | None = None,
    days_payable_data: dict[int, float] | None = None,
    K1: float = 0.5,
    K2: float = 0.3,
    demand_base: float = 0.0,
    TARIFF: dict | None = None,
    TAXRATE: float = 0.25,
    pct_grants: float = 0.2,
    N_DEPREC: int = 20,
    N_PERIODS: int = 10,
    big_m: float = 1e4,
    dividends: bool = False,
    cash_carryover: bool = False,
    wc_cash_sign: bool = False,
    existing_network: bool = False,
    rab_t0: float = 1000.0,
    capex_cap: bool = False,
    capex_rab: float = 0.3,
    pay_legacy_return: bool = False,
    exclude_legacy_return: bool = False,
    exclude_grant_return: bool = False,
):

    ntlosses_data        = ntlosses_data        or {t: 0.05 for t in range(N_PERIODS)}
    days_receivable_data = days_receivable_data or {t: 30.0 for t in range(N_PERIODS)}
    days_payable_data    = days_payable_data    or {t: 30.0 for t in range(N_PERIODS)}
    cost_upstream_data   = cost_upstream_data   or {t:  0.0 for t in range(N_PERIODS)}
    realisation_periods = set(range(years_realisation))
    TARIFF = TARIFF or {t: 0.0 for t in range(N_PERIODS)}
    # Change 4a: value of the network that already exists at t = 0 (0 = greenfield, as in v0)
    rab_start = rab_t0 if existing_network else 0.0
 
    model = ConcreteModel()
 
    # ------------------ SETS -----------------------
    model.T = Set(initialize=range(N_PERIODS), ordered=True)
    first_t = 0
 
    # ------------------ PARAMETERS -----------------------
    model.capex_total = Param(initialize=capex_total, mutable=True)
    model.cost_upstream_data = Param(model.T, initialize=cost_upstream_data, mutable=True)
 
    model.K1 = Param(initialize=K1, mutable=True)
    model.K2 = Param(initialize=K2, mutable=True)
    model.NTLOSSES        = Param(model.T, initialize=ntlosses_data,        mutable=True)
    model.DAYS_PAYABLE    = Param(model.T, initialize=days_payable_data,    mutable=True)
    model.DAYS_RECEIVABLE = Param(model.T, initialize=days_receivable_data, mutable=True)
    model.TAXRATE = Param(initialize=TAXRATE, mutable=True)
    model.pct_grants = Param(initialize=pct_grants, mutable=True)
    model.N_DEPREC = Param(initialize=N_DEPREC, mutable=True)
    model.T1 = Param(initialize=grace_period, mutable=True)
    model.T2 = Param(initialize=amortization_period, mutable=True)
    model.COST_OF_DEBT = Param(initialize=cost_debt, mutable=True)
    model.COST_OF_EQUITY = Param(initialize=cost_equity, mutable=True)
 
    wacc_value = cost_equity * pct_equity + cost_debt * pct_debt
    model.WACC = Param(initialize=wacc_value, mutable=True)
 
    # ------------------ VARIABLES -----------------------
    model.tariff_income = Var(model.T, within=NonNegativeReals)
    model.grants = Var(model.T, within=NonNegativeReals)
    model.lt_subsidies = Var(model.T, within=NonNegativeReals)
    model.revenues = Var(model.T, within=Reals)
 
    model.upstream = Var(model.T, within=NonNegativeReals)
    model.opex = Var(model.T, within=NonNegativeReals)
    model.provisions = Var(model.T, within=NonNegativeReals)
    model.costs = Var(model.T, within=NonNegativeReals)
 
    model.capex_data = Var(model.T, within=NonNegativeReals)
    model.rab = Var(model.T, within=NonNegativeReals)
    if exclude_grant_return:
        model.grant_rab = Var(model.T, within=NonNegativeReals)
    if existing_network:
        model.capex_repo = Var(model.T, within=NonNegativeReals)
    model.wc = Var(model.T, within=Reals)
    model.dwc = Var(model.T, within=Reals)
    model.treceivables = Var(model.T, within=NonNegativeReals)
    model.tpayables = Var(model.T, within=NonNegativeReals)
    model.da = Var(model.T, within=NonNegativeReals)
    model.taxes = Var(model.T, within=NonNegativeReals)
    model.cum = Var(model.T, within=NonNegativeReals)
 
    model.acofservice = Var(model.T, within=NonNegativeReals)
 
    model.ebitda = Var(model.T, within=Reals)
    model.ebit = Var(model.T, within=Reals)
    model.ebt = Var(model.T, within=Reals)
    model.financial_expenses = Var(model.T, within=NonNegativeReals)
    model.debt = Var(model.T, within=NonNegativeReals)

    model.cash_flow    = Var(model.T, within=Reals)
    model.repay        = Var(model.T, within=NonNegativeReals)
    model.equity       = Var(model.T, within=NonNegativeReals)
    model.ebt_cum      = Var(model.T, within=Reals)
    model.profit       = Var(model.T, within=NonNegativeReals)
    model.loss         = Var(model.T, within=NonNegativeReals)
    model.loss_used    = Var(model.T, within=NonNegativeReals)
    model.p_or_l       = Var(model.T, within=Binary)
    model.tax_or_cum   = Var(model.T, within=Binary)
    model.taxable      = Var(model.T, within=NonNegativeReals)
    model.service_margin = Var(model.T, within=NonNegativeReals)
    model.sub_or_mar   = Var(model.T, within=Binary)
    model.cash_available = Var(model.T, within=Reals)
    if cash_carryover:
        model.cash_balance = Var(model.T, within=NonNegativeReals)

    if dividends:
        model.dividend      = Var(model.T, within=NonNegativeReals)
        model.cash_positive = Var(model.T, within=NonNegativeReals)
        model.cash_negative = Var(model.T, within=NonNegativeReals)
        model.has_cash      = Var(model.T, within=Binary)
 
    # -------------- OBJECTIVE FUNCTION -------------------
    def obj_rule(m):
        return sum(m.debt[t] for t in m.T)
    model.obj = Objective(rule=obj_rule, sense=minimize)
 
    # ----------------- CONSTRAINTS ----------------------
    def revenues_rule(m, t):
        return m.tariff_income[t] + m.grants[t] + m.lt_subsidies[t] == m.revenues[t]
    model.c_revenues = Constraint(model.T, rule=revenues_rule)

    def tariff_income_rule(m, t):
        accumulated_capex = sum(
            m.capex_data[tt] for tt in m.T if tt <= t
        )
        return m.tariff_income[t] == TARIFF[t] * (demand_base + m.K1 * accumulated_capex)
    model.c_tariff_income = Constraint(model.T, rule=tariff_income_rule)
 
    def grants_rule(m, t):
        if t == first_t or t in realisation_periods:
            return m.grants[t] == m.pct_grants * m.capex_data[t]
        return m.grants[t] == 0
    model.c_grants = Constraint(model.T, rule=grants_rule)
 
    def lt_subsidies_rule(m, t):
        return m.lt_subsidies[t] == m.acofservice[t] - m.tariff_income[t] + m.service_margin[t]
    model.c_lt_subsidies = Constraint(model.T, rule=lt_subsidies_rule)

    def sub_or_mar_1_rule(m, t):
        return m.lt_subsidies[t] <= big_m * m.sub_or_mar[t]
    model.c_sub_or_mar_1 = Constraint(model.T, rule=sub_or_mar_1_rule)

    def sub_or_mar_2_rule(m, t):
        return m.service_margin[t] <= big_m * (1 - m.sub_or_mar[t])
    model.c_sub_or_mar_2 = Constraint(model.T, rule=sub_or_mar_2_rule)
 
    def costs_rule(m, t):
        return m.upstream[t] + m.opex[t] + m.provisions[t] == m.costs[t]
    model.c_costs = Constraint(model.T, rule=costs_rule)

    def upstream_rule(m, t):
        accumulated_capex = sum(
            m.capex_data[tt] for tt in m.T if tt <= t
        )
        return m.upstream[t] == m.cost_upstream_data[t] * (demand_base + m.K1 * accumulated_capex)
    model.c_upstream = Constraint(model.T, rule=upstream_rule)
 
    def opex_rule(m, t):
        accumulated_capex = sum(
            m.capex_data[tt] for tt in m.T if tt <= t
        )
        return m.opex[t] == m.K2 * (demand_base + m.K1 * accumulated_capex)
    model.c_opex = Constraint(model.T, rule=opex_rule)
 
    def provisions_rule(m, t):
        return m.provisions[t] == m.NTLOSSES[t] * m.tariff_income[t]
    model.c_provisions = Constraint(model.T, rule=provisions_rule)

    # Change 4d: the regulator pays no return on the existing network (only on new assets)
    legacy_rab = rab_start if exclude_legacy_return else 0.0

    def acofservice_rule(m, t):
        # Change 4e: the part of the network paid with grants earns no return
        grant_rab = m.grant_rab[t] if exclude_grant_return else 0
        return m.acofservice[t] == (
            m.WACC * (m.rab[t] - legacy_rab - grant_rab) + m.upstream[t] + m.opex[t] + m.provisions[t]
            + m.dwc[t] + m.da[t] + m.taxes[t])
    model.c_acofservice = Constraint(model.T, rule=acofservice_rule)
 
    def rab_rule(m, t):
        previous = rab_start if t == first_t else m.rab[t - 1]
        replacement = m.capex_repo[t] if existing_network else 0
        return m.rab[t] == previous + m.capex_data[t] + replacement - m.da[t]
    model.c_rab = Constraint(model.T, rule=rab_rule)
    
    if exclude_grant_return:
        # ---- Change 4e: grant-funded assets, which grow with new grants and wear out like the rest ----
        def grant_rab_rule(m, t):
            previous = 0 if t == first_t else m.grant_rab[t - 1]
            grant_deprec = (1 / m.N_DEPREC) * sum(m.grants[s] for s in m.T if s <= t)
            return m.grant_rab[t] == previous + m.grants[t] - grant_deprec
        model.c_grant_rab = Constraint(model.T, rule=grant_rab_rule)

    if existing_network:
        # ---- Change 4a: worn-out assets are replaced (existing network + new assets after N_DEPREC years) ----
        def capex_repo_rule(m, t):
            renewed_new = m.capex_data[t - N_DEPREC] if t - N_DEPREC >= first_t else 0
            return m.capex_repo[t] == rab_start / N_DEPREC + renewed_new
        model.c_capex_repo = Constraint(model.T, rule=capex_repo_rule)

    if capex_cap:
        # ---- Change 4b: new investment per year is capped at a share of last year's RAB ----
        def capex_max_rule(m, t):
            previous = rab_start if t == first_t else m.rab[t - 1]
            return m.capex_data[t] <= capex_rab * previous
        model.c_capex_max = Constraint(model.T, rule=capex_max_rule)

    def dwc_rule(m, t):
        if t == first_t:
            return m.dwc[t] == 0
        return m.dwc[t] == m.wc[t] - m.wc[t - 1]
    model.c_dwc = Constraint(model.T, rule=dwc_rule)

    def wc_rule(m, t):
        return m.wc[t] == m.treceivables[t] - m.tpayables[t]
    model.c_wc = Constraint(model.T, rule=wc_rule)
 
    def treceivables_rule(m, t):
        return m.treceivables[t] == m.tariff_income[t] * m.DAYS_RECEIVABLE[t] / 365
    model.c_treceivables = Constraint(model.T, rule=treceivables_rule)
 
    def tpayables_rule(m, t):
        return m.tpayables[t] == (m.opex[t] + m.upstream[t]) * m.DAYS_PAYABLE[t] / 365
    model.c_tpayables = Constraint(model.T, rule=tpayables_rule)
 
    def da_rule(m, t):
        return m.da[t] == (1 / m.N_DEPREC) * (rab_start + sum(m.capex_data[s] for s in m.T if s <= t))
    model.c_da = Constraint(model.T, rule=da_rule)
 
    def ebt_cum_rule(m, t):
        return m.ebt_cum[t] == m.ebt[t] - m.grants[t] - m.lt_subsidies[t]
    model.c_ebt_cum = Constraint(model.T, rule=ebt_cum_rule)

    def ebt_split_rule(m, t):
        return m.ebt_cum[t] == m.profit[t] - m.loss[t]
    model.c_ebt_split = Constraint(model.T, rule=ebt_split_rule)

    def profit_loss_1_rule(m, t):
        return m.profit[t] <= big_m * m.p_or_l[t]
    model.c_profit_loss_1 = Constraint(model.T, rule=profit_loss_1_rule)

    def profit_loss_2_rule(m, t):
        return m.loss[t] <= big_m * (1 - m.p_or_l[t])
    model.c_profit_loss_2 = Constraint(model.T, rule=profit_loss_2_rule)

    def cum_rule(m, t):
        if t == first_t:
            return m.cum[t] == m.loss[t] - m.loss_used[t]
        return m.cum[t] == m.cum[t - 1] + m.loss[t] - m.loss_used[t]
    model.c_cum = Constraint(model.T, rule=cum_rule)

    def taxable_rule(m, t):
        return m.taxable[t] == m.profit[t] - m.loss_used[t]
    model.c_taxable = Constraint(model.T, rule=taxable_rule)

    def tax_or_cum_1_rule(m, t):
        return m.taxable[t] <= big_m * m.tax_or_cum[t]
    model.c_tax_or_cum_1 = Constraint(model.T, rule=tax_or_cum_1_rule)

    def tax_or_cum_2_rule(m, t):
        return m.cum[t] <= big_m * (1 - m.tax_or_cum[t])
    model.c_tax_or_cum_2 = Constraint(model.T, rule=tax_or_cum_2_rule)

    def taxes_rule(m, t):
        return m.taxes[t] == m.taxable[t] * m.TAXRATE
    model.c_taxes = Constraint(model.T, rule=taxes_rule)
 
    def ebitda_rule(m, t):
        return m.ebitda[t] == m.revenues[t] - m.costs[t]
    model.c_ebitda = Constraint(model.T, rule=ebitda_rule)
 
    def ebit_rule(m, t):
        return m.ebit[t] == m.ebitda[t] - m.da[t]
    model.c_ebit = Constraint(model.T, rule=ebit_rule)
 
    def ebt_rule(m, t):
        return m.ebt[t] == m.ebit[t] - m.financial_expenses[t]
    model.c_ebt = Constraint(model.T, rule=ebt_rule)

    def financial_expenses_rule(m, t):
        return m.financial_expenses[t] == (
        sum(m.debt[s] - m.repay[s] for s in m.T if s <= t) * m.COST_OF_DEBT
    )
    model.c_financial_expenses = Constraint(model.T, rule=financial_expenses_rule)
 
    def repay_rule(m, t):
        if t < grace_period:
            return m.repay[t] == 0
        return m.repay[t] == (1 / m.T2) * sum(m.debt[s] - m.repay[s] for s in m.T if s <= t - grace_period)
    model.c_repay = Constraint(model.T, rule=repay_rule)

    def equity_rule(m, t):
        if t == first_t:
            return m.equity[t] == (pct_equity * sum(m.debt[s] for s in m.T)) / pct_debt
        return m.equity[t] == 0
    model.c_equity = Constraint(model.T, rule=equity_rule)

    def cash_available_rule(m, t):
        # Cash generated in the year before paying dividends
        # Change 3: money stuck in working capital is cash that does NOT come in
        dwc_cash = -m.dwc[t] if wc_cash_sign else m.dwc[t]
        replacement = m.capex_repo[t] if existing_network else 0
        # Change 4c: the return on the existing network goes to whoever financed it before t = 0
        legacy_return = m.WACC * rab_start if pay_legacy_return else 0
        return m.cash_available[t] == m.ebitda[t] - m.taxes[t] + dwc_cash - m.capex_data[t] - replacement - legacy_return - m.financial_expenses[t] - m.repay[t] + m.equity[t]
    model.c_cash_available = Constraint(model.T, rule=cash_available_rule)

    def cash_flow_rule(m, t):
        dividend = m.dividend[t] if dividends else 0
        new_debt = m.debt[t] if cash_carryover else 0
        return m.cash_flow[t] == m.cash_available[t] - dividend + new_debt
    model.c_cash_flow = Constraint(model.T, rule=cash_flow_rule)

    # ---- Change 1: shareholders are paid dividends out of positive yearly cash ----
    if dividends:
        def cash_sign_rule(m, t):
            return m.cash_available[t] == m.cash_positive[t] - m.cash_negative[t]
        model.c_cash_sign = Constraint(model.T, rule=cash_sign_rule)

        def cash_positive_rule(m, t):
            return m.cash_positive[t] <= big_m * m.has_cash[t]
        model.c_cash_positive = Constraint(model.T, rule=cash_positive_rule)

        def cash_negative_rule(m, t):
            return m.cash_negative[t] <= big_m * (1 - m.has_cash[t])
        model.c_cash_negative = Constraint(model.T, rule=cash_negative_rule)

        def dividend_cash_rule(m, t):
            return m.dividend[t] <= m.cash_positive[t]
        model.c_dividend_cash = Constraint(model.T, rule=dividend_cash_rule)

        def dividend_target_rule(m):
            # Over the horizon, shareholders must receive their required return every year
            return sum(m.dividend[t] for t in m.T) >= m.COST_OF_EQUITY * sum(m.equity[t] for t in m.T) * N_PERIODS
        model.c_dividend_target = Constraint(rule=dividend_target_rule)

    if cash_carryover:
        # ---- Change 2: surplus cash carries over; the balance can never go negative ----
        def cash_balance_rule(m, t):
            previous = 0 if t == first_t else m.cash_balance[t - 1]
            return m.cash_balance[t] == previous + m.cash_flow[t]
        model.c_cash_balance = Constraint(model.T, rule=cash_balance_rule)
    else:
        def debt_rule(m, t):
            return m.debt[t] >= -m.cash_flow[t]
        model.c_debt = Constraint(model.T, rule=debt_rule)
 
    def capex_total_rule(m):
        return sum(m.capex_data[t] for t in m.T) == m.capex_total
    model.c_capex_total = Constraint(rule=capex_total_rule)

    return model


# ----------------- HELPER FUNCTIONS ----------------------
def make_capex_data(tech_dict, n_periods):
    grid    = tech_dict.get('GRID',     {}).get('CAPEX - Growth', [])
    offgrid = tech_dict.get('OFF-GRID', {}).get('CAPEX - Growth', [])
    return sum(
        (grid[t]    if t < len(grid)    else 0) +
        (offgrid[t] if t < len(offgrid) else 0)
        for t in range(n_periods)
    )

def make_k1_k2(tech_dict, n_periods):
    grid    = tech_dict.get('GRID', {})
    offgrid = tech_dict.get('OFF-GRID', {})
 
    def _get(d, key):
        return d.get(key, [])
 
    capex = [
        (_get(grid, 'CAPEX - Growth')[t] if t < len(_get(grid, 'CAPEX - Growth')) else 0)
        + (_get(offgrid, 'CAPEX - Growth')[t] if t < len(_get(offgrid, 'CAPEX - Growth')) else 0)
        for t in range(n_periods)
    ]
 
    capex_cum = []
    total = 0.0
    for c in capex:
        total += c
        capex_cum.append(total)
 
    demand = [
        (_get(grid, 'Demand')[t] if t < len(_get(grid, 'Demand')) else 0)
        + (_get(offgrid, 'Demand')[t] if t < len(_get(offgrid, 'Demand')) else 0)
        for t in range(n_periods)
    ]
 
    opex = [
        (_get(grid, 'OPEX')[t] if t < len(_get(grid, 'OPEX')) else 0)
        + (_get(offgrid, 'OPEX')[t] if t < len(_get(offgrid, 'OPEX')) else 0)
        for t in range(n_periods)
    ]
 
    mean_capex = sum(capex_cum) / len(capex_cum)
    mean_demand = sum(demand) / len(demand)
 
    denominator_k1 = sum((c - mean_capex) ** 2 for c in capex_cum)
 
    k1 = (
        sum((c - mean_capex) * (d - mean_demand)
            for c, d in zip(capex_cum, demand))
        / denominator_k1
    )
    demand_base = mean_demand - k1 * mean_capex

    denominator_k2 = sum(d ** 2 for d in demand)
    k2 = sum(d * o for d, o in zip(demand, opex)) / denominator_k2
 
    return demand_base, k1, k2


# ----------------- PIPELINE ----------------------
def run_model(params: dict, solver: str = "appsi_highs", tee: bool = False):
    model = build_model(**params)
    opt = SolverFactory(solver)
    result = opt.solve(model, tee=tee)
    status = str(result.solver.termination_condition)
    objective = value(model.obj) if status == "optimal" else None
    return status, objective, model