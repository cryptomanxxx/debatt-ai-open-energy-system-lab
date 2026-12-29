import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("fixed_vs_flexible", HERE / "analyse.py")
analyse = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyse)


def ramp(months=30, start="2020-01"):
    """A flexible price that equals the month's position: 0, 1, 2, ..."""
    index = pd.period_range(start, periods=months, freq="M")
    return pd.DataFrame({"a": np.arange(months, dtype=float)}, index=index)


def test_later_mean_covers_exactly_the_next_twelve_months():
    later = analyse.later_mean(ramp())["a"]
    assert later.iloc[0] == pytest.approx(np.mean(range(1, 13)))
    assert later.iloc[17] == pytest.approx(np.mean(range(18, 30)))
    assert later.iloc[18:].isna().all()


def test_later_mean_can_start_in_the_signing_month():
    assert analyse.later_mean(ramp(), first=0)["a"].iloc[0] == pytest.approx(np.mean(range(0, 12)))


def test_a_missing_month_removes_the_twelve_windows_that_need_it():
    prices = ramp(40)
    prices.iloc[20] = np.nan
    missing = analyse.later_mean(prices)["a"].iloc[:28].isna()
    assert list(np.flatnonzero(missing)) == list(range(8, 20))
    eleven = analyse.later_mean(prices, minimum=11)["a"]
    assert eleven.iloc[8] == pytest.approx(np.mean([m for m in range(9, 21) if m != 20]))


def test_weights_follow_the_calendar_month():
    shares = pd.Series(0.0, index=range(1, 13))
    shares[3] = 1.0  # only March counts
    later = analyse.later_mean(ramp(), shares=shares)["a"]
    assert later.iloc[0] == 2  # signed January 2020: March 2020
    assert later.iloc[2] == 14  # signed March 2020: March 2021


def test_bootstrap_is_exact_for_a_constant_and_skips_gaps():
    series = pd.Series([5.0] * 30 + [np.nan] * 5 + [5.0] * 25)
    assert analyse.block_bootstrap(series, 12, draws=200) == [5.0, 5.0]


def test_bootstrap_with_unit_blocks_matches_the_standard_error():
    values = np.random.default_rng(1).normal(size=400)
    low, high = analyse.block_bootstrap(values, 1, draws=4000)
    assert (high - low) / 2 == pytest.approx(1.96 * values.std() / 20, rel=0.1)


def test_committed_results_follow_from_the_committed_data():
    fixed, flexible = analyse.load_prices(HERE / "prices.csv")
    assert list(flexible.index[flexible.isna().any(axis=1)].astype(str)) == ["2021-01"]
    assert not fixed.isna().any(axis=None)
    results, premium = analyse.analyse(fixed, flexible, analyse.month_shares(HERE / "use.csv"))
    committed = json.loads((HERE / "results.json").read_text(encoding="utf-8"))

    def compare(a, b):
        if isinstance(b, dict):
            assert a.keys() == b.keys()
            for key in b:
                compare(a[key], b[key])
        elif isinstance(b, (list, float)):
            assert a == pytest.approx(b, abs=1e-3)
        else:
            assert a == b

    compare(results, committed)
    # One cell worked out from the raw file, without the code under test
    raw = pd.read_csv(HERE / "prices.csv")
    raw = raw[(raw.Elomrade == "SE3") & (raw.Kundkategori == 3)]
    later = raw[(raw.Avtalstyp == "rorligt") & raw.Tid.between("2018M01", "2018M12")].value
    offer = raw[(raw.Avtalstyp == "avtal1ar") & (raw.Tid == "2017M12")].value.item()
    assert len(later) == 12
    assert premium.loc["2017-12", ("SE3", 3)] == pytest.approx(offer - later.mean())


def test_figure_shows_the_committed_yearly_means_and_marks_2020_as_missing():
    figure_spec = importlib.util.spec_from_file_location("fixed_vs_flexible_figure", HERE / "figure.py")
    figure = importlib.util.module_from_spec(figure_spec)
    figure_spec.loader.exec_module(figure)
    results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    rows = dict(figure.bars(results))
    assert list(rows) == list(range(2013, 2026))
    assert rows[2020] is None
    assert {str(y): v for y, v in rows.items() if v is not None} == results["mean_by_signing_year"]
    texts = [text.get_text() for text in figure.draw(results).axes[0].texts]
    assert {"utelämnat", "−33,3", "+113,8"} <= set(texts)
