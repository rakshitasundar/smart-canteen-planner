"""Loading, validating and reconciling canteen logs (FR-01, NFR-03)."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "data" / "canteen_log_synthetic.csv"
ITEMS_PATH = ROOT / "data" / "items.csv"

REQUIRED = ["service_date", "meal_slot", "item_id", "units_prepared", "units_sold",
            "leftover_units", "price_band", "event_flag", "day_type"]
NUMERIC = ["units_prepared", "units_sold", "leftover_units"]
ITEM_COLS = ["item_id", "item_name", "meal_slot", "price", "unit_cost",
             "shortage_penalty", "shelf_life_hours"]


def clean_log(raw: pd.DataFrame):
    """Return (clean rows, rejected rows with a reason, cleaning notes).
    The input frame is never changed."""
    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    df = raw.copy()
    notes = []
    defaults = {"weather": "clear", "other_disposal_units": 0, "disposal_note": "",
                "data_source": "unlabelled"}
    for col, value in defaults.items():
        if col not in df.columns:
            df[col] = value
            notes.append(f"Column '{col}' was absent; filled with '{value}'.")
        else:
            df[col] = df[col].fillna(value)
    for col in ["meal_slot", "item_id", "price_band", "event_flag", "day_type", "weather"]:
        df[col] = df[col].astype("string").str.strip()
    df["event_flag"] = df["event_flag"].fillna("none").replace({"0": "none", "": "none"})

    df["service_date"] = pd.to_datetime(df["service_date"], errors="coerce", format="mixed")
    for col in NUMERIC + ["other_disposal_units"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    reason = pd.Series("", index=df.index)

    def flag(mask, text):
        reason.loc[mask & (reason == "")] = text

    flag(df["service_date"].isna(), "invalid date")
    flag(df[["item_id", "meal_slot", "day_type"]].isna().any(axis=1), "missing item, slot or day type")
    nums = df[NUMERIC + ["other_disposal_units"]]
    flag(nums.isna().any(axis=1), "missing or non-numeric quantity")
    flag((nums < 0).any(axis=1), "negative quantity")
    flag(((nums % 1) != 0).any(axis=1) & nums.notna().all(axis=1), "quantity is not a whole number")
    flag((df["other_disposal_units"] > 0) & (df["disposal_note"].astype(str).str.strip() == ""),
         "disposal without a note")
    balance = df["units_sold"] + df["leftover_units"] + df["other_disposal_units"]
    flag(df["units_prepared"] != balance, "does not reconcile: prepared != sold + leftover + disposal")
    flag(df.duplicated(["service_date", "meal_slot", "item_id"]), "duplicate record")

    rejected = raw.loc[reason != ""].copy()
    rejected["reason"] = reason[reason != ""]
    clean = df.loc[reason == ""].copy()
    # A sell-out (nothing left) hides true demand.
    clean["stockout_flag"] = (clean["leftover_units"] == 0).astype(int)
    notes.append(f"{len(raw)} rows read, {len(clean)} accepted, {len(rejected)} rejected.")
    clean = clean.sort_values(["service_date", "item_id"]).reset_index(drop=True)
    return clean, rejected, notes


def check_items(items: pd.DataFrame) -> pd.DataFrame:
    """Validate the item and cost sheet."""
    missing = [c for c in ITEM_COLS if c not in items.columns]
    if missing:
        raise ValueError("Item sheet is missing: " + ", ".join(missing))
    items = items[ITEM_COLS].copy()
    for col in ["price", "unit_cost", "shortage_penalty", "shelf_life_hours"]:
        items[col] = pd.to_numeric(items[col], errors="coerce")
        if items[col].isna().any() or (items[col] < 0).any():
            raise ValueError(f"'{col}' must be a number of 0 or more for every item.")
    if (items["unit_cost"] <= 0).any():
        raise ValueError("unit_cost must be above 0.")
    if items["item_id"].duplicated().any():
        raise ValueError("item_id values must be unique.")
    return items.reset_index(drop=True)


def data_label(df: pd.DataFrame) -> str:
    sources = set(df["data_source"].astype(str).str.lower())
    if sources == {"synthetic"}:
        return "SYNTHETIC data: computer-generated, not real observations"
    if "synthetic" in sources:
        return "MIXED data: contains synthetic and other records"
    return "Uploaded data (source: " + ", ".join(sorted(sources)) + ")"
