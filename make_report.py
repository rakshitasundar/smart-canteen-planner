"""Builds docs/final_report.pdf from the real results in docs/results.json."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

from src import data, models, store

r = json.load(open("docs/results.json"))
clean, _, _ = data.clean_log(pd.read_csv(data.LOG_PATH))
b = models.train(clean)
S = getSampleStyleSheet()
mine = json.load(open("docs/my_details.json", encoding="utf-8"))
spots = store.query("SELECT service_date,item_id,units_prepared,units_sold,leftover_units,sold_out_time,"
                    "observer,surprising,notes FROM spot_counts ORDER BY service_date")


def me(key):
    """Your own text from docs/my_details.json, or a visible TODO."""
    return str(mine.get(key, "")).strip().replace("&", "&amp;").replace("<", "&lt;") or "TODO"
story = []


def h(t): story.append(Paragraph(t, S["Heading2"]))
def p(t): story.extend([Paragraph(t, S["BodyText"]), Spacer(1, 4)])


def table(rows):
    df = pd.DataFrame(rows).round(2).fillna("-")
    df.columns = [c.replace("₹", "(Rs)") for c in df.columns]
    cells = [[Paragraph(str(v), S["Code"] if False else S["BodyText"]) for v in row]
             for row in [list(df.columns)] + df.values.tolist()]
    t = Table(cells, repeatRows=1)
    t.setStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C19B7C")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1E6DA")),
                ("VALIGN", (0, 0), (-1, -1), "TOP")])
    story.extend([t, Spacer(1, 8)])


def figure(name, title, draw):
    fig, ax = plt.subplots(figsize=(7, 2.9))
    draw(ax)
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(f"docs/evidence/{name}.png", dpi=160)
    plt.close(fig)
    story.extend([Image(f"docs/evidence/{name}.png", width=460, height=190), Spacer(1, 6)])


m = next(x for x in r["table"] if "selected" in x["Model"])
base = r["table"][0]
c0, c1 = r["costs"][0], r["costs"][1]
story.append(Paragraph("ML-05: Smart Canteen Food Waste Planner", S["Title"]))
h("1. Cover and abstract")
p(f"Student: {me('student_name')} &nbsp;&nbsp; ID: {me('student_id')} &nbsp;&nbsp; "
  f"Mentor: {me('mentor_name')} &nbsp;&nbsp; Date: {me('date')}")
p(f"Campus canteens must balance food waste against running out. This project forecasts next-service demand for "
  f"eight menu items and recommends preparation quantities. It uses {r['days']} service days of synthetic data "
  f"from June to November 2026. Logs are validated and reconciled, sold-out days are treated as censored demand, "
  f"and Ridge regression, random forest and gradient boosting are compared with a rolling same-weekday baseline "
  f"using a chronological split. The selected model, {r['model']}, had a test MAE of {m['MAE']:.1f} units against "
  f"{base['MAE']:.1f} for the baseline. A cost rule with shelf-life limits converts forecasts into quantities. "
  f"In simulation, waste plus lost-sales cost was Rs {c1['Total cost ₹']:,.0f} against Rs {c0['Total cost ₹']:,.0f} "
  f"for the baseline policy. A dashboard provides uncertainty ranges, event cancellation, manager overrides and "
  f"history. Results come from synthetic data and are not evidence of real savings.")

h("2. Problem and objectives")
p("Question: how much of each item should a campus canteen prepare to reduce waste without frequent stock-outs? "
  "Demand changes with exams, weather, events and popularity.")
p(f"Local context: {me('local_canteen_context')}")
p("Outcomes: reconciliation (FR-01), baseline and ML model (FR-02), safe quantity rule and censoring (FR-03), "
  "three-policy cost simulation (FR-04), uncertainty and override (FR-05). Scope: next-service forecast. "
  "Exclusion: no automated food-safety judgement. Stakeholders: manager, kitchen staff, students, administration.")

h("3. Literature and sources")
for ref in [
    "Arrow, K. J., Harris, T., Marschak, J. (1951). Optimal inventory policy. Econometrica 19(3), 250-272.",
    "Conrad, S. A. (1976). Sales data and the estimation of demand. Operational Research Quarterly 27(1), 123-127.",
    "Pedregosa, F. et al. (2011). Scikit-learn: machine learning in Python. JMLR 12, 2825-2830.",
    "Hyndman, R. J., Athanasopoulos, G. (2021). Forecasting: Principles and Practice, 3rd ed. OTexts."]:
    p(ref)
p("Data permission: synthetic data generated for this project (generate_data.py, seed 505); no real persons. "
  f"Spot count permission: {me('spot_count_permission')}")

h("4. Data and EDA")
p("Schema: service_date, meal_slot, item_id, units_prepared, units_sold, leftover_units, price_band, event_flag, "
  "day_type, weather, stockout_flag, other_disposal_units, disposal_note, data_source.")
p(f"Cleaning log: {r['rows']} rows accepted, {r['rejected']} rejected; reconciliation holds for accepted rows; "
  f"{r['stockouts']} rows are sold out (censored). Missing values: none in required fields. Outliers are kept.")
raw = pd.read_csv(data.LOG_PATH)
table(raw[["units_prepared", "units_sold", "leftover_units"]].describe().T.reset_index().rename(columns={"index": "Field"}))
hist = b["history"]
figure("fig1_daily", "Figure 1: total daily sales (units)",
       lambda ax: ax.plot(hist.groupby("service_date")["units_sold"].sum(), color="#A0683D"))
figure("fig2_items", "Figure 2: average estimated demand by item",
       lambda ax: ax.bar(*zip(*hist.groupby("item_id")["demand_estimate"].mean().items()), color="#6F6A37"))
figure("fig3_stockouts", "Figure 3: sold-out days by item (%)",
       lambda ax: ax.bar(*zip(*(100 * hist.groupby("item_id")["stockout_flag"].mean()).items()), color="#552C18"))
p("Leakage controls: same-day sales, leftovers and stock-out flag are not inputs; averages use earlier days only; "
  "the split is by date. Group structure: rows are grouped by item and meal slot.")

p("<b>Observed spot counts (real, recorded by the student):</b>")
if len(spots):
    table(spots.to_dict("records"))
    p(f"Observed days: {spots['service_date'].nunique()} (at least 2 needed).")
else:
    p("TODO: none recorded yet. Enter them on the Spot Counts page, then rebuild this report.")
p(f"Surprising demand day: {me('surprising_day_explanation')}")
h("5. Design and methods")
p("Architecture: CSV log -> validation -> censoring estimate -> past-only features -> model and baseline -> "
  "error-based range -> cost rule with shelf-life cap -> Streamlit dashboard with SQLite history.")
p(f"Split: train {r['train_range'][0]} to {r['train_range'][1]}, test {r['test_range'][0]} to {r['test_range'][1]}. "
  "Model selection: 4-fold time-series cross-validation inside the training period. The forecast is one service "
  "ahead, using actual earlier days. Range: 10th and 90th percentiles of each item's earlier out-of-sample "
  "actual/predicted ratios. Baseline: mean of the last four same weekdays.")
p("Rationale: the baseline mirrors what a manager can do by hand; Ridge is simple and explainable; the two tree "
  "models check for nonlinear effects. The target is demand relative to the item's recent average.")

h("6. Results and experiments")
table(r["table"])
table(r["by_item"])
p(f"Coverage of the 80% range on test data: {r['coverage']:.1f}%. The selected model was chosen before looking "
  "at test scores; a different model scoring lower on the test weeks was not swapped in.")
p("Simulated cost over the test period (estimated demand):")
table(r["costs"])
p("The manager-adjusted row equals ML until a manager changes quantities.")
p("Check against the generator's hidden true demand (possible only because the data is synthetic):")
table(r["truth_costs"])
t = b["test"].assign(error=lambda x: x["prediction"] - x["demand_estimate"])
worst = t.reindex(t["error"].abs().sort_values(ascending=False).index).head(3)
p("Three largest errors:")
table(worst[["service_date", "item_id", "demand_estimate", "prediction", "error", "day_type", "event_flag", "weather"]]
      .assign(service_date=lambda x: x["service_date"].dt.strftime("%Y-%m-%d")).to_dict("records"))
for w in worst.itertuples():
    way = "over" if w.error > 0 else "under"
    p(f"{w.service_date:%d %b}, {w.item_id}: the model {way}-predicted by {abs(w.error):.0f} units "
      f"({w.day_type} day, {w.weather} weather). A likely reason is that the combined effect of these "
      "conditions on this item was larger or smaller than the model learned from few similar days. "
      "This is a hypothesis, not a proven cause.")
p("Test log: see docs/evidence/pytest_log.txt and docs/traceability.md.")

h("7. Safety and limitations")
p("Privacy: no customer data. Passwords are stored as salted hashes. Data suitability: synthetic data has cleaner "
  "patterns than a real canteen. Censored demand is still likely under-estimated. Stock-outs remain frequent "
  f"({c1['Stock-out rate %']:.0f}% of item-days in simulation), because preparing enough to avoid them costs more "
  "waste under these assumptions. Ranges may be wrong after menu or calendar changes. Unseen day types or items "
  "are unreliable. The app gives no food-safety judgement.")
h("8. Conclusion and appendix")
p(f"On synthetic data the ML forecast reduced error and simulated cost against the rolling baseline. Most of the "
  f"saving comes from fewer lost sales; units wasted changed from {c0['Units wasted']} to {c1['Units wasted']}. "
  "Next steps: collect real daily logs, use a real event calendar, retrain monthly.")
p(f"My review and testing: {me('my_review_and_testing')}")
p("AI usage: an AI assistant (Claude) generated the data generator, code, tests, interface and report draft.")
p(f"Appendix: source files (see README). Repository link: {me('repository_link')}")
story.append(PageBreak())
h("Screenshots")
for name in ["login", "home", "forecast", "how", "eval", "data", "at01", "cancel", "at03"]:
    story.append(KeepTogether([Paragraph(name, S["BodyText"]), Image(f"docs/evidence/{name}.png", width=440, height=290)]))
SimpleDocTemplate("docs/final_report.pdf").build(story)
print("docs/final_report.pdf written")
