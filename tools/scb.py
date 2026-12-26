"""Fetch tables from Statistics Sweden (SCB) through PxWebApi 2.

    python -m tools.scb search "electricity bidding zone"
    python -m tools.scb describe TAB78
    python -m tools.scb fetch TAB78 data.csv --select Elomrade=SE3 --select "Tid=from(2024M01)"

`fetch` writes the CSV and, beside it, a `.meta.json` file with the source, licence,
retrieval time, query, units and notes that a `measured` result has to state.
"""

import argparse
import itertools
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

API = "https://statistikdatabasen.scb.se/api/v2"
LICENSE = "CC0 1.0"
ATTEMPTS = 12


def get(path, params):
    """Return the JSON reply and its URL.

    SCB's servers sometimes answer 500, or 404 for a table that exists, and then answer the
    same request correctly, so those two are retried. A real 404 fails after the last attempt."""
    url = f"{API}/{path}?{urllib.parse.urlencode({'lang': 'en', **params})}"
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return json.load(response), url
        except urllib.error.HTTPError as error:
            if error.code not in (404, 500) or attempt == ATTEMPTS:
                raise RuntimeError(f"SCB answered {error.code} for {url}: {error.read().decode()[:300]}") from error
        time.sleep(1)


def data_params(dimensions, selection):
    """Build the query. SCB requires a choice for most dimensions, so the default is all values."""
    if unknown := set(selection) - set(dimensions):
        raise ValueError(f"unknown dimensions {sorted(unknown)}; the table has {dimensions}")
    chosen = {f"valueCodes[{name}]": selection.get(name, "*") for name in dimensions}
    return {"outputFormat": "json-stat2", **chosen}


def to_frame(dataset):
    """Turn a JSON-stat 2 dataset into one row per cell: a code column per dimension, value and status."""
    axes = []
    for name in dataset["id"]:
        index = dataset["dimension"][name]["category"]["index"]
        axes.append(sorted(index, key=index.get) if isinstance(index, dict) else index)
    frame = pd.DataFrame(list(itertools.product(*axes)), columns=dataset["id"])

    def cells(key):
        found = dataset.get(key) or {}
        if isinstance(found, str):
            return [found] * len(frame)
        if isinstance(found, list):
            return found
        return [found.get(str(i)) for i in range(len(frame))]

    values = cells("value")
    if len(values) != len(frame):
        raise ValueError(f"expected {len(frame)} values, got {len(values)}")
    frame["value"] = pd.to_numeric(pd.Series(values, dtype="object"))
    frame["status"] = cells("status")
    return frame


def notes(dataset):
    """Collect the footnotes on the table, its dimensions and single values, each with what it applies to."""
    found = [{"applies_to": "table", "note": note} for note in dataset.get("note", [])]
    for name, dimension in dataset["dimension"].items():
        found += [{"applies_to": name, "note": note} for note in dimension.get("note", [])]
        for code, texts in dimension["category"].get("note", {}).items():
            found += [{"applies_to": f"{name}={code}", "note": note} for note in texts]
    return found


def search(query):
    tables, number, pages = [], 1, 1
    while number <= pages:
        reply, _ = get("tables", {"query": query, "pageSize": 100, "pageNumber": number})
        tables += reply["tables"]
        pages = reply["page"]["totalPages"]
        number += 1
    return tables


def provenance(dataset, url):
    dimensions = dataset["dimension"]
    metrics = dataset.get("role", {}).get("metric", [])
    return {
        "source": dataset["source"],
        "publisher": "Statistics Sweden (SCB)",
        "table": dataset["extension"]["px"]["tableid"],
        "label": dataset["label"],
        "licence": LICENSE,
        "table_updated": dataset["updated"],
        "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "url": url,
        "units": {m: dimensions[m]["category"].get("unit") for m in metrics},
        "labels": {name: d["category"].get("label") for name, d in dimensions.items()},
        "notes": notes(dataset),
    }


def fetch(table, output, selection):
    metadata, _ = get(f"tables/{table}/metadata", {})
    dataset, url = get(f"tables/{table}/data", data_params(metadata["id"], selection))
    frame = to_frame(dataset)
    output = Path(output)
    frame.to_csv(output, index=False)
    meta = json.dumps(provenance(dataset, url), indent=2, ensure_ascii=False)
    output.with_suffix(".meta.json").write_text(meta + "\n", encoding="utf-8")
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("search").add_argument("query")
    commands.add_parser("describe").add_argument("table")
    fetch_command = commands.add_parser("fetch")
    fetch_command.add_argument("table")
    fetch_command.add_argument("output")
    fetch_command.add_argument("--select", action="append", default=[], metavar="DIMENSION=CODES")
    args = parser.parse_args()

    if args.command == "search":
        for table in search(args.query):
            print(table["id"], table["label"], sep="\t")
    elif args.command == "describe":
        metadata, _ = get(f"tables/{args.table}/metadata", {})
        print(metadata["label"], *(f"Note on {n['applies_to']}: {n['note']}" for n in notes(metadata)), sep="\n")
        for name in metadata["id"]:
            labels = metadata["dimension"][name]["category"]["label"]
            shown = [f"{code} = {label}" for code, label in labels.items()]
            if len(shown) > 40:
                shown = shown[:3] + ["..."] + shown[-3:]
            print(f"\n{name}", *shown, sep="\n  ")
    else:
        selection = dict(item.split("=", 1) for item in args.select)
        print(f"{len(fetch(args.table, args.output, selection))} rows written to {args.output}")


if __name__ == "__main__":
    main()
