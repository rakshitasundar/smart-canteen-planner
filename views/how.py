import streamlit as st

from src import ui

ui.hero("How It Works", "From yesterday's sales to tomorrow's cooking plan")
st.subheader("The problem")
st.write("Cook too much and food is wasted. Cook too little and students go without. "
         "This planner helps the manager find a sensible quantity for every dish.")
st.subheader("From data to decision")
ui.steps([("Daily log", "Prepared, sold and leftover"), ("Check", "Do the numbers add up?"),
          ("Sold-out fix", "Estimate the demand we could not see"), ("Forecast", "Predict demand and its range"),
          ("Cost rule", "Weigh waste, shortage and shelf life"), ("Manager", "Approve or change, then save")])
st.subheader("Three words to know")
for col, (word, meaning) in zip(st.columns(3), [
        ("Forecast", "The model's estimate of how many plates will be wanted."),
        ("Stock-out", "A dish runs out, so some people cannot get it."),
        ("Censoring", "When a dish sells out, sales show only the minimum demand, not the real demand.")]):
    col.info(f"**{word}**\n\n{meaning}")
st.subheader("Where to go")
st.table({"You want to": ["See the next plan", "Change and save quantities", "Compare costs", "Check the data",
                          "See demand patterns", "Understand one dish", "Check accuracy", "See saved plans",
                          "Record real counts"],
          "Open": ["Dashboard", "Forecast and Plan", "Cost Simulator", "Data and Ledger", "Insights",
                   "Item Details", "Model Evaluation", "History", "Spot Counts"]})
st.caption("The sample data is synthetic (computer-generated). Results are not real savings.")
