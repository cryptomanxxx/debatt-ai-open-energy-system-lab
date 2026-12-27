# Tools and data

What to work on: see the [research backlog](research-backlog.md).

## Setup

Use Python 3.13, as CI does, in a virtual environment outside the repository:

```bash
uv venv --python 3.13 ~/.venvs/energy
uv pip install --python ~/.venvs/energy/bin/python -r requirements.txt
~/.venvs/energy/bin/python -m pytest -q
```

NumPy, pandas and SciPy are installed. For optimisation, such as storage dispatch, `scipy.optimize.linprog` and `milp` use the HiGHS solver.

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
- SCB's documentation at `www.scb.se` could not be reached from a cloud session on 2026-12-27. Only the notes that come with each table are available.
- Use per bidding zone in TAB78 is model-based according to SCB. Say so, and do not present it as metered.
- TAB3819 holds offered retail prices for new contracts, not spot prices. Flexible prices for January 2021 are missing.
- SCB has no table that isolates data centres. Any figure for them needs another source or a stated assumption.

## Not available yet

| Source | Would give | Status on 2026-12-26 |
| --- | --- | --- |
| Energy Charts (`api.energy-charts.info`) | Spot prices and generation, no key | Allowed by the network, but answered 503 on every attempt. Try again. |
| ENTSO-E Transparency Platform | Spot prices, load, generation, flows | Needs an API key from the owner |
| Nord Pool (`data.nordpoolgroup.com`) | Spot prices | Website reachable. No client: check the terms of use before any automated download or reuse. |

Until one of them works there are no hourly or spot price data. Choose questions that monthly data can answer, or label the input `synthetic`.

## Adding a package

Pin it in `requirements.txt` in the same pull request as the experiment that needs it.
