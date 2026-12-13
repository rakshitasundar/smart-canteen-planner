import pandas as pd
import plotly.express as px
import streamlit as st

from src import ui

ui.hero("Insights", "What drives demand, and where the data can mislead")
ui.data_badge()
b = ui.bundle()
names = ui.items().set_index("item_id")["item_name"]
df = b["history"].assign(item=b["history"]["item_id"].map(names),
                         weekday=b["history"]["service_date"].dt.day_name())
pick = st.multiselect("Items", sorted(df["item"].dropna().unique()), default=sorted(df["item"].dropna().unique()))
df = df[df["item"].isin(pick)]
if df.empty:
    st.info("Select at least one item.")
    st.stop()

daily = df.groupby("service_date")[["units_sold", "demand_estimate"]].sum().reset_index()
ui.chart(px.line(daily, x="service_date", y=["units_sold", "demand_estimate"],
                 title="Observed sales vs estimated demand (sell-outs hide demand)",
                 labels={"service_date": "", "value": "Units", "variable": ""}))
a, c = st.columns(2)
with a:
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    ui.chart(px.bar(df.groupby("weekday")["demand_estimate"].mean().reindex(order).reset_index(),
                    x="weekday", y="demand_estimate", title="Average demand by weekday"))
    ui.chart(px.box(df, x="day_type", y="demand_estimate", title="Day type"))
    ui.chart(px.box(df, x="weather", y="demand_estimate", title="Weather"))
with c:
    ui.chart(px.box(df, x="event_flag", y="demand_estimate", title="Events"))
    ui.chart(px.histogram(df, x="demand_estimate", nbins=30, title="Distribution of demand"))
    ui.chart(px.bar(df.groupby("item")["stockout_flag"].mean().mul(100).reset_index(),
                    x="item", y="stockout_flag", title="Sold-out days %"))

st.subheader("Validity checks")
q1, q3 = df.groupby("item_id")["units_sold"].transform("quantile", .25), df.groupby("item_id")["units_sold"].transform("quantile", .75)
outliers = df[(df["units_sold"] > q3 + 1.5 * (q3 - q1)) | (df["units_sold"] < q1 - 1.5 * (q3 - q1))]
ui.cards([("Missing values", int(ui.raw_log().drop(columns=["disposal_note"], errors="ignore").isna().sum().sum()), "raw log"),
          ("Outliers (IQR)", len(outliers), "kept, not deleted"),
          ("Time order", "Past → future", "no random split")])
st.dataframe(outliers[["service_date", "item", "units_sold", "day_type", "event_flag"]], hide_index=True, width="stretch")
st.markdown("""
**Leakage risks handled**
- Same-day `units_sold`, `leftover_units` and `stockout_flag` are never model inputs.
- Recent averages use earlier days only.
- Train and test are split by date.
- Event and weather must be a *plan or forecast* when predicting the future.

**Stock-out censoring:** on a sold-out day, demand is estimated as the larger of units sold plus 10% and the
median of earlier non-sold-out days of the same item and day type. The 10% is an assumption, and the result is
still only an estimate.
""")
