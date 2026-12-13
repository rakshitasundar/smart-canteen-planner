"""Stock-out censoring (FR-03, AT-01).

When an item sells out, units_sold is only the MINIMUM demand. We estimate demand as
    max(units_sold x 1.10, median of EARLIER non-sold-out days for the same item and day type)
The 10% minimum uplift is a planning assumption: a sold-out dish would probably have sold more.
Only earlier days are used, so no future information leaks in. It is still an estimate.
"""
import numpy as np
import pandas as pd

MIN_UPLIFT = 1.10


def add_demand_estimate(df: pd.DataFrame) -> pd.DataFrame:
    out = df.sort_values(["service_date", "item_id"]).reset_index(drop=True).copy()
    estimate = out["units_sold"].astype(float).to_numpy().copy()
    same_type, same_item = {}, {}
    for i, row in enumerate(out.itertuples()):
        key = (row.item_id, row.day_type)
        if row.stockout_flag:
            history = same_type.get(key) or same_item.get(row.item_id)
            usual = float(np.median(history[-20:])) if history else 0.0
            estimate[i] = max(float(np.ceil(row.units_sold * MIN_UPLIFT - 1e-9)), usual)
        else:
            same_type.setdefault(key, []).append(row.units_sold)
            same_item.setdefault(row.item_id, []).append(row.units_sold)
    out["demand_estimate"] = estimate
    return out
