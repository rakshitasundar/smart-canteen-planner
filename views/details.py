import plotly.graph_objects as go
import streamlit as st

from src import models, policy, ui

ui.hero("Item Details", "One dish: history, forecast quality and the quantity rule")
ui.data_badge()
b, items = ui.bundle(), ui.items()
name = st.selectbox("Item", items[items["item_id"].isin(b["meta"]["items"])]["item_name"])
item = items[items["item_name"] == name].iloc[0]
hist = b["history"][b["history"]["item_id"] == item["item_id"]]
test = b["test"][b["test"]["item_id"] == item["item_id"]]
under, over, wanted, used = policy.service_level(item)
m = models.metrics(test["demand_estimate"], test["prediction"])
ui.cards([("Average demand", f"{hist['demand_estimate'].mean():.0f}", "per service day"),
          ("Typical error", f"±{m['MAE']:.1f}", "units (test MAE)"),
          ("Sold out", f"{100 * hist['stockout_flag'].mean():.0f}%", "of days"),
          ("Service level", f"{100 * used:.0f}%", f"shelf life {item['shelf_life_hours']} h")])
st.info(f"Why this level: being one short costs ₹{under:.0f}, one extra costs ₹{over:.0f}, so the cost-based "
        f"level is {under:.0f} / ({under:.0f} + {over:.0f}) = {100 * wanted:.0f}%."
        + (f" Shelf life limits it to {100 * used:.0f}%." if used < wanted else ""))
fig = go.Figure()
fig.add_scatter(x=test["service_date"], y=test["p90"], line=dict(width=0), showlegend=False)
fig.add_scatter(x=test["service_date"], y=test["p10"], fill="tonexty", line=dict(width=0),
                fillcolor="rgba(193,155,124,.35)", name="80% range")
fig.add_scatter(x=test["service_date"], y=test["prediction"], name="ML forecast", line=dict(color=ui.CARAMEL))
fig.add_scatter(x=test["service_date"], y=test["baseline"], name="Baseline", line=dict(color=ui.OLIVE, dash="dot"))
fig.add_scatter(x=test["service_date"], y=test["demand_estimate"], name="Estimated demand", mode="markers",
                marker=dict(color=ui.COCOA))
fig.update_layout(title="Holdout period")
ui.chart(fig)
st.dataframe(hist[["service_date", "units_prepared", "units_sold", "leftover_units", "stockout_flag",
                   "demand_estimate", "day_type", "event_flag", "weather"]].sort_values("service_date", ascending=False),
             hide_index=True, width="stretch",
             column_config={"service_date": st.column_config.DateColumn("service_date")})
