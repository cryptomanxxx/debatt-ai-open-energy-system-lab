# Tools and data

What to work on: see the [research backlog](research-backlog.md).

## Setup

Use Python 3.13, as CI does, in a virtual environment outside the repository:

```bash
uv venv --python 3.13 ~/.venvs/energy
uv pip install --python ~/.venvs/energy/bin/python -r requirements.txt
~/.venvs/energy/bin/python -m pytest -q
```

NumPy, pandas, SciPy and Matplotlib (for figures) are installed. For optimisation, such as storage dispatch, `scipy.optimize.linprog` and `milp` use the HiGHS solver.

## Official statistics: SCB

`tools/scb.py` needs no key. Run it from the repository root:

```bash
python -m tools.scb search "electricity bidding zone"
python -m tools.scb describe TAB78
python -m tools.scb fetch TAB78 experiments/<name>/data.csv --select Elomrade=SE3 --select "Tid=from(2024M01)"
```

`fetch` also writes a `.meta.json` file with the source, licence, retrieval time, query, units and notes. Commit both files, and carry the notes over to the report's limitations. The licence is CC0. The limits are 30 calls per 10 seconds and 150,000 cells per call. On 2026-12-26 about half of all calls failed at random with 404 or 500, so the tool retries up to 12 times.

| Table | Content | Period |
| --- | --- | --- |
| TAB78 | Production by type and use by sector, per bidding zone, GWh | Monthly from 2021 |
| TAB1011 | Electricity supply by type of production | Monthly from 1974 |
| TAB6399 | Electricity use by area of use | Monthly from 1990 |
| TAB5930 | Gross transfers to and from other countries | Monthly from 2019 |
| TAB3819 | Offered contract prices per bidding zone, öre/kWh | Monthly from April 2013 |
| TAB3571 | Share of contracts by type, per bidding zone | Monthly from April 2013 |
| TAB1218 | Electricity use by area of use, per bidding zone | Yearly from 2015 |
| TAB4063 | Installed capacity, generation and number of plants, per bidding zone | Yearly from 2015 |

- `range(2014M01,2025M12)` was refused with 400 on 2026-12-27. Use `from(2014M01)` and cut the period in the code.
- SCB's documentation at `www.scb.se` can be read since 2026-12-30, when the site was allowed in the owner's cloud environment. The page for a statistic is `https://www.scb.se/<product code>`, for example `en0301` for electricity prices and contracts. Its section "Dokumentation" links to PDF files in Swedish; `pdftotext -layout` reads them.
- Use per bidding zone in TAB78 is model-based according to SCB. Say so, and do not present it as metered.
- TAB3819 holds offered retail prices for new contracts, not spot prices. Flexible prices for January 2021 are missing.
- SCB has no table that isolates data centres. Any figure for them needs another source or a stated assumption.

## Prices and hourly data: ENTSO-E

`tools/entsoe.py` fetches day-ahead prices, load, generation per type and flows between zones:

```bash
python -m tools.entsoe price data/se3-price.csv --zone SE3 --start 2024-01-01 --end 2025-01-01
python -m tools.entsoe flow data/se3-se4.csv --zone SE3 --to SE4 --start 2024-01-01 --end 2025-01-01
```

- **Key:** in the owner's cloud environment the network adds the token to each request, so there is none to read, set or print. Elsewhere, set `ENTSOE_TOKEN`. The official guide describes the header only for POST, but GET worked with it on 2026-12-28 while POST timed out.
- **Do not commit the data.** According to secondary sources, day-ahead prices are not on ENTSO-E's list for free re-use. The terms themselves could not be opened from a cloud session. Write to `data/`, which Git ignores, and commit the exact command, the script and aggregated results.
- **Time:** dates are Swedish calendar days, times in the file are UTC. SE3 prices change from hourly to 15-minute values on 2025-10-01. Weight by duration when a period spans the change.
- **Auctions:** Germany (`DE_LU`) has two day-ahead auctions with different prices. The tool keeps the one numbered 1, the coupled European auction, and drops the other.
- **Left-out values:** ENTSO-E leaves out a point that equals the one before, and the tool fills it in. A value that is missing inside a delivered period therefore looks like a repeat. Look for long constant stretches. Periods that are absent altogether are listed as `gaps` in the `.meta.json` file.

Check against SCB's TAB78 for SE3 in 2024, GWh:

| | ENTSO-E | SCB | Difference |
| --- | --- | --- | --- |
| Load / total usage | 83,843 | 84,412 | -0.7% |
| Nuclear | 48,598 | 48,665 | -0.1% |
| Hydro | 11,634 | 11,544 | +0.8% |
| Wind | 10,116 | 10,450 | -3.2% |
| Solar | 1,058 | 2,610 | -59% |

Do not use ENTSO-E's solar figures for Sweden as total production: most of it is missing. The definitions differ between the sources, so small differences are expected.

## Not available yet

| Source | Would give | Status on 2026-12-26 |
| --- | --- | --- |
| Energy Charts (`api.energy-charts.info`) | Spot prices and generation, no key | Allowed by the network, but answered 503 on every attempt. Try again. |
| Nord Pool (`data.nordpoolgroup.com`) | Spot prices | Website reachable. No client: check the terms of use before any automated download or reuse. |

## Adding a package

Pin it in `requirements.txt` in the same pull request as the experiment that needs it.
