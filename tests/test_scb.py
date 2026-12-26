import io
import json
import urllib.error

import pytest

from tools import scb

DATASET = {
    "label": "Example",
    "source": "Agency",
    "updated": "2026-01-01T00:00:00Z",
    "id": ["Area", "Measure", "Time"],
    "dimension": {
        "Area": {"category": {"index": {"B": 1, "A": 0}, "label": {"A": "a", "B": "b"}}},
        "Measure": {"category": {"index": ["M"], "unit": {"M": {"base": "GWh"}}}},
        "Time": {"category": {"index": {"2025": 0, "2026": 1}}},
    },
    "role": {"metric": ["Measure"]},
    "extension": {"px": {"tableid": "TAB1"}},
    "value": [1, 2, None, 4],
    "status": {"2": ".."},
}


def test_cells_are_matched_to_the_right_codes():
    frame = scb.to_frame(DATASET)
    assert frame[["Area", "Time"]].values.tolist() == [["A", "2025"], ["A", "2026"], ["B", "2025"], ["B", "2026"]]
    assert frame["value"].isna().tolist() == [False, False, True, False]
    assert frame["value"].dropna().tolist() == [1, 2, 4]
    assert frame["status"][2] == ".."


def test_sparse_values_are_supported():
    frame = scb.to_frame({**DATASET, "value": {"3": 4}})
    assert frame["value"].isna().sum() == 3
    assert frame["value"][3] == 4


def test_incomplete_values_are_rejected():
    with pytest.raises(ValueError):
        scb.to_frame({**DATASET, "value": [1, 2]})


def test_one_status_can_cover_every_cell():
    assert scb.to_frame({**DATASET, "status": "p"})["status"].tolist() == ["p"] * 4


def test_notes_on_dimensions_and_values_are_kept():
    area = {**DATASET["dimension"]["Area"], "note": ["on areas"]}
    area["category"] = {**area["category"], "note": {"B": ["on B"]}}
    dataset = {**DATASET, "note": ["on all"], "dimension": {**DATASET["dimension"], "Area": area}}
    assert [(n["applies_to"], n["note"]) for n in scb.notes(dataset)] == [
        ("table", "on all"),
        ("Area", "on areas"),
        ("Area=B", "on B"),
    ]


def test_search_follows_every_page(monkeypatch):
    def get(path, params):
        return {"tables": [params["pageNumber"]], "page": {"totalPages": 3}}, "url"

    monkeypatch.setattr(scb, "get", get)
    assert scb.search("x") == [1, 2, 3]


def test_unselected_dimensions_default_to_all_values():
    params = scb.data_params(["Area", "Time"], {"Time": "top(2)"})
    assert params == {"outputFormat": "json-stat2", "valueCodes[Area]": "*", "valueCodes[Time]": "top(2)"}


def test_misspelled_dimension_is_rejected():
    with pytest.raises(ValueError):
        scb.data_params(["Area"], {"Aera": "A"})


def test_provenance_states_what_a_measured_result_needs():
    meta = scb.provenance(DATASET, "https://example.org")
    assert meta["source"] == "Agency"
    assert meta["units"] == {"Measure": {"M": {"base": "GWh"}}}
    assert meta["licence"] and meta["retrieved"] and meta["url"]


def answer_with(monkeypatch, codes):
    """Let SCB answer with these status codes in turn, and return the list of calls made."""
    calls = []

    def urlopen(url, timeout):
        calls.append(url)
        code = codes[len(calls) - 1]
        if code != 200:
            raise urllib.error.HTTPError(url, code, "error", {}, io.BytesIO(b"details"))
        return io.BytesIO(json.dumps({"ok": True}).encode())

    monkeypatch.setattr(scb.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(scb.time, "sleep", lambda seconds: None)
    return calls


def test_intermittent_errors_are_retried(monkeypatch):
    calls = answer_with(monkeypatch, [500, 404, 200])
    assert scb.get("tables", {})[0] == {"ok": True}
    assert len(calls) == 3


def test_a_bad_request_fails_at_once_with_the_reason(monkeypatch):
    calls = answer_with(monkeypatch, [400])
    with pytest.raises(RuntimeError, match="400.*details"):
        scb.get("tables", {})
    assert len(calls) == 1


def test_a_lasting_error_is_reported(monkeypatch):
    calls = answer_with(monkeypatch, [404] * scb.ATTEMPTS)
    with pytest.raises(RuntimeError, match="404"):
        scb.get("tables", {})
    assert len(calls) == scb.ATTEMPTS
