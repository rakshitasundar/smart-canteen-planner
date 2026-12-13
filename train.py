"""Train from the command line, save the model version and log the experiment."""
import csv
import json
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

from src import data, models, policy

ROOT = Path(__file__).resolve().parent


def main():
    clean, rejected, _ = data.clean_log(pd.read_csv(data.LOG_PATH))
    items = data.check_items(pd.read_csv(data.ITEMS_PATH))
    b = models.train(clean)
    version = "v" + datetime.now().strftime("%Y%m%d-%H%M%S")
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump({k: b[k] for k in ["model", "name", "meta", "ratios"]} | {"version": version},
                ROOT / "models" / f"demand_model_{version}.joblib")

    log = ROOT / "docs" / "experiment_log.csv"
    new = not log.exists()
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["version", "model", "cv_mae", "test_mae", "test_rmse", "test_wape",
                        "bias", "seed", "test_weeks", "selected"])
        for r in b["table"].to_dict("records"):
            w.writerow([version, r["Model"], r["CV MAE (train)"], r["MAE"], r["RMSE"], r["WAPE %"],
                        r["Bias"], models.SEED, models.TEST_WEEKS, "selected" in r["Model"]])

    costs, _ = policy.simulate(b["test"], items, b["ratios"])
    by_item = pd.DataFrame([{"item_id": i, **models.metrics(g["demand_estimate"], g["prediction"]),
                             "baseline MAE": models.metrics(g["demand_estimate"], g["baseline"])["MAE"]}
                            for i, g in b["test"].groupby("item_id")])
    truth = pd.read_csv(ROOT / "data" / "hidden_true_demand.csv", parse_dates=["service_date"])
    check = b["test"].merge(truth, on=["service_date", "item_id"])
    truth_costs, _ = policy.simulate(check, items, b["ratios"], demand_col="true_demand")
    summary = {"version": version, "model": b["name"], "coverage": b["coverage"],
               "rows": len(clean), "rejected": len(rejected), "days": int(clean["service_date"].nunique()),
               "stockouts": int(clean["stockout_flag"].sum()),
               "train_range": [str(d.date()) for d in b["train_range"]],
               "test_range": [str(d.date()) for d in b["test_range"]],
               "table": b["table"].to_dict("records"), "by_item": by_item.to_dict("records"),
               "costs": costs.to_dict("records"), "truth_costs": truth_costs.to_dict("records"),
               "truth_metrics": {"model": models.metrics(check["true_demand"], check["prediction"]),
                                 "baseline": models.metrics(check["true_demand"], check["baseline"])}}
    (ROOT / "docs" / "results.json").write_text(json.dumps(summary, indent=2, default=float))
    print(b["table"].round(2).to_string(index=False))
    print(by_item.round(2).to_string(index=False))
    print(costs.round(0).to_string(index=False))
    print("TRUE-demand check\n", truth_costs.round(0).to_string(index=False), summary["truth_metrics"])
    print("coverage", round(b["coverage"], 1), "selected", b["name"])


if __name__ == "__main__":
    main()
