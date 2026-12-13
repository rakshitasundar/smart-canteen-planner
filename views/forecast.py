import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import models, policy, store, ui

ui.hero("Forecast and Plan", "Set tomorrow's conditions, get prep quantities, adjust and save")
ui.data_badge()
b, items = ui.bundle(), ui.items()
last = b["history"]["service_date"].max()

c1, c2, c3, c4 = st.columns(4)
date = c1.date_input("Service date", last + pd.Timedelta(days=1), min_value=last + pd.Timedelta(days=1))
day_type = c2.selectbox("Day type", b["meta"]["day_types"],
                        index=b["meta"]["day_types"].index("regular") if "regular" in b["meta"]["day_types"] else 0)
weather = c3.selectbox("Weather", ["clear", "rain"])
event = c4.selectbox("Planned event", ["none", "college_event"],
                     format_func=lambda v: "No event" if v == "none" else "College event")
cancelled = st.toggle("Event cancelled", disabled=event == "none",
                      help="Recalculates the advice without the event")

if date.weekday() == 6 or str(date) in store.closed_dates():
    st.info("The canteen is closed on this date, so nothing should be prepared.")
    st.stop()

def plan_for(ev):
    return policy.recommend(models.forecast(b, date, ev, day_type, weather), items, b["ratios"])

plan = plan_for("none" if cancelled else event)
if cancelled:
    before = plan_for(event)
    change = plan["Prepare"].sum() - before["Prepare"].sum()
    st.success(f"Event cancelled: total preparation changes from {before['Prepare'].sum()} to "
               f"{plan['Prepare'].sum()} ({change:+d} units).")
    st.dataframe(pd.DataFrame({"Item": plan["Item"], "With event": before["Prepare"],
                               "Cancelled": plan["Prepare"], "Change": plan["Prepare"] - before["Prepare"]}),
                 hide_index=True, width="stretch")

fig = go.Figure()
fig.add_bar(x=plan["Item"], y=plan["Forecast"], name="Forecast", marker_color=ui.TAN,
            error_y=dict(type="data", symmetric=False, array=plan["High (P90)"] - plan["Forecast"],
                         arrayminus=plan["Forecast"] - plan["Low (P10)"], color=ui.COCOA))
fig.add_scatter(x=plan["Item"], y=plan["Prepare"], name="Prepare", mode="markers",
                marker=dict(size=14, symbol="diamond", color=ui.OLIVE))
fig.update_layout(title="Forecast with 80% range, and recommended quantity")
ui.chart(fig)

with st.expander("🌧️ What if it rains?"):
    ev = "none" if cancelled else event
    dry, wet = [policy.recommend(models.forecast(b, date, ev, day_type, w), items, b["ratios"])
                for w in ("clear", "rain")]
    both = pd.DataFrame({"Item": dry["Item"], "Clear": dry["Prepare"], "Rain": wet["Prepare"],
                         "Change": wet["Prepare"] - dry["Prepare"]})
    st.dataframe(both, hide_index=True, width="stretch")
    st.caption("Same date, day type and event. Only the weather changes. These are model estimates.")

st.subheader("Manager override")
st.caption("Edit 'Final quantity'. A reason is needed for every change.")
table = plan[["Item", "Forecast", "Low (P10)", "High (P90)", "Prepare", "Service level %",
              "Shelf-life limited", "Kitchen note"]].assign(**{"Final quantity": plan["Prepare"], "Reason": ""})
edited = st.data_editor(table, hide_index=True, width="stretch", key=f"ed_{date}_{event}_{cancelled}_{day_type}_{weather}",
                        disabled=[c for c in table.columns if c not in ("Final quantity", "Reason")],
                        column_config={"Final quantity": st.column_config.NumberColumn(min_value=0, step=1)})

if st.button("Save this plan", type="primary", disabled=not ui.is_manager()):
    changed = edited["Final quantity"] != edited["Prepare"]
    if edited["Final quantity"].isna().any():
        st.error("Final quantity cannot be empty.")
    elif (changed & (edited["Reason"].fillna("").str.strip() == "")).any():
        st.error("Give a reason for each quantity you changed.")
    else:
        ev = "none" if cancelled else event
        store.save_plan([(str(date), plan.loc[i, "item_id"], plan.loc[i, "Item"], ev, day_type, weather,
                          int(plan.loc[i, "Forecast"]), int(plan.loc[i, "Prepare"]),
                          int(edited.loc[i, "Final quantity"]), str(edited.loc[i, "Reason"] or ""))
                         for i in plan.index], st.session_state.user)
        st.success("Plan saved. See it under History.")
if not ui.is_manager():
    st.caption("Viewer accounts cannot save plans.")
st.download_button("Download kitchen prep sheet (CSV)",
                   edited[["Item", "Final quantity", "Kitchen note"]].to_csv(index=False),
                   f"prep_{date}.csv", "text/csv")
st.info("Never carry leftovers to the next service. Staff must still judge food safety.")
