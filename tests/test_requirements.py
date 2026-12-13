"""One or more tests for every SRS requirement and acceptance case."""
import pandas as pd
import pytest

from src import data, models, policy, store
from src.censoring import add_demand_estimate


def test_fr01_rows_that_do_not_reconcile_are_rejected(raw):
    bad = raw.head(20).copy()
    bad.loc[0, "units_prepared"] += 5
    clean, rejected, _ = data.clean_log(bad)
    assert len(clean) == 19 and "does not reconcile" in rejected["reason"].iloc[0]


def test_fr01_documented_disposal_reconciles_but_undocumented_does_not(raw):
    row = raw.head(1).copy()
    row["units_prepared"] += 3
    row["other_disposal_units"] = 3
    row["disposal_note"] = "spillage"
    assert len(data.clean_log(row)[0]) == 1
    row["disposal_note"] = ""
    assert len(data.clean_log(row)[0]) == 0


def test_input_errors_are_reported(raw):
    with pytest.raises(ValueError, match="Missing required columns"):
        data.clean_log(raw.drop(columns=["units_sold"]))


def test_fr02_baseline_model_and_chronological_split(bundle):
    assert bundle["train_range"][1] < bundle["test_range"][0]
    assert bundle["table"]["Model"].str.startswith("Baseline").any()
    assert len(bundle["table"]) == 4


def test_no_future_leakage(clean):
    """Changing today's sales must not change today's features."""
    a = models.add_lags(add_demand_estimate(clean))
    changed = clean.copy()
    last = changed["service_date"] == changed["service_date"].max()
    changed.loc[last, "units_sold"] *= 10
    b = models.add_lags(add_demand_estimate(changed))
    cols = ["lag_same_weekday", "lag_recent"]
    pd.testing.assert_frame_equal(a[cols], b[cols])


def test_fr03_at01_sold_out_sales_are_not_exact_demand(clean):
    df = add_demand_estimate(clean)
    sold_out = df[df["stockout_flag"] == 1]
    assert (sold_out["demand_estimate"] > sold_out["units_sold"]).all()


def test_fr04_three_policies_have_both_costs(bundle, items):
    costs, _ = policy.simulate(bundle["test"], items, bundle["ratios"], adjust_pct=10)
    assert len(costs) == 3
    assert (costs["Waste cost ₹"] + costs["Lost-sales cost ₹"] - costs["Total cost ₹"]).abs().max() < 1e-6


def test_fr05_uncertainty_and_override(bundle, items):
    fc = models.forecast(bundle, "2026-12-01")
    assert ((fc["p10"] <= fc["prediction"] * 1.05) & (fc["p90"] >= fc["prediction"] * 0.95)).all()
    day = bundle["test"]["service_date"].iloc[0].strftime("%Y-%m-%d")
    costs, _ = policy.simulate(bundle["test"], items, bundle["ratios"], overrides={(day, "IT01"): 999})
    assert costs.iloc[2]["Units wasted"] > costs.iloc[1]["Units wasted"]


def test_at02_cancelling_an_event_changes_the_advice(bundle, items):
    with_event = policy.recommend(models.forecast(bundle, "2026-12-01", event="college_event"), items, bundle["ratios"])
    cancelled = policy.recommend(models.forecast(bundle, "2026-12-01"), items, bundle["ratios"])
    assert cancelled["Prepare"].sum() < with_event["Prepare"].sum()


def test_at03_higher_penalty_never_lowers_quantity(bundle, items):
    fc = models.forecast(bundle, "2026-12-01")
    totals = []
    for factor in [0, 1, 4]:
        sheet = items.copy()
        sheet["shortage_penalty"] *= factor
        totals.append(policy.recommend(fc, sheet, bundle["ratios"])["Prepare"].sum())
    assert totals[0] < totals[1] <= totals[2]


def test_nfr01_shelf_life_caps_quantity(items):
    item = items.iloc[0].to_dict() | {"shortage_penalty": 10_000, "shelf_life_hours": 1}
    assert policy.service_level(item)[3] == 0.70


def test_nfr03_closure_days_are_excluded(clean):
    day = str(clean["service_date"].max().date())
    b = models.train(clean, (day,))
    assert day not in set(b["history"]["service_date"].dt.strftime("%Y-%m-%d"))


def test_login_passwords_are_hashed(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "t.db")
    assert store.create_user("asha", "longpassword") == "manager"
    assert store.create_user("ravi", "longpassword") == "viewer"
    assert store.verify_user("asha", "longpassword") == "manager"
    assert store.verify_user("asha", "wrong-password") is None
    assert b"longpassword" not in (tmp_path / "t.db").read_bytes()


def test_mentor_holdout_can_be_scored(bundle, raw):
    holdout = raw[raw["service_date"] >= "2026-11-16"]
    part = models.score_holdout(bundle, data.clean_log(holdout)[0])
    assert len(part) == len(holdout) and part["prediction"].notna().all()
