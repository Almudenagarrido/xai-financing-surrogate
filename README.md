# Who pays? Explaining a financing optimisation model through a surrogate

Final project for *Explainable Artificial Intelligence – Transparent Models* (Master's in Mathematical Engineering and Artificial Intelligence, Universidad Pontificia Comillas).

A Pyomo optimisation model finds the minimum debt an electrification and e-cooking project in Rwanda needs, given eight negotiated terms (debt share, cost of debt, equity premium, grace and amortisation periods, grants, years of grants and tariff). The model can't be asked *why*, so 6000 deals are sampled, a gradient boosting surrogate is trained to imitate it, and the surrogate is explained with SHAP, PDP/ICE and LIME. Pyomo is then used as a source of truth to check those explanations.

## Setup

The project uses [uv](https://docs.astral.sh/uv/):

```
uv sync
```

## Running it

Scripts, from the repo root:

| Script | What it does |
|---|---|
| `scripts/run_01_generate_dataset.py` | Samples 6000 deals and solves each one with Pyomo (about an hour) |
| `scripts/run_02_model_versions.py` | Solves the reference deal with every model version (v0 to v4e) |
| `scripts/run_03_horizon_check.py` | Compares the 12-year and 40-year horizons |
| `scripts/run_04_grant_return_check.py` | Cost-of-debt sweep with and without a return on grants |
| `scripts/run_05_who_pays.py` | Tariff sweep: what consumers and the government pay |

Run them with `uv run python scripts/<name>.py`. The dataset is already in `data/`, so step 01 is only needed to regenerate it.

Notebooks, in order:

1. `01_dataset.ipynb`: what the data looks like
2. `02_surrogate.ipynb`: linear benchmark, gradient boosting tuning and test evaluation (saves the surrogate to `models/`)
3. `03_global_explanations.ipynb`: SHAP importance, beeswarm, PDP and ICE
4. `04_local_explanations.ipynb`: SHAP waterfalls and LIME for three deals
5. `05_evaluating_explanations.ipynb`: sweeps against Pyomo, randomisation test and permutation importance

## Structure

```
data/        sampled dataset
figures/     figures used in the report
models/      trained surrogate
notebooks/   analysis, in order
scripts/     dataset generation and model checks
src/xai_financing_surrogate/
    model.py          Pyomo model, with a switch for each version
    scenario.py       final switches and parameters of each deal
    rwanda_inputs.py  country-specific inputs
    sampling.py       ranges of the eight terms
    data.py           loading and splitting the dataset
    plotting.py       shared plot style
```

To apply the procedure to another country, replace `rwanda_inputs.py`.