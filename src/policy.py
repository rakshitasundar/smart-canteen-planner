"""Preparation rules and cost simulation (FR-03, FR-04, NFR-01, NFR-02).

Underage cost (one unit short) = price - unit_cost + shortage_penalty
Overage cost  (one unit extra) = unit_cost   (leftovers are never carried over)
Best service level             = underage / (underage + overage)
A shelf-life cap then limits how high that level may go. This is a planning rule,
NOT a food-safety judgement: staff still decide what is safe to serve.
"""
import numpy as np
import pandas as pd

from .models import quantile

SHELF_CAPS = [(1, 0.70), (2, 0.75), (4, 0.85)]


def shelf_cap(hours: float) -> float:
    for limit, cap in SHELF_CAPS:
        if hours <= limit:
            return cap
    return 0.90


def service_level(item) -> tuple:
    under = max(item["price"] - item["unit_cost"], 0) + item["shortage_penalty"]
    over = item["unit_cost"]
    wanted = under / (under + over)
    return under, over, wanted, min(max(wanted, 0.05), shelf_cap(item["shelf_life_hours"]))


def recommend(fc: pd.DataFrame, items: pd.DataFrame, ratios: dict) -> pd.DataFrame:
    sheet = items.set_index("item_id")
    rows = []
    for r in fc.itertuples():
        if r.item_id not in sheet.index:
            continue
        item = sheet.loc[r.item_id]
        under, over, wanted, level = service_level(item)
        qty = int(np.ceil(r.prediction * quantile(ratios, r.item_id, level) - 1e-9))
        batch_note = ""
        if item["shelf_life_hours"] <= 1:
            first = min(qty, int(round(r.prediction * quantile(ratios, r.item_id, 0.35))))
            batch_note = f"Cook {first} first, then up to {qty - first} on demand"
        rows.append({"item_id": r.item_id, "Item": item["item_name"], "Slot": item["meal_slot"],
                     "Forecast": round(r.prediction), "Low (P10)": round(r.p10),
                     "High (P90)": round(r.p90), "Prepare": max(qty, 0),
                     "Service level %": round(level * 100),
                     "Shelf-life limited": "Yes" if level < wanted else "No",
                     "Kitchen note": batch_note})
    return pd.DataFrame(rows)


def ml_quantities(test: pd.DataFrame, items: pd.DataFrame, ratios: dict) -> pd.Series:
    sheet = items.set_index("item_id")
    levels = {i: service_level(sheet.loc[i])[3] for i in sheet.index}
    return pd.Series([np.ceil(p * quantile(ratios, i, levels[i]) - 1e-9) if i in levels else np.nan
                      for i, p in zip(test["item_id"], test["prediction"])], index=test.index)


def simulate(test, items, ratios, adjust_pct=0.0, overrides=None, demand_col="demand_estimate"):
    """Cost of three policies over the same test days.
    overrides: {(YYYY-MM-DD, item_id): quantity} saved by the manager."""
    test = test[test["item_id"].isin(items["item_id"])]
    sheet = items.set_index("item_id")
    base = np.ceil(test["baseline"])
    ml = ml_quantities(test, items, ratios)
    managed = np.round(ml * (1 + adjust_pct / 100))
    for idx, date, item in zip(test.index, test["service_date"], test["item_id"]):
        key = (date.strftime("%Y-%m-%d"), item)
        if overrides and key in overrides:
            managed.loc[idx] = overrides[key]
    cost = sheet.loc[test["item_id"], "unit_cost"].to_numpy()
    under = np.array([service_level(sheet.loc[i])[0] for i in test["item_id"]])
    demand = test[demand_col].to_numpy()
    rows, detail = [], []
    for name, qty in [("Historical baseline", base), ("ML recommendation", ml),
                      ("Manager adjusted", managed)]:
        q = qty.to_numpy()
        waste = np.maximum(q - demand, 0)
        short = np.maximum(demand - q, 0)
        rows.append({"Policy": name, "Units wasted": int(waste.sum().round()),
                     "Units short": int(short.sum().round()),
                     "Waste cost ₹": float((waste * cost).sum()),
                     "Lost-sales cost ₹": float((short * under).sum()),
                     "Total cost ₹": float((waste * cost + short * under).sum()),
                     "Stock-out rate %": float(100 * (short > 0.5).mean())})
        detail.append(pd.DataFrame({"Policy": name, "service_date": test["service_date"],
                                    "item_id": test["item_id"],
                                    "cost": waste * cost + short * under}))
    return pd.DataFrame(rows), pd.concat(detail)
