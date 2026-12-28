import io
import json
import urllib.error

import pandas as pd
import pytest

from tools import entsoe

NS = 'xmlns="urn:example"'


def series(points, resolution="PT60M", start="2024-01-01T23:00Z", end="2024-01-02T03:00Z", extra="", curve="A03"):
    cells = "".join(f"<Point><position>{i}</position><quantity>{v}</quantity></Point>" for i, v in points)
    return (
        f"<TimeSeries>{extra}<quantity_Measure_Unit.name>MAW</quantity_Measure_Unit.name><curveType>{curve}</curveType>"
        f"<Period><timeInterval><start>{start}</start><end>{end}</end></timeInterval>"
        f"<resolution>{resolution}</resolution>{cells}</Period></TimeSeries>"
    )


def document(*parts):
    return f"<Doc {NS}>{''.join(parts)}</Doc>".encode()


def values(rows):
    return [row[-1] for row in rows]


def test_left_out_points_repeat_the_value_before_also_at_the_end():
    rows = entsoe.parse(document(series([(1, 5), (3, 0)])))
    assert values(rows) == [5, 5, 0, 0]
    assert rows[0][0] == pd.Timestamp("2024-01-01T23:00Z") and rows[-1][0] == pd.Timestamp("2024-01-02T02:00Z")


def test_other_curves_must_be_complete():
    with pytest.raises(ValueError, match="expected 4 points"):
        entsoe.parse(document(series([(1, 5), (3, 0)], curve="A01")))


def test_points_must_fit_the_period():
    for points in ([(2, 5)], [(1, 5), (5, 6)], []):
        with pytest.raises(ValueError, match="do not fit"):
            entsoe.parse(document(series(points)))


def test_prices_must_be_in_euro_per_mwh():
    price = "<currency_Unit.name>{}</currency_Unit.name><price_Measure_Unit.name>MWH</price_Measure_Unit.name>"
    assert len(entsoe.parse(document(series([(1, 5)], extra=price.format("EUR"))))) == 4
    with pytest.raises(ValueError, match="SEK/MWH"):
        entsoe.parse(document(series([(1, 5)], extra=price.format("SEK"))))


def test_generation_keeps_type_and_separates_consumption():
    kind = "<MktPSRType><psrType>B10</psrType></MktPSRType>"
    used = kind + "<outBiddingZone_Domain.mRID>Z</outBiddingZone_Domain.mRID>"
    rows = entsoe.parse(document(series([(1, 5)], extra=kind), series([(1, 7)], extra=used)))
    assert {row[2:] for row in rows} == {("hydro pumped storage", None, 5.0), ("hydro pumped storage", "consumption", 7.0)}
    frame = entsoe.tidy(rows, pd.Timestamp("2024-01-01T23:00Z"), pd.Timestamp("2024-01-02T03:00Z"))
    assert len(frame) == 8


def test_no_data_is_empty_but_other_refusals_are_errors():
    def reply(text):
        return f"<Acknowledgement_MarketDocument {NS}><Reason><text>{text}</text></Reason></Acknowledgement_MarketDocument>"

    assert entsoe.parse(reply("No matching data found for Data item X")) == []
    with pytest.raises(RuntimeError, match="too many"):
        entsoe.parse(reply("too many instances"))


def test_conflicting_values_are_refused_and_repeats_dropped():
    start, end = pd.Timestamp("2024-01-01T23:00Z"), pd.Timestamp("2024-01-02T03:00Z")
    one = entsoe.parse(document(series([(1, 5)])))
    assert len(entsoe.tidy(one + one, start, end)) == 4
    with pytest.raises(ValueError, match="different values"):
        entsoe.tidy(one + entsoe.parse(document(series([(1, 6)]))), start, end)


def test_windows_follow_swedish_calendar_years():
    parts = list(entsoe.windows(pd.Timestamp("2023-06-01", tz=entsoe.LOCAL), pd.Timestamp("2025-01-01", tz=entsoe.LOCAL)))
    assert [right.isoformat() for _, right in parts] == ["2024-01-01T00:00:00+01:00", "2025-01-01T00:00:00+01:00"]


def test_fetch_clips_to_the_period_and_reports_gaps(tmp_path, monkeypatch):
    asked = []
    late = {"start": "2024-01-02T04:00Z", "end": "2024-01-03T02:00Z"}
    monkeypatch.setattr(entsoe, "get", lambda params: asked.append(params) or document(series([(1, 5)]), series([(1, 6)], **late)))
    frame, meta = entsoe.fetch("load", tmp_path / "new" / "load.csv", "SE3", "2024-01-02", "2024-01-03")
    assert (asked[0]["periodStart"], asked[0]["periodEnd"]) == ("202401012300", "202401022300")
    assert len(frame) == 4 + 19
    assert [(g["from"], g["to"]) for g in meta["gaps"]] == [("2024-01-02T03:00:00+00:00", "2024-01-02T04:00:00+00:00")]
    saved = json.loads((tmp_path / "new" / "load.meta.json").read_text())
    assert saved["unit"] == "MW" and "do not commit" in saved["redistribution"]


def test_flow_needs_both_zones():
    assert entsoe.query("flow", "SE3", "SE4")["in_Domain"] == entsoe.ZONES["SE4"]
    for kind, to in (("flow", None), ("price", "SE4")):
        with pytest.raises(ValueError):
            entsoe.query(kind, "SE3", to)


@pytest.mark.parametrize("code, calls", [(503, entsoe.ATTEMPTS), (429, entsoe.ATTEMPTS), (401, 1)])
def test_only_temporary_errors_are_retried(monkeypatch, code, calls):
    seen = []

    def fail(request, timeout):
        seen.append(request)
        raise urllib.error.HTTPError(request.full_url, code, "", {}, io.BytesIO(b"why"))

    monkeypatch.setattr(entsoe.urllib.request, "urlopen", fail)
    monkeypatch.setattr(entsoe.time, "sleep", lambda seconds: None)
    with pytest.raises(RuntimeError, match=str(code)):
        entsoe.get({"documentType": "A44"})
    assert len(seen) == calls


def test_only_the_first_day_ahead_auction_is_kept():
    tag = "<classificationSequence_AttributeInstanceComponent.position>{}</classificationSequence_AttributeInstanceComponent.position>"
    first, second = series([(1, 5)], extra=tag.format(1)), series([(1, 6)], extra=tag.format(2))
    assert values(entsoe.parse(document(second, first))) == [5, 5, 5, 5]
    assert entsoe.parse(document(second)) == []


@pytest.mark.parametrize("text, empty", [("No matching data found for X", True), ("Invalid parameter", False)])
def test_no_data_with_status_400_is_not_an_error(monkeypatch, text, empty):
    body = f"<Acknowledgement_MarketDocument {NS}><Reason><text>{text}</text></Reason></Acknowledgement_MarketDocument>"

    def fail(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 400, "", {}, io.BytesIO(body.encode()))

    monkeypatch.setattr(entsoe.urllib.request, "urlopen", fail)
    if empty:
        assert entsoe.parse(entsoe.get({})) == []
    else:
        with pytest.raises(RuntimeError, match="Invalid parameter"):
            entsoe.get({})
