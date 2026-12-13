import streamlit as st

from src import store, ui

ui.hero("History", "Every saved plan and override")
plans = store.query("SELECT saved_at,saved_by,service_date,item_name,event,day_type,weather,"
                    "forecast,recommended,final_qty,reason FROM plans ORDER BY id DESC")
if plans.empty:
    st.info("Nothing saved yet. Save a plan in Forecast and Plan.")
    st.stop()
a, b = st.columns(2)
item = a.multiselect("Item", sorted(plans["item_name"].unique()))
only = b.toggle("Only overrides")
if item:
    plans = plans[plans["item_name"].isin(item)]
if only:
    plans = plans[plans["final_qty"] != plans["recommended"]]
st.dataframe(plans, hide_index=True, width="stretch")
st.download_button("Download history (CSV)", plans.to_csv(index=False), "history.csv", "text/csv")
