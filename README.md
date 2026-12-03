# Who pays? Explaining a financing optimisation model through a surrogate

Final project for *Explainable Artificial Intelligence – Transparent Models* (Master's in Mathematical Engineering and Artificial Intelligence, Universidad Pontificia Comillas).

A Pyomo optimisation model finds the minimum debt an electrification and e-cooking project in Rwanda needs, given eight negotiated terms: debt share, cost of debt, equity premium, grace and amortisation periods, grants, years of grants and tariff. The model can't be asked *why*, so 6000 deals are sampled, a gradient boosting surrogate is trained to imitate it, and the surrogate is explained with SHAP, PDP/ICE and LIME. Pyomo is then used as a source of truth to check those explanations, and to audit the model itself.

## Key findings

- **Three terms drive the debt:** the debt share, the grants and the cost of debt. The cost of debt works backwards, since the regulated return grows faster than the interest.
- **The explanations hold up in Pyomo**, and looking for the cause of that paradox exposed a real flaw in the model: it was paying a return on grant-funded assets.
- **Who pays?** The tariff barely moves the debt, but it decides whether consumers or the government pay the bill.

<p align="center"><img src="figures/beeswarm.png" width="48%"> <img src="figures/who_pays.png" width="44%"></p>

## Setup

Python 3.11 and [uv](https://docs.astral.sh/uv/):

```
uv sync
```

## How to run it

**1. Notebooks, in order.** The dataset is already in `data/`, so they can be run straight away.

| Notebook | What it does |
|---|---|
| `01_dataset.ipynb` | What the data looks like and which deals end up with high debt |
| `02_surrogate.ipynb` | Linear benchmark, gradient boosting tuning and test evaluation. **Run it first**: it trains the surrogate and saves it to `models/`, which the next notebooks load |
| `03_global_explanations.ipynb` | SHAP importance, beeswarm, PDP and ICE |
| `04_local_explanations.ipynb` | SHAP waterfalls and LIME for three deals |
| `05_evaluating_explanations.ipynb` | Sweeps against Pyomo, randomisation test and permutation importance |

**2. Scripts**, from the repo root with `uv run python scripts/<name>.py`:

| Script | What it does |
|---|---|
| `run_00_model_diagnostics.py` | Checks that the big-M is large enough and times one solve |
| `run_01_generate_dataset.py` | Samples 6000 deals and solves each one with Pyomo, in parallel (about an hour). Only needed to regenerate the dataset |
| `run_02_model_versions.py` | Solves the reference deal with every model version, from v0 to v4e |
| `run_03_horizon_check.py` | Shows why a 40-year horizon leaves no debt |
| `run_04_grant_return_check.py` | Cost-of-debt sweep with and without a return on grants |
| `run_05_who_pays.py` | Tariff sweep: what consumers and the government end up paying |

## Model versions

Every fix found during the audit is a switch in `build_model`, so any version can still be solved. The dataset uses **v4d** (`FINAL_SWITCHES` in `scenario.py`); v4e, which stops paying a return on grant-funded assets, is the fix found through the explanations and the next dataset to generate.

| Version | Change |
|---|---|
| v0 | Original model |
| v1 | Shareholders receive their required return as dividends |
| v2 | Surplus cash carries over to the next year |
| v3 | Working capital is subtracted from the cash available |
| v4a | The existing network is included and renewed |
| v4b | Yearly investment is capped at 30% of the network |
| v4c | The return on the existing network goes to whoever financed it |
| v4d | No return on the existing network (**final model**) |
| v4e | Assets paid with grants earn no return |

## Structure

```
data/        sampled datasets (final v4d, and the original v0 kept for the audit)
figures/     figures used in the report
models/      trained surrogate (not tracked, created by notebook 02)
notebooks/   analysis, in order
scripts/     dataset generation and model checks
src/xai_financing_surrogate/
    model.py          Pyomo model, with a switch for each version
    scenario.py       final switches and parameters of each deal
    rwanda_inputs.py  country-specific inputs
    sampling.py       ranges of the eight terms and Latin Hypercube sampling
    data.py           paths, features and the stratified split
    plotting.py       shared plot style
```

To apply the procedure to another country, replace `rwanda_inputs.py` and regenerate the dataset.
