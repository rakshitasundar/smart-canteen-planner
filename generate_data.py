"""Generates SYNTHETIC canteen demand data (1 Jun - 30 Nov 2026). Not real observations.
Run: python generate_data.py   (standard library only, fixed seed = reproducible)
"""
import csv, math, random
from datetime import date, timedelta

SEED = 505  # change for a different team variant
random.seed(SEED)

# item_id, name, slot, price, unit_cost, shortage_penalty, shelf_life_hours, base_demand, price_band
ITEMS = [
    ("IT01", "Idli Plate", "breakfast", 30, 14, 15, 4, 90, "low"),
    ("IT02", "Masala Dosa", "breakfast", 50, 24, 25, 1, 60, "mid"),
    ("IT03", "Veg Meals", "lunch", 70, 40, 35, 4, 150, "high"),
    ("IT04", "Veg Biryani", "lunch", 80, 45, 40, 4, 80, "high"),
    ("IT05", "Curd Rice", "lunch", 40, 18, 20, 4, 50, "low"),
    ("IT06", "Samosa", "snacks", 15, 7, 8, 6, 110, "low"),
    ("IT07", "Veg Puff", "snacks", 20, 11, 10, 8, 70, "low"),
    ("IT08", "Tea", "snacks", 12, 5, 6, 1, 180, "low"),
]
HOLIDAYS = {date(2026, 8, 15), date(2026, 9, 14), date(2026, 10, 2),
            date(2026, 10, 20), date(2026, 11, 8), date(2026, 11, 9)}  # assumed closures
EXAMS = [(date(2026, 8, 17), date(2026, 8, 22)), (date(2026, 10, 5), date(2026, 10, 10)),
         (date(2026, 11, 16), date(2026, 11, 28))]
EVENTS = {date(2026, 7, 17), date(2026, 8, 7), date(2026, 9, 4), date(2026, 9, 25),
          date(2026, 10, 16), date(2026, 11, 6)}

rows, truth = [], []
history = {}
d = date(2026, 6, 1)
while d <= date(2026, 11, 30):
    if d.weekday() == 6 or d in HOLIDAYS:  # Sunday / holiday: closed
        d += timedelta(days=1)
        continue
    exam = any(a <= d <= b for a, b in EXAMS)
    event = d in EVENTS
    rain = random.random() < (0.35 if d.month >= 10 else 0.15)
    day_type = "exam" if exam else "saturday" if d.weekday() == 5 else "regular"
    for iid, name, slot, price, cost, pen, life, base, band in ITEMS:
        mu = base * [1.05, 1.0, 1.02, 1.0, 0.92, 0.6][d.weekday()]
        if exam: mu *= {"breakfast": 0.85, "lunch": 0.8, "snacks": 1.15}[slot]
        if event: mu *= 1.3
        if rain: mu *= {"IT08": 1.3, "IT06": 1.2, "IT05": 0.75}.get(iid, 0.93)
        demand = max(0, round(random.gauss(mu, mu * 0.11)))
        # Simulated manager habit: average of the last 6 same-weekday sales + small buffer
        past = history.get((iid, d.weekday()), [])[-6:]
        guess = sum(past) / len(past) if past else base
        prepared = max(10, round(guess * random.uniform(1.04, 1.30)))
        disposal = random.randint(1, 4) if random.random() < 0.015 else 0
        sold = min(demand, prepared - disposal)
        leftover = prepared - sold - disposal
        stockout = int(leftover == 0 and demand >= sold)
        history.setdefault((iid, d.weekday()), []).append(sold)
        rows.append([d.isoformat(), slot, iid, prepared, sold, leftover, band,
                     "college_event" if event else "none", day_type,
                     "rain" if rain else "clear", stockout, disposal,
                     "spillage" if disposal else "", "synthetic"])
        truth.append([d.isoformat(), iid, demand])
    d += timedelta(days=1)

def write(path, header, data):
    import os
    os.makedirs("data", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(data)

write("data/canteen_log_synthetic.csv",
      ["service_date", "meal_slot", "item_id", "units_prepared", "units_sold", "leftover_units",
       "price_band", "event_flag", "day_type", "weather", "stockout_flag",
       "other_disposal_units", "disposal_note", "data_source"], rows)
write("data/items.csv",
      ["item_id", "item_name", "meal_slot", "price", "unit_cost", "shortage_penalty",
       "shelf_life_hours"], [i[:7] for i in ITEMS])
write("data/hidden_true_demand.csv", ["service_date", "item_id", "true_demand"], truth)

assert all(r[3] == r[4] + r[5] + r[11] for r in rows), "reconciliation failed"
print(len(rows), "rows,", len({r[0] for r in rows}), "service days,",
      sum(r[10] for r in rows), "stock-out rows")
