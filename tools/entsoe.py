"""Fetch prices, load, generation and flows from the ENTSO-E Transparency Platform.

    python -m tools.entsoe price data/se3-price.csv --zone SE3 --start 2024-01-01 --end 2025-01-01
    python -m tools.entsoe load data/se3-load.csv --zone SE3 --start 2024-01-01 --end 2025-01-01
    python -m tools.entsoe generation data/se3-gen.csv --zone SE3 --start 2024-01-01 --end 2025-01-01
    python -m tools.entsoe flow data/se3-se4.csv --zone SE3 --to SE4 --start 2024-01-01 --end 2025-01-01

Dates are Swedish calendar days and `--end` is not included. Times in the CSV are UTC and mark
the start of each interval. A `.meta.json` file beside the CSV states source, query, units and gaps.

The data may not be cleared for redistribution. Write them to `data/`, which Git ignores.
"""

import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

API = "https://web-api.tp.entsoe.eu/api"
LOCAL = "Europe/Stockholm"
ATTEMPTS = 5
ZONES = {
    "SE1": "10Y1001A1001A44P", "SE2": "10Y1001A1001A45N", "SE3": "10Y1001A1001A46L", "SE4": "10Y1001A1001A47J",
    "NO1": "10YNO-1--------2", "NO3": "10YNO-3--------J", "NO4": "10YNO-4--------9", "FI": "10YFI-1--------U",
    "DK1": "10YDK-1--------W", "DK2": "10YDK-2--------M", "DE_LU": "10Y1001A1001A82H", "PL": "10YPL-AREA-----S",
    "LT": "10YLT-1001A0008Q",
}
TYPES = {
    "B01": "biomass", "B02": "lignite", "B03": "coal gas", "B04": "gas", "B05": "hard coal", "B06": "oil",
    "B07": "oil shale", "B08": "peat", "B09": "geothermal", "B10": "hydro pumped storage", "B11": "hydro run-of-river",
    "B12": "hydro reservoir", "B13": "marine", "B14": "nuclear", "B15": "other renewable", "B16": "solar",
    "B17": "waste", "B18": "wind offshore", "B19": "wind onshore", "B20": "other", "B25": "energy storage",
}
RESOLUTIONS = {"PT15M": "15min", "PT30M": "30min", "PT60M": "60min"}
UNITS = {"price": "EUR/MWh", "load": "MW", "generation": "MW", "flow": "MW"}


def query(kind, zone, to=None):
    area = ZONES[zone]
    if (to is None) == (kind == "flow"):
        raise ValueError("--to is required for flow and only used there")
    return {
        "price": {"documentType": "A44", "in_Domain": area, "out_Domain": area},
        "load": {"documentType": "A65", "processType": "A16", "outBiddingZone_Domain": area},
        "generation": {"documentType": "A75", "processType": "A16", "in_Domain": area},
        "flow": {"documentType": "A11", "in_Domain": ZONES.get(to), "out_Domain": area},
    }[kind]


def get(params):
    """Return the XML reply. In a cloud session the network proxy adds the token to the request."""
    headers = {"SECURITY_TOKEN": os.environ["ENTSOE_TOKEN"]} if os.environ.get("ENTSOE_TOKEN") else {}
    request = urllib.request.Request(f"{API}?{urllib.parse.urlencode(params)}", headers=headers)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            body = error.read()
            if error.code == 400 and b"No matching data found" in body:
                return body
            if (error.code < 500 and error.code != 429) or attempt == ATTEMPTS:
                raise RuntimeError(f"ENTSO-E answered {error.code}: {body.decode()[:600]}") from error
        except (urllib.error.URLError, TimeoutError):
            if attempt == ATTEMPTS:
                raise
        time.sleep(2**attempt)


