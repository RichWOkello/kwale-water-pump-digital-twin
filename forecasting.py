"""Chronological one-week volume modelling and causal review signals."""
from dataclasses import dataclass
import math

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, IsolationForest, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

SEED = 42
TRAIN_END = 36
CALIBRATION_END = 52
FEATURES = ["lag1", "lag2", "lag3", "lag4", "history_mean", "sin_week", "cos_week"]
BASELINES = {"persistence": "lag1", "historical_mean": "history_mean"}


@dataclass
class ForecastReport:
    validation: pd.DataFrame
    test: pd.DataFrame
    validation_metrics: dict
    test_metrics: dict
    selected: str
    radius: float
    calibration_rows: int
    observed_coverage: float
    importance: dict
    next_week: pd.DataFrame


def model_candidates():
    return {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(n_estimators=120, min_samples_leaf=6,
                                              random_state=SEED, n_jobs=2),
        "gradient_boosting": HistGradientBoostingRegressor(
            max_iter=100, early_stopping=False, random_state=SEED),
        "xgboost": XGBRegressor(n_estimators=120, max_depth=4, learning_rate=.06,
                                random_state=SEED, n_jobs=2),
    }


def metrics(rows, columns):
    return {
        name: {
            "MAE": float(mean_absolute_error(rows.volume, rows[name])),
            "RMSE": float(np.sqrt(mean_squared_error(rows.volume, rows[name]))),
            "R2": float(r2_score(rows.volume, rows[name], force_finite=False))
            if len(rows) > 1 and rows.volume.nunique() > 1 else None,
            "bias": float((rows[name] - rows.volume).mean()),
        }
        for name in columns
    }


def forecast_report(features, coverage=.9):
    if not 0 < coverage < 1:
        raise ValueError("Interval coverage must lie between zero and one.")
    eligible = features.dropna(subset=["volume", *FEATURES])
    train = eligible[eligible.period <= TRAIN_END]
    validation = eligible[eligible.period.between(TRAIN_END + 1, CALIBRATION_END)].copy()
    test = eligible[eligible.period > CALIBRATION_END].copy()
    if min(len(train), len(validation), len(test)) < 10:
        raise ValueError("At least ten eligible rows are required in each chronological segment.")
    models = model_candidates()
    for name, field in BASELINES.items():
        validation[name] = validation[field]
        test[name] = test[field]
    for name, model in models.items():
        model.fit(train[FEATURES], train.volume)
        for target in (validation, test):
            target[name] = model.predict(target[FEATURES]).clip(min=0)
    names = [*BASELINES, *models]
    validation_metrics = metrics(validation, names)
    winner = min(names, key=lambda name: validation_metrics[name]["MAE"])
    # Reuse of the selection segment makes these empirical intervals, not a coverage guarantee.
    residual = (validation.volume - validation[winner]).abs().sort_values()
    rank = min(len(residual), math.ceil((len(residual) + 1) * coverage))
    radius = float(residual.iloc[rank - 1])
    test["prediction"] = test[winner]
    test["lower"] = (test.prediction - radius).clip(lower=0)
    test["upper"] = test.prediction + radius
    importance = {}
    if winner in models:
        permuted = permutation_importance(
            models[winner], test[FEATURES], test.volume, scoring="neg_mean_absolute_error",
            n_repeats=5, random_state=SEED,
        )
        importance = dict(zip(FEATURES, map(float, permuted.importances_mean)))
    else:
        importance = {BASELINES[winner]: None}
    next_week = next_forecasts(features, eligible, winner, radius)
    return ForecastReport(
        validation, test, validation_metrics, metrics(test, names), winner, radius,
        len(residual), float(test.volume.between(test.lower, test.upper).mean()), importance,
        next_week,
    )


def next_forecasts(features, eligible, winner, radius):
    """Forecast the first source slot after the published archive at one fixed origin."""
    end = int(features.period.max())
    by_pump = features.set_index(["pumpid", "period"]).volume.unstack("period")
    next_week = pd.DataFrame({f"lag{lag}": by_pump[end + 1 - lag] for lag in range(1, 5)})
    next_week["history_mean"] = by_pump.mean(axis=1)
    next_week["sin_week"] = np.sin(2 * np.pi * (end % 52) / 52)
    next_week["cos_week"] = np.cos(2 * np.pi * (end % 52) / 52)
    next_week = next_week.dropna(subset=FEATURES).copy()
    next_week["period"] = end + 1
    if winner in BASELINES:
        next_week["prediction"] = next_week[BASELINES[winner]]
    elif not next_week.empty:
        model = model_candidates()[winner].fit(eligible[FEATURES], eligible.volume)
        next_week["prediction"] = model.predict(next_week[FEATURES]).clip(min=0)
    else:
        next_week["prediction"] = pd.Series(dtype=float)
    next_week["lower"] = (next_week.prediction - radius).clip(lower=0)
    next_week["upper"] = next_week.prediction + radius
    return next_week.reset_index()[["pumpid", "period", "prediction", "lower", "upper"]]


def isolation_review(features):
    """Score future deviations with a 2014-only fit and observed targets."""
    frame = features.copy()
    frame["deviation"] = frame.volume - frame.past_median
    fields = ["deviation", "past_median", "past_mad"]
    eligible = frame[fields].dropna()
    reference = eligible.loc[frame.loc[eligible.index, "period"].le(CALIBRATION_END)]
    scored = eligible.loc[frame.loc[eligible.index, "period"].gt(CALIBRATION_END)]
    frame["isolation_score"] = np.nan
    if len(reference) >= 20 and not scored.empty:
        model = IsolationForest(n_estimators=100, contamination=.03, random_state=SEED, n_jobs=2)
        model.fit(reference)
        frame.loc[scored.index, "isolation_score"] = -model.decision_function(scored)
    frame["isolation_review"] = frame.isolation_score.gt(0)
    return frame.drop(columns="deviation")


def pump_summary(frame):
    grouped = frame.groupby("pumpid")
    result = grouped.volume.agg(observed_weeks="count", median="median")
    result["reporting_fraction"] = result.observed_weeks / grouped.size()
    result["rolling_flags"] = grouped.review.sum()
    result["isolation_flags"] = grouped.isolation_review.sum()
    first = grouped.volume.quantile(.25)
    third = grouped.volume.quantile(.75)
    result["consistency"] = (1 / (1 + (third - first) / result["median"])).where(
        result["median"].gt(0) & result.observed_weeks.ge(8))
    return result.reset_index()
