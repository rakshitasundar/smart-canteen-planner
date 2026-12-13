# Requirement traceability
| ID | Where in the app | Code | Test (tests/test_requirements.py) |
|---|---|---|---|
| FR-01 | Data and Ledger | src/data.py | test_fr01_* |
| FR-02 | Model Evaluation | src/models.py | test_fr02_*, test_no_future_leakage |
| FR-03 | Insights, Item Details | src/censoring.py, src/policy.py | test_fr03_at01_* |
| FR-04 | Cost Simulator | src/policy.py | test_fr04_* |
| FR-05 | Forecast and Plan | views/forecast.py | test_fr05_* |
| NFR-01 | Item Details, Simulator | shelf-life cap in src/policy.py | test_nfr01_* |
| NFR-02 | Cost Simulator captions and assumption sheet | views/simulator.py | screenshot |
| NFR-03 | Data and Ledger, Closure days | src/store.py, src/models.py | test_nfr03_* |
| AT-01 | Insights | src/censoring.py | test_fr03_at01_* |
| AT-02 | Forecast and Plan, Event cancelled | views/forecast.py | test_at02_* |
| AT-03 | Cost Simulator, penalty slider | src/policy.py | test_at03_* |