def parse(xml):
    """Turn a reply into rows of time, resolution, type, direction and value.

    With curve type A03 a point that repeats the one before it is left out, so missing positions
    inside a period are filled with the last value."""
    root = ET.fromstring(xml)
    if root.tag.endswith("Acknowledgement_MarketDocument"):
        reason = root.findtext("{*}Reason/{*}text") or "no reason given"
        if "No matching data found" in reason:
            return []
        raise RuntimeError(f"ENTSO-E refused the request: {reason}")
    rows = []
    for series in root.iterfind("{*}TimeSeries"):
        # Some zones, such as DE_LU, also have a separate auction with other prices, numbered 2.
        if (series.findtext("{*}classificationSequence_AttributeInstanceComponent.position") or "1") != "1":
            continue
        curve = series.findtext("{*}curveType")
        currency, unit = series.findtext("{*}currency_Unit.name"), series.findtext("{*}price_Measure_Unit.name")
        if currency is not None and (currency, unit) != ("EUR", "MWH"):
            raise ValueError(f"unexpected price unit {currency}/{unit}")
        measure = series.findtext("{*}quantity_Measure_Unit.name")
        if measure not in (None, "MAW"):
            raise ValueError(f"unexpected quantity unit {measure}")
        code = series.findtext("{*}MktPSRType/{*}psrType")
        consumed = series.find("{*}outBiddingZone_Domain.mRID") is not None and code is not None
        for period in series.iterfind("{*}Period"):
            resolution = period.findtext("{*}resolution")
            step = RESOLUTIONS[resolution]
            times = pd.date_range(
                period.findtext("{*}timeInterval/{*}start"), period.findtext("{*}timeInterval/{*}end"),
                freq=step, inclusive="left",
            )
            points = {
                int(point.findtext("{*}position")): float(point.findtext("{*}price.amount") or point.findtext("{*}quantity"))
                for point in period.iterfind("{*}Point")
            }
            if curve != "A03" and len(points) != len(times):
                raise ValueError(f"expected {len(times)} points, got {len(points)}")
            if not points or min(points) != 1 or max(points) > len(times):
                raise ValueError("the points do not fit the period")
            last = None
            for position, moment in enumerate(times, 1):
                last = points.get(position, last)
                rows.append((moment, resolution, code and TYPES.get(code, code), "consumption" if consumed else None, last))
    return rows


def windows(start, end):
    """Split the period into calendar years, the most the API returns at once."""
    while start < end:
        stop = min(end, pd.Timestamp(year=start.year + 1, month=1, day=1, tz=LOCAL))
        yield start, stop
        start = stop


def tidy(rows, start, end):
    frame = pd.DataFrame(rows, columns=["time_utc", "resolution", "type", "direction", "value"])
    if frame.empty:
        raise RuntimeError("ENTSO-E has no data for this query")
    frame["time_utc"] = pd.to_datetime(frame["time_utc"], utc=True)
    frame = frame[(frame["time_utc"] >= start) & (frame["time_utc"] < end)].drop_duplicates()
    keys = ["type", "direction", "time_utc"]
    if frame.duplicated(keys).any():
        raise ValueError("ENTSO-E returned different values for the same time")
    return frame.sort_values(keys, ignore_index=True)


def gaps(frame, start, end):
    """List the stretches without data, per type and direction."""
    found = []
    for (kind, direction), group in frame.groupby(["type", "direction"], dropna=False):
        begins = group["time_utc"]
        ends = begins + pd.to_timedelta(group["resolution"].map(RESOLUTIONS))
        for left, right in zip([start.tz_convert("UTC"), *ends], [*begins, end.tz_convert("UTC")]):
            if left < right:
                found.append({
                    "type": None if pd.isna(kind) else kind, "direction": None if pd.isna(direction) else direction,
                    "from": left.isoformat(), "to": right.isoformat(),
                })
    return found


def fetch(kind, output, zone, start, end, to=None):
    start, end = pd.Timestamp(start, tz=LOCAL), pd.Timestamp(end, tz=LOCAL)
    if start >= end:
        raise ValueError("--start must be before --end")
    params, rows = query(kind, zone, to), []
    for left, right in windows(start, end):
        period = {k: t.tz_convert("UTC").strftime("%Y%m%d%H%M") for k, t in (("periodStart", left), ("periodEnd", right))}
        rows += parse(get({**params, **period}))
    frame = tidy(rows, start, end)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.dropna(axis="columns", how="all").to_csv(output, index=False)
    meta = {
        "source": "ENTSO-E Transparency Platform", "data": kind, "zone": zone, "to": to, "unit": UNITS[kind],
        "start": start.isoformat(), "end": end.isoformat(), "query": params,
        "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "redistribution": "not cleared: do not commit the data",
        "rows": len(frame), "resolutions": frame["resolution"].value_counts().to_dict(), "gaps": gaps(frame, start, end),
    }
    output.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return frame, meta


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=UNITS)
    parser.add_argument("output")
    parser.add_argument("--zone", choices=ZONES, required=True)
    parser.add_argument("--to", choices=ZONES, help="receiving zone, for flow")
    parser.add_argument("--start", required=True, help="first day, YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="day after the last, YYYY-MM-DD")
    args = parser.parse_args()
    frame, meta = fetch(args.kind, args.output, args.zone, args.start, args.end, args.to)
    print(f"{len(frame)} rows written to {args.output}, {len(meta['gaps'])} gaps")


if __name__ == "__main__":
    main()
