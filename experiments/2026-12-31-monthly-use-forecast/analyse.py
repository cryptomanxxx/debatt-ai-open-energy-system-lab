"""Compare forecasts of monthly electricity use with repeating last year's value (EN-002).

Run from the repository root:
    python experiments/2026-12-31-monthly-use-forecast/analyse.py
Reads use.csv, and writes results.json and test_forecasts.csv.
"""

import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SEED = 20261231
DRAWS = 10_000
YEAR = 12
HORIZONS = np.arange(1, YEAR + 1)
SELECTION = ("2004-12", "2017-12")
TEST = ("2018-12", "2025-10")
WINDOWS = {"drift": (3, 5, 10), "regression": (5, 10, 15)}
# Holt-Winters: weights for level, trend and season, and the damping of the trend.
GRID = np.array(list(itertools.product(
    (0.05, 0.1, 0.2, 0.4, 0.6), (0.0, 0.01, 0.05), (0.05, 0.1, 0.2, 0.4), (0.9, 0.98, 1.0))))
SCORE_FROM = "1995-01"


def load_use(path):
    """Return use in GWh, one value per month without gaps."""
    frame = pd.read_csv(path)
    series = pd.Series(frame["value"].to_numpy(dtype=float),
                       index=pd.PeriodIndex(frame["Tid"].str.replace("M", "-"), freq="M")).sort_index()
    months = pd.period_range(series.index[0], series.index[-1], freq="M")
    if not series.index.equals(months) or not (series > 0).all():
        raise ValueError("the series must have one positive value for every month")
    return series


def level_season(history, years, drift):
    """Last twelve months' mean plus average seasonal deviation, with or without yearly change."""
    blocks = history[-years * YEAR:].reshape(years, YEAR)
    means = blocks.mean(axis=1)
    forecast = means[-1] + (blocks - means[:, None]).mean(axis=0)
    if drift:
        # The deviations contain the trend within a year, so the level moves exactly one year ahead.
        forecast = forecast + (means[-1] - means[0]) / (years - 1)
    return forecast


def regression(history, years):
    """Least squares with one constant per calendar month and a linear trend."""
    n = years * YEAR
    dummies = np.tile(np.eye(YEAR), (years, 1))
    time = np.arange(n) / YEAR
    coefficients = np.linalg.lstsq(np.column_stack([dummies, time]), history[-n:], rcond=None)[0]
    return coefficients[:YEAR] + coefficients[YEAR] * (n + np.arange(YEAR)) / YEAR


def holt_winters(values, score_from, grid=GRID):
    """Additive Holt-Winters with damped trend. Row t holds the forecasts made after value t.

    All grid points run side by side. Each row uses the point with the lowest squared
    one-step error so far, counted from position `score_from`."""
    alpha, beta, gamma, phi = grid.T
    first, second = values[:YEAR].mean(), values[YEAR:2 * YEAR].mean()
    level = np.full(len(grid), first)
    trend = np.full(len(grid), (second - first) / YEAR)
    season = np.tile(values[:YEAR] - first, (len(grid), 1))
    damping = np.cumsum(phi[:, None] ** HORIZONS, axis=1)
    score = np.zeros(len(grid))
    forecasts = np.full((len(values), YEAR), np.nan)
    for t in range(YEAR, len(values)):
        month = t % YEAR
        expected = level + phi * trend
        error = values[t] - expected - season[:, month]
        if t >= score_from:
            score += error ** 2
        level = expected + alpha * error
        trend = phi * trend + alpha * beta * error
        season[:, month] += gamma * (1 - alpha) * error
        if t >= score_from:
            best = np.argmin(score)
            forecasts[t] = level[best] + trend[best] * damping[best] + season[best, (t + HORIZONS) % YEAR]
    return forecasts


def all_forecasts(use, origins):
    """Forecasts in GWh per model: one row per origin, one column per horizon."""
    days = use.index.days_in_month.to_numpy()
    logs = np.log(use.to_numpy() / days)
    ends = use.index.get_indexer(origins)
    ahead = np.array([(origins + h).days_in_month for h in HORIZONS]).T
    models = {f"drift_{k}": lambda x, k=k: level_season(x, k, True) for k in WINDOWS["drift"]}
    models |= {f"regression_{k}": lambda x, k=k: regression(x, k) for k in WINDOWS["regression"]}
    models |= {f"level_{k}": lambda x, k=k: level_season(x, k, False) for k in WINDOWS["drift"]}
    out = {name: np.exp([model(logs[:end + 1]) for end in ends]) * ahead for name, model in models.items()}
    out["holt_winters"] = np.exp(holt_winters(logs, use.index.get_loc(SCORE_FROM))[ends]) * ahead
    out["baseline"] = np.array([use.to_numpy()[end - YEAR + 1:end + 1] for end in ends])
    return out


