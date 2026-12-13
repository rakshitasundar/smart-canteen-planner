import datetime as dt

import pandas as pd
import streamlit as st

from src import data, store, ui

ui.hero("Data and Ledger", "Upload, validate, reconcile and correct closure days")
ui.data_badge()

tab_ledger, tab_upload, tab_close, tab_items = st.tabs(["Ledger", "Upload", "Closure days", "Items and costs"])
clean, rejected, notes = ui.clean_data()

with tab_ledger:
    ui.cards([("Accepted rows", f"{len(clean):,}", "reconciled"), ("Rejected rows", len(rejected), "see below"),
              ("Service days", clean["service_date"].nunique(), "in the log"),
              ("Sold-out rows", int(clean["stockout_flag"].sum()), "true demand hidden")])
    st.caption("Rule: prepared = sold + leftover + documented other disposal.")
    st.dataframe(clean, hide_index=True, width="stretch",
                 column_config={"service_date": st.column_config.DateColumn("service_date")})
    if len(rejected):
        st.error("These rows were excluded:")
        st.dataframe(rejected, hide_index=True, width="stretch")
    st.download_button("Download cleaning log", "\n".join(notes) + "\n\n" + rejected.to_csv(index=False),
                       "cleaning_log.txt")
    st.download_button("Download reconciled ledger", clean.to_csv(index=False), "ledger.csv", "text/csv")

with tab_upload:
    st.write("Required columns: " + ", ".join(data.REQUIRED))
    st.caption("An upload is used for this session only. The original files are never changed.")
    file = st.file_uploader("Daily log CSV", type="csv", disabled=not ui.is_manager())
    if file and st.button("Use this file", type="primary"):
        try:
            frame = pd.read_csv(file)
            ok = data.clean_log(frame)[0]
            if ok.empty:
                raise ValueError("No row passed validation.")
            st.session_state.uploaded_log = frame
            st.rerun()
        except Exception as err:  # show any parsing problem to the user
            st.error(f"Could not use this file: {err}")
    if "uploaded_log" in st.session_state and st.button("Go back to the sample data"):
        del st.session_state.uploaded_log
        st.rerun()

with tab_close:
    st.write("Mark unusual closure days. They are left out of training and evaluation.")
    with st.form("closure", clear_on_submit=True):
        day = st.date_input("Date", clean["service_date"].max().date())
        why = st.text_input("Reason")
        if st.form_submit_button("Mark as closed", disabled=not ui.is_manager()):
            if not why.strip():
                st.error("Please give a reason.")
            else:
                store.execute("INSERT OR REPLACE INTO closures VALUES (?,?,?)",
                              (str(day), why.strip(), st.session_state.user))
                st.rerun()
    closed = store.query("SELECT * FROM closures ORDER BY service_date")
    st.dataframe(closed, hide_index=True, width="stretch")
    if len(closed) and ui.is_manager():
        pick = st.selectbox("Undo a closure", closed["service_date"])
        if st.button("Remove closure"):
            store.execute("DELETE FROM closures WHERE service_date=?", (pick,))
            st.rerun()

with tab_items:
    st.write("Your team's item set and cost matrix. Edit, then apply.")
    edited = st.data_editor(ui.items(), num_rows="dynamic", hide_index=True, width="stretch")
    if st.button("Apply cost sheet", disabled=not ui.is_manager()):
        try:
            st.session_state.item_sheet = data.check_items(edited.dropna(how="all"))
            st.success("Applied for this session. To keep it, download it and replace data/items.csv.")
        except ValueError as err:
            st.error(str(err))
    st.download_button("Download items.csv", edited.to_csv(index=False), "items.csv", "text/csv")
