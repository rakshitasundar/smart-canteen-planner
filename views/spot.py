import streamlit as st

from src import models, store, ui

ui.hero("Observed Spot Counts", "Real counts you record yourself in the canteen")
st.write("Your SRS asks for **2 days of real spot counts** with synthetic data, and one **surprising demand day**.")
items = ui.items()
with st.form("spot", clear_on_submit=True):
    a, b, c = st.columns(3)
    day = a.date_input("Date observed", max_value="today")
    name = b.selectbox("Item", items["item_name"])
    who = c.text_input("Observer")
    d, e, f, g = st.columns(4)
    prepared = d.number_input("Prepared", 0, step=1)
    sold = e.number_input("Sold", 0, step=1)
    left = f.number_input("Leftover", 0, step=1)
    out = g.text_input("Sold-out time (if any)")
    odd = st.checkbox("This was a surprising demand day")
    note = st.text_area("Notes (what happened?)")
    if st.form_submit_button("Save count", type="primary", disabled=not ui.is_manager()):
        if not who.strip() or prepared == 0:
            st.error("Enter the observer and the prepared quantity.")
        elif prepared != sold + left:
            st.error("Does not reconcile: prepared must equal sold + leftover. Put any other disposal in a separate record.")
        else:
            item_id = items.loc[items["item_name"] == name, "item_id"].iloc[0]
            store.execute("INSERT INTO spot_counts(service_date,item_id,units_prepared,units_sold,leftover_units,"
                          "sold_out_time,observer,surprising,notes) VALUES (?,?,?,?,?,?,?,?,?)",
                          (str(day), item_id, prepared, sold, left, out, who.strip(), int(odd), note))
            st.success("Saved.")
rows = store.query("SELECT * FROM spot_counts ORDER BY service_date")
st.metric("Observed days recorded", f"{rows['service_date'].nunique()} of 2")
st.dataframe(rows, hide_index=True, width="stretch")
if len(rows):
    st.subheader("Your counts against the model")
    b = ui.bundle()
    result = []
    for r in rows.itertuples():
        if r.item_id in b["meta"]["items"]:
            fc = models.forecast(b, r.service_date)
            f = fc[fc["item_id"] == r.item_id].iloc[0]
            result.append({"Date": r.service_date, "Item": r.item_id, "Model forecast": round(f["prediction"]),
                           "You observed sold": r.units_sold, "Sold out": "Yes" if r.leftover_units == 0 else "No"})
    st.dataframe(result, hide_index=True, width="stretch")
    st.caption("Forecasts assume a regular, clear day with no event. The model learned from synthetic data, "
               "so differences from your real canteen are expected. If sold out, real demand may be higher.")
st.download_button("Download observed counts", rows.to_csv(index=False), "observed_spot_counts.csv", "text/csv")
