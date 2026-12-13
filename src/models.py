"""Baseline, candidate models, chronological evaluation and uncertainty (FR-02)."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import TimeSeriesSplit

from .censoring import add_demand_estimate

SEED = 42
TEST_WEEKS = 6
FEATURES_NUM = ["lag_same_weekday", "lag_recent", "is_event", "is_rain", "trend"]


def add_lags(df: pd.DataFrame) -> pd.DataFrame:
    """Past-only features: shift(1) means today's sales are never used for today."""
    df = df.sort_values(["service_date", "item_id"]).reset_index(drop=True)
    by_dow = df.groupby(["item_id", df["service_date"].dt.dayofweek])["demand_estimate"]
    df["lag_same_weekday"] = by_dow.transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
    by_item = df.groupby("item_id")["demand_estimate"]
    df["lag_recent"] = by_item.transform(lambda s: s.shift(1).rolling(6, min_periods=1).mean())
    df["lag_same_weekday"] = df["lag_same_weekday"].fillna(df["lag_recent"])
    return df


def design_matrix(df: pd.DataFrame, meta: dict) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    X["lag_same_weekday"] = df["lag_same_weekday"]
    X["lag_recent"] = df["lag_recent"]
    X["is_event"] = (df["event_flag"] != "none").astype(int)
    X["is_rain"] = (df["weather"] == "rain").astype(int)
    X["trend"] = (df["service_date"] - meta["start"]).dt.days
    for item in meta["items"]:
        is_item = (df["item_id"] == item).astype(int)
        X[f"item_{item}"] = is_item
        # Each item may react differently to an event or rain.
        X[f"event_{item}"] = is_item * X["is_event"]
        X[f"rain_{item}"] = is_item * X["is_rain"]
    for d in range(7):
        X[f"dow_{d}"] = (df["service_date"].dt.dayofweek == d).astype(int)
    for t in meta["day_types"]:
        X[f"type_{t}"] = (df["day_type"] == t).astype(int)
    return X


# The models learn demand RELATIVE to the recent average (a ratio), so one model
# can serve both high-volume and low-volume items.
CANDIDATES = {
    "Ridge regression": lambda: Ridge(alpha=1.0),
    "Random forest": lambda: RandomForestRegressor(
        n_estimators=200, min_samples_leaf=3, random_state=SEED, n_jobs=1),
    "Gradient boosting": lambda: HistGradientBoostingRegressor(
        max_depth=3, learning_rate=0.05, max_iter=200, random_state=SEED),
}


def _scale(df):
    return df["lag_recent"].clip(lower=1)


def _fit(name, df, meta):
    model = CANDIDATES[name]()
    model.fit(design_matrix(df, meta), df["demand_estimate"] / _scale(df))
    return model


def _predict(model, df, meta):
    return np.clip(model.predict(design_matrix(df, meta)) * _scale(df).to_numpy(), 0, None)


def metrics(actual, predicted) -> dict:
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    err = predicted - actual
    return {"MAE": float(np.mean(np.abs(err))),
            "RMSE": float(np.sqrt(np.mean(err ** 2))),
            "WAPE %": float(100 * np.abs(err).sum() / max(actual.sum(), 1)),
            "Bias": float(np.mean(err))}


