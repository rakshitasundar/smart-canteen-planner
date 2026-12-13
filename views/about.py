import streamlit as st

from src import ui

ui.hero("About", "Smart Canteen Food Waste Planner, project ML-05")
st.markdown("""
**Question:** how much of each item should a campus canteen prepare to reduce waste without frequent stock-outs?

**Decision user:** the canteen manager. **Output:** next-service demand, an 80% range and a preparation quantity.

**Not included:** food-safety judgements, automatic ordering, personal data about customers.

**Flow:** daily log → validation and reconciliation → stock-out censoring → past-only features →
model and baseline → uncertainty from past errors → cost rule with shelf-life cap → manager decision.
""")
