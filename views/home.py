import pandas as pd
import plotly.express as px
import streamlit as st

from src import models, policy, store, ui

ui.hero("Today's kitchen at a glance", "Next service plan, risks and what the model could save")
ui.data_badge()
b, items = ui.bundle(), ui.items()
next_day = b["history"]["service_date"].max() + pd.Timedelta(days=1)
while next_day.dayofweek == 6 or str(next_day.date()) in store.closed_dates():
    next_day += pd.Timedelta(days=1)
plan = policy.recommend(models.forecast(b, next_day), items, b["ratios"])
costs, detail = policy.simulate(b["test"], items, b["ratios"])
base, ml = costs.iloc[0], costs.iloc[1]
ui.cards([
    ("Plates to prepare", f"{plan['Prepare'].sum():,}", f"for {next_day:%a, %d %b %Y}"),
    ("Test-period saving", f"₹{base['Total cost ₹'] - ml['Total cost ₹']:,.0f}", "ML vs baseline, simulated"),
    ("Units wasted", f"{ml['Units wasted']:,}", f"baseline: {base['Units wasted']:,}"),
    ("Stock-out rate", f"{ml['Stock-out rate %']:.0f}%", f"baseline: {base['Stock-out rate %']:.0f}%"),
])
st.caption(f"Simulation over {b['test_range'][0]:%d %b} to {b['test_range'][1]:%d %b %Y}, using your item cost "
           "sheet and estimated demand. Not measured money saved. See Cost Simulator for assumptions.")

top = plan.loc[plan["Prepare"].idxmax()]
unsure = plan.loc[((plan["High (P90)"] - plan["Low (P10)"]) / plan["Forecast"].clip(lower=1)).idxmax()]
tasks = [f"Cook **{plan['Prepare'].sum():,} plates** in total. The biggest batch is **{top['Item']}** ({top['Prepare']}).",
         f"Watch **{unsure['Item']}** early, because its demand is the least certain."]
tasks += [f"**{r['Item']}**: {r['Kitchen note'].lower()}." for _, r in plan[plan["Kitchen note"] != ""].iterrows()]
with st.container(border=True):
    st.subheader("What should I do today?")
    st.markdown("\n".join(f"- {t}" for t in tasks))
    st.caption(f"For {next_day:%a, %d %b}: regular day, no event, clear weather.")

left, right = st.columns([1.6, 1])
with left:
    st.subheader("Next service plan")
    st.dataframe(plan[["Item", "Slot", "Forecast", "Low (P10)", "High (P90)", "Prepare"]],
                 hide_index=True, width="stretch")
    st.caption("Assumes a regular day, no event, clear weather. Change this in Forecast and Plan.")
with right:
    st.subheader("Watch these")
    spread = plan.assign(s=(plan["High (P90)"] - plan["Low (P10)"]) / plan["Forecast"].clip(lower=1))
    for _, r in spread.nlargest(3, "s").iterrows():
        st.warning(f"**{r['Item']}** is hard to predict (range {r['Low (P10)']} to {r['High (P90)']}). Check sales early.")

st.subheader("Surprising demand days")
st.caption("Days where estimated demand fell far outside what the model expected (test period).")
t = b["test"]
odd = t[(t["demand_estimate"] > t["p90"] * 1.1) | (t["demand_estimate"] < t["p10"] * 0.9)].copy()
odd["gap %"] = (100 * (odd["demand_estimate"] / odd["prediction"].clip(lower=1) - 1)).round()
odd = odd.reindex(odd["gap %"].abs().sort_values(ascending=False).index).head(5)
odd["Item"] = odd["item_id"].map(items.set_index("item_id")["item_name"])
st.dataframe(odd[["service_date", "Item", "demand_estimate", "prediction", "gap %", "event_flag", "weather"]]
             .round({"demand_estimate": 0, "prediction": 0}), hide_index=True, width="stretch",
             column_config={"service_date": st.column_config.DateColumn("Date")})

weekly = detail[detail["Policy"] != "Manager adjusted"].groupby(
    ["Policy", pd.Grouper(key="service_date", freq="W")])["cost"].sum().reset_index()
ui.chart(px.line(weekly, x="service_date", y="cost", color="Policy", markers=True,
                 title="Weekly waste + lost-sales cost (simulated, ₹)",
                 labels={"service_date": "", "cost": "₹"}))
