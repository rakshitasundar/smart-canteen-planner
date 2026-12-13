import pandas as pd
import plotly.express as px
import streamlit as st

from src import data, models, ui

ui.hero("Model Evaluation", "Tested on weeks the model never saw")
ui.data_badge()
b = ui.bundle()
(a, z), (c, d) = b["train_range"], b["test_range"]
st.write(f"**Train:** {a:%d %b} to {z:%d %b %Y}. **Test:** {c:%d %b} to {d:%d %b %Y}. Random seed {models.SEED}.")
ui.cards([("Selected model", b["name"].split()[0], "chosen by cross-validation on train only"),
          ("Test MAE", f"{models.metrics(b['test']['demand_estimate'], b['test']['prediction'])['MAE']:.1f}", "units"),
          ("Baseline MAE", f"{models.metrics(b['test']['demand_estimate'], b['test']['baseline'])['MAE']:.1f}", "units"),
          ("Range coverage", f"{b['coverage']:.0f}%", "target 80%")])
st.dataframe(b["table"].round(2), hide_index=True, width="stretch")
st.caption("The model is picked using training data only. Another model may score better on the test weeks; "
           "switching to it after looking would bias the result. Errors are against estimated demand.")

t = b["test"].assign(error=lambda x: x["prediction"] - x["demand_estimate"],
                     Item=lambda x: x["item_id"].map(ui.items().set_index("item_id")["item_name"]))
st.subheader("Errors by subset")
by = st.selectbox("Group by", ["Item", "day_type", "event_flag", "weather", "stockout_flag"])
rows = [{by: k, "Rows": len(g), **models.metrics(g["demand_estimate"], g["prediction"])} for k, g in t.groupby(by)]
st.dataframe(pd.DataFrame(rows).round(2), hide_index=True, width="stretch")
ui.chart(px.scatter(t, x="demand_estimate", y="prediction", color="Item", title="Predicted vs estimated demand"))
st.subheader("Three largest errors")
st.dataframe(t.reindex(t["error"].abs().sort_values(ascending=False).index).head(3)
             [["service_date", "Item", "demand_estimate", "prediction", "error", "day_type", "event_flag", "weather"]],
             hide_index=True, width="stretch")

st.subheader("Mentor holdout test")
file = st.file_uploader("Upload unseen rows (same columns as the daily log)", type="csv")
if file:
    try:
        part = models.score_holdout(b, data.clean_log(pd.read_csv(file))[0])
        result = [{"Forecast": n, **models.metrics(part["demand_estimate"], part[col])}
                  for n, col in [("ML model", "prediction"), ("Baseline", "baseline")]]
        st.dataframe(pd.DataFrame(result).round(2), hide_index=True, width="stretch")
        st.download_button("Download predictions", part.to_csv(index=False), "holdout_predictions.csv")
    except Exception as err:
        st.error(f"Could not score this file: {err}")