def actuals(use, origins):
    ends = use.index.get_indexer(origins)
    return np.array([use.to_numpy()[end + 1:end + 1 + YEAR] for end in ends])


def reduction(model, baseline):
    """How much lower the mean absolute error is, as a share of the baseline's."""
    return 1 - model.sum() / baseline.sum()


def interval(model, baseline, block, draws=DRAWS, seed=SEED):
    """95% interval for the reduction, from circular blocks of consecutive origins."""
    n = len(model)
    starts = np.random.default_rng(seed).integers(0, n, size=(draws, -(-n // block)))
    index = (starts[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :n] % n
    a, b = model.sum(axis=1), baseline.sum(axis=1)
    return np.percentile(1 - a[index].sum(axis=1) / b[index].sum(axis=1), [2.5, 97.5]).tolist()


def verdict(low, high, target=0.10):
    return "supported" if low >= target else "contradicted" if high < target else "inconclusive"


def absolute_errors(use, period):
    origins = pd.period_range(*period, freq="M")
    actual = actuals(use, origins)
    forecasts = all_forecasts(use, origins)
    return origins, actual, forecasts, {name: np.abs(f - actual) for name, f in forecasts.items()}


def analyse(use):
    # Selection sees only the values up to 2018.
    _, _, _, past = absolute_errors(use[:"2018-12"], SELECTION)
    candidates = [name for name in past if name != "baseline" and not name.startswith("level_")]
    chosen = min(candidates, key=lambda name: past[name].mean())

    origins, actual, forecasts, errors = absolute_errors(use, TEST)
    model, baseline = errors[chosen], errors["baseline"]
    low, high = interval(model, baseline, 24)
    years = np.array([(origins + h).year for h in HORIZONS]).T
    results = {
        "unit": "GWh per month; reductions are shares of the baseline's mean absolute error",
        "selection": {"origins": len(past["baseline"]), "mae": {k: v.mean() for k, v in past.items()}},
        "chosen": chosen,
        "test": {
            "origins": len(origins),
            "forecasts": actual.size,
            "mean_use": actual.mean(),
            "mae_model": model.mean(),
            "mae_baseline": baseline.mean(),
            "reduction": reduction(model, baseline),
            "interval_95": [low, high],
            "bias_model": (forecasts[chosen] - actual).mean(),
            "bias_baseline": (forecasts["baseline"] - actual).mean(),
        },
        "hypothesis": verdict(low, high),
        "sensitivity": {
            "block_12": interval(model, baseline, 12),
            "block_36": interval(model, baseline, 36),
            "horizons_3_to_12": {
                "reduction": reduction(model[:, 2:], baseline[:, 2:]),
                "interval_95": interval(model[:, 2:], baseline[:, 2:], 24),
            },
        },
        "descriptive": {
            "by_horizon": {str(h): reduction(model[:, h - 1], baseline[:, h - 1]) for h in HORIZONS},
            "by_target_year": {
                str(y): {
                    "forecasts": int((years == y).sum()),
                    "mae_model": model[years == y].mean(),
                    "mae_baseline": baseline[years == y].mean(),
                    "reduction": reduction(model[years == y], baseline[years == y]),
                }
                for y in np.unique(years)
            },
            "test_all_models": {
                k: {"mae": v.mean(), "reduction": reduction(v, baseline)} for k, v in errors.items()
            },
        },
    }
    table = pd.DataFrame({
        "origin": np.repeat(origins.astype(str), YEAR),
        "horizon": np.tile(HORIZONS, len(origins)),
        "actual": actual.ravel(),
        "baseline": forecasts["baseline"].ravel(),
        chosen: forecasts[chosen].ravel(),
    })
    return results, table


def main():
    results, table = analyse(load_use(HERE / "use.csv"))
    rounded = json.loads(json.dumps(results), parse_float=lambda x: round(float(x), 4))
    (HERE / "results.json").write_text(json.dumps(rounded, indent=2) + "\n", encoding="utf-8")
    table.round(1).to_csv(HERE / "test_forecasts.csv", index=False)
    print(json.dumps(rounded, indent=2))


if __name__ == "__main__":
    main()
