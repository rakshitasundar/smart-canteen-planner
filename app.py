"""Smart Canteen Food Waste Planner (ML-05). Run: streamlit run app.py"""
import streamlit as st

from src import store, ui

st.set_page_config(page_title="Canteen Planner", page_icon="🍲", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)


def login_screen():
    ui.login_backdrop()
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        ui.hero("🍲 Smart Canteen", "Cook what will be eaten. Waste less, run out less.")
        st.markdown("**A food waste planner that predicts how much of each dish a campus canteen should cook.**")
        ui.steps([("Record sales", "Daily prepared, sold and leftover"), ("Predict demand", "A model forecasts each dish"),
                  ("Cook the right amount", "Balance waste against running out")])
        first = store.user_count() == 0
        names = ["Create manager account"] if first else ["Sign in", "Register as viewer"]
        for tab, name in zip(st.tabs(names), names):
            with tab, st.form(name):
                user = st.text_input("Username")
                password = st.text_input("Password", type="password", help="At least 8 characters")
                if st.form_submit_button(name, type="primary", width="stretch"):
                    if name == "Sign in":
                        role = store.verify_user(user, password)
                        if not role:
                            st.error("Wrong username or password.")
                            return
                    else:
                        try:
                            role = store.create_user(user, password)
                        except ValueError as err:
                            st.error(str(err))
                            return
                    st.session_state.update(user=user.strip().lower(), role=role)
                    st.rerun()


if "user" not in st.session_state:
    st.navigation([st.Page(login_screen, title="Sign in")], position="hidden").run()
    st.stop()

pages = {
    "Plan": [("home", "Dashboard", "🏠"), ("forecast", "Forecast and Plan", "🔮"),
             ("simulator", "Cost Simulator", "⚖️")],
    "Understand": [("data_page", "Data and Ledger", "🗂️"), ("insights", "Insights", "📊"),
                   ("details", "Item Details", "🍛"), ("evaluation", "Model Evaluation", "🎯")],
    "Records": [("history", "History", "🕘"), ("spot", "Spot Counts", "📝"), ("how", "How It Works", "💡"), ("about", "About", "ℹ️")],
}
nav = st.navigation({group: [st.Page(f"views/{f}.py", title=t, icon=i, default=f == "home")
                             for f, t, i in entries] for group, entries in pages.items()})
with st.sidebar:
    st.caption(f"Signed in as {st.session_state.user} ({st.session_state.role})")
    if st.button("Sign out", width="stretch"):
        st.session_state.clear()
        st.rerun()
nav.run()
