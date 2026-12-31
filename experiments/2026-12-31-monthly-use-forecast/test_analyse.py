import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("monthly_use_forecast", HERE / "analyse.py")
analyse = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyse)


def growing_series(yearly=0.02, months=442):
    """Use whose logarithm per day is an exact season plus an exact linear trend."""
    index = pd.period_range("1990-01", periods=months, freq="M")
    t = np.arange(months)
    logs = 6 + 0.2 * np.cos(2 * np.pi * t / 12) + yearly * t / 12
    return pd.Series(np.exp(logs) * index.days_in_month, index=index)


def test_models_with_trend_are_exact_on_a_series_with_exact_trend_and_season():
    origins = pd.period_range("2018-07", "2019-06", freq="M")
    use = growing_series()
    forecasts = analyse.all_forecasts(use, origins)
    actual = analyse.actuals(use, origins)
    for name in ["drift_3", "drift_5", "drift_10", "regression_5", "regression_10", "regression_15"]:
        np.testing.assert_allclose(forecasts[name], actual, rtol=1e-9, err_msg=name)
    np.testing.assert_allclose(forecasts["holt_winters"], actual, rtol=0.005)
    assert (forecasts["level_5"] < actual).all()


def test_the_baseline_is_the_same_month_last_year():
    use = growing_series()
    origin = pd.period_range("2018-04", "2018-04", freq="M")
    expected = use["2017-05":"2018-04"].to_numpy()
    np.testing.assert_array_equal(analyse.all_forecasts(use, origin)["baseline"][0], expected)
    np.testing.assert_array_equal(analyse.actuals(use, origin)[0], use["2018-05":"2019-04"])


def test_no_forecast_uses_values_after_its_origin():
    use = growing_series()
    changed = use.copy()
    changed["2019-01":] *= 3
    origins = pd.period_range("2018-01", "2018-12", freq="M")
    before, after = analyse.all_forecasts(use, origins), analyse.all_forecasts(changed, origins)
    for name in before:
        np.testing.assert_array_equal(before[name], after[name], err_msg=name)


def test_reduction_interval_and_verdict():
    baseline = np.ones((83, 12))
    assert analyse.reduction(baseline * 0.8, baseline) == pytest.approx(0.2)
    assert analyse.interval(baseline * 0.8, baseline, 24, draws=50) == pytest.approx([0.2, 0.2])
    assert analyse.verdict(0.1, 0.3) == "supported"
    assert analyse.verdict(-0.1, 0.09) == "contradicted"
    assert analyse.verdict(0.0, 0.2) == "inconclusive"


def test_a_gap_in_the_series_is_refused(tmp_path):
    path = tmp_path / "use.csv"
    path.write_text("Tid,value\n2020M01,1\n2020M03,1\n")
    with pytest.raises(ValueError):
        analyse.load_use(path)


def test_the_committed_results_follow_from_the_committed_data():
    results, table = analyse.analyse(analyse.load_use(HERE / "use.csv"))
    saved = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    assert results["chosen"] == saved["chosen"]
    assert results["hypothesis"] == saved["hypothesis"]
    for key in ["mae_model", "mae_baseline", "reduction", "interval_95"]:
        assert results["test"][key] == pytest.approx(saved["test"][key], abs=1e-3)
    assert len(table) == saved["test"]["forecasts"] == len(pd.read_csv(HERE / "test_forecasts.csv"))
