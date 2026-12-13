# Smart Canteen Food Waste Planner (ML-05)

Forecasts demand for each canteen item and recommends how much to prepare.
**The included data is synthetic (computer-generated), not real observations.**

## Run it (VS Code terminal, inside this folder)
    python -m venv .venv
    .venv\Scripts\activate          # Windows   (Mac/Linux: source .venv/bin/activate)
    pip install -r requirements.txt
    streamlit run app.py

On first launch, create the manager account (password of 8+ characters). Later sign-ups are viewers.
Forgot the password? Stop the app and delete `data/app.db` (this also erases history).

Needs Python 3.11 or newer (built and tested on 3.13).

## Other commands
    python -m pytest -q      # run the tests
    python train.py          # retrain, save a model version, log the experiment

## Folder guide
| Path | What it does |
|---|---|
| app.py | Login and navigation |
| views/ | One file per screen |
| src/data.py | Validation and reconciliation |
| src/censoring.py | Sold-out demand estimate |
| src/models.py | Baseline, ML models, evaluation, uncertainty |
| src/policy.py | Quantity rule and cost simulation |
| src/store.py | Accounts, saved plans, closures, spot counts |
| src/ui.py | Colours, fonts, animations |
| tests/ | Requirement and acceptance tests |
| docs/ | SRS, report, evidence, assumptions |

## Deploy (Streamlit Community Cloud)
1. Push this folder to a GitHub repository.
2. At share.streamlit.io choose the repository, branch and `app.py`.
3. Open the link **immediately** and create the manager account, because the first sign-up becomes manager.

The hosted disk is temporary: accounts, saved plans and spot counts can be erased on restart.
Download History and Spot Counts CSVs to keep them.