def train(clean: pd.DataFrame, closed_dates=()) -> dict:
    """Train on the past, test on the last TEST_WEEKS weeks."""
    closed = pd.to_datetime(list(closed_dates))
    usable = clean[~clean["service_date"].isin(closed)]
    if usable["service_date"].nunique() < 60:
        raise ValueError("Need at least 60 service days (about 10 weeks) to train and test.")
    df = add_lags(add_demand_estimate(usable))
    meta = {"start": df["service_date"].min(), "items": sorted(df["item_id"].unique()),
            "day_types": sorted(df["day_type"].unique())}
    ready = df.dropna(subset=["lag_recent"])
    cutoff = df["service_date"].max() - pd.Timedelta(weeks=TEST_WEEKS)
    train_df, test_df = ready[ready["service_date"] <= cutoff], ready[ready["service_date"] > cutoff]

    # Model selection uses ONLY the training period, in time order.
    dates = np.array(sorted(train_df["service_date"].unique()))
    splits = list(TimeSeriesSplit(n_splits=4).split(dates))
    cv, residuals = {}, {}
    for name in CANDIDATES:
        maes, ratios = [], []
        for tr, va in splits:
            a = train_df[train_df["service_date"].isin(dates[tr])]
            b = train_df[train_df["service_date"].isin(dates[va])]
            pred = _predict(_fit(name, a, meta), b, meta)
            maes.append(metrics(b["demand_estimate"], pred)["MAE"])
            ratios.append(pd.DataFrame({"item_id": b["item_id"].to_numpy(),
                                        "ratio": b["demand_estimate"].to_numpy() / np.maximum(pred, 1)}))
        cv[name] = float(np.mean(maes))
        residuals[name] = pd.concat(ratios)
    best = min(cv, key=cv.get)

    model = _fit(best, train_df, meta)
    test = test_df.copy()
    test["prediction"] = _predict(model, test, meta)
    test["baseline"] = test["lag_same_weekday"]
    # Uncertainty comes from past out-of-sample errors (actual / predicted) per item.
    ratios = {i: np.sort(g["ratio"].to_numpy()) for i, g in residuals[best].groupby("item_id")}
    ratios["_all"] = np.sort(residuals[best]["ratio"].to_numpy())
    test["p10"] = [p * quantile(ratios, i, 0.1) for i, p in zip(test["item_id"], test["prediction"])]
    test["p90"] = [p * quantile(ratios, i, 0.9) for i, p in zip(test["item_id"], test["prediction"])]

    table = [{"Model": "Baseline: rolling same weekday", "CV MAE (train)": None,
              **metrics(test["demand_estimate"], test["baseline"])}]
    for name in CANDIDATES:
        pred = _predict(_fit(name, train_df, meta), test, meta)
        table.append({"Model": name + (" (selected)" if name == best else ""),
                      "CV MAE (train)": cv[name], **metrics(test["demand_estimate"], pred)})
    coverage = float(100 * ((test["demand_estimate"] >= test["p10"] - 0.5) &
                            (test["demand_estimate"] <= test["p90"] + 0.5)).mean())
    return {"model": model, "name": best, "meta": meta, "ratios": ratios, "history": df,
            "test": test, "table": pd.DataFrame(table), "coverage": coverage,
            "train_range": (train_df["service_date"].min(), train_df["service_date"].max()),
            "test_range": (test["service_date"].min(), test["service_date"].max())}


def quantile(ratios: dict, item_id: str, q: float) -> float:
    values = ratios.get(item_id)
    if values is None or len(values) < 10:
        values = ratios["_all"]
    return float(np.quantile(values, q))


def forecast(bundle: dict, date, event="none", day_type="regular", weather="clear") -> pd.DataFrame:
    """Predict every item for one future service date."""
    date = pd.Timestamp(date)
    past = bundle["history"][bundle["history"]["service_date"] < date]
    rows = []
    for item in bundle["meta"]["items"]:
        h = past[past["item_id"] == item]
        if h.empty:
            continue
        same = h[h["service_date"].dt.dayofweek == date.dayofweek]["demand_estimate"].tail(4)
        recent = h["demand_estimate"].tail(6).mean()
        rows.append({"service_date": date, "item_id": item, "event_flag": event,
                     "day_type": day_type, "weather": weather, "lag_recent": recent,
                     "lag_same_weekday": same.mean() if len(same) else recent})
    frame = pd.DataFrame(rows)
    if frame.empty:
        raise ValueError("No history exists before this date.")
    frame["prediction"] = _predict(bundle["model"], frame, bundle["meta"])
    frame["baseline"] = frame["lag_same_weekday"]
    for label, q in [("p10", 0.1), ("p90", 0.9)]:
        frame[label] = [p * quantile(bundle["ratios"], i, q)
                        for i, p in zip(frame["item_id"], frame["prediction"])]
    return frame


def score_holdout(bundle: dict, holdout: pd.DataFrame) -> pd.DataFrame:
    """Score unseen rows (mentor holdout) with the already-trained model."""
    known = holdout[holdout["item_id"].isin(bundle["meta"]["items"])]
    if known.empty:
        raise ValueError("No holdout item_id matches the trained items.")
    start = known["service_date"].min()
    history = bundle["history"][bundle["history"]["service_date"] < start]
    combined = pd.concat([history[known.columns], known], ignore_index=True)
    combined = add_lags(add_demand_estimate(combined))
    part = combined[combined["service_date"] >= start].dropna(subset=["lag_recent"]).copy()
    part["prediction"] = _predict(bundle["model"], part, bundle["meta"])
    part["baseline"] = part["lag_same_weekday"]
    return part
