import pandas as pd
import plotly.express as px
import streamlit as st

from src import policy, store, ui

ui.hero("Cost Simulator", "Three policies, same days, your assumptions")
ui.data_badge()
b, items = ui.bundle(), ui.items()

c1, c2, c3, c4 = st.columns(4)
name = c1.selectbox("Apply changes to", ["All items", *items["item_name"]])
penalty = c2.slider("Shortage penalty ×", 0.0, 4.0, 1.0, 0.25)
cost_x = c3.slider("Unit cost ×", 0.5, 1.5, 1.0, 0.05)
adjust = c4.slider("Manager quantity change %", -30, 30, 0)
shelf = st.select_slider("Shelf life (hours)", ["as listed", 1, 2, 4, 6, 8], "as listed")
use_saved = st.checkbox("Use saved manager overrides where dates match", value=True)

sheet = items.copy()
mask = sheet["item_name"].eq(name) if name != "All items" else pd.Series(True, index=sheet.index)
sheet["shortage_penalty"] = sheet["shortage_penalty"].astype(float)
sheet["unit_cost"] = sheet["unit_cost"].astype(float)
sheet.loc[mask, "shortage_penalty"] *= penalty
sheet.loc[mask, "unit_cost"] *= cost_x
if shelf != "as listed":
    sheet["shelf_life_hours"] = sheet["shelf_life_hours"].astype(float)
    sheet.loc[mask, "shelf_life_hours"] = shelf

saved = store.overrides() if use_saved else {}
costs, detail = policy.simulate(b["test"], sheet, b["ratios"], adjust, saved)
base = costs.iloc[0]["Total cost ₹"]
ui.cards([(r["Policy"], f"₹{r['Total cost ₹']:,.0f}",
           f"{base - r['Total cost ₹']:+,.0f} saved vs baseline") for r in costs.to_dict("records")])
st.caption(f"Horizon: {b['test_range'][0]:%d %b %Y} to {b['test_range'][1]:%d %b %Y} "
           f"({b['test']['service_date'].nunique()} service days). Demand is estimated (sold-out days are "
           "censored). Waste = extra units × unit cost. Lost sales = missing units × (price − unit cost + "
           "penalty). Simulated, not measured savings.")
st.dataframe(costs.round(1), hide_index=True, width="stretch")
melted = costs.melt("Policy", ["Waste cost ₹", "Lost-sales cost ₹"], "Type", "₹")
ui.chart(px.bar(melted, x="Policy", y="₹", color="Type", title="Where the cost comes from"))

st.subheader("Shortage penalty trade-off")
rows = []
for factor in [0, 0.5, 1, 1.5, 2, 3, 4]:
    s = items.copy()
    s["shortage_penalty"] = s["shortage_penalty"] * factor
    r = policy.simulate(b["test"], s, b["ratios"])[0].iloc[1]
    rows.append({"Penalty ×": factor, "Units wasted": r["Units wasted"], "Units short": r["Units short"]})
ui.chart(px.line(pd.DataFrame(rows).melt("Penalty ×", var_name="Measure", value_name="Units"),
                 x="Penalty ×", y="Units", color="Measure", markers=True,
                 title="A higher penalty means cooking more: less shortage, more waste"))

st.subheader("Assumption sheet")
view = sheet.copy()
view["Critical ratio"] = [round(policy.service_level(r)[2], 2) for _, r in sheet.iterrows()]
view["Used service level"] = [round(policy.service_level(r)[3], 2) for _, r in sheet.iterrows()]
st.dataframe(view, hide_index=True, width="stretch")
st.download_button("Download assumptions (CSV)", view.to_csv(index=False), "cost_assumptions.csv", "text/csv")
