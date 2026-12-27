"""Compare one-year fixed offers with the flexible offers of the following twelve months (EN-001).

Run from the repository root:
    python experiments/2026-12-27-fixed-vs-flexible-contract/analyse.py
Reads prices.csv and use.csv, and writes results.json and premium.csv.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SEED = 20261227
DRAWS = 10_000
MONTHS = 12


def load_prices(path):
    """Return the fixed and flexible offers: one row per month, one column per (zone, customer type)."""
    frame = pd.read_csv(path)
    frame = frame[frame["Tid"].between("2013M04", "2026M11")].copy()
    frame["Tid"] = pd.PeriodIndex(frame["Tid"].str.replace("M", "-"), freq="M")
    wide = frame.pivot(index="Tid", columns=["Avtalstyp", "Elomrade", "Kundkategori"], values="value")
    wide = wide.reindex(pd.period_range(wide.index.min(), wide.index.max(), freq="M"))
    return wide["avtal1ar"], wide["rorligt"]


def month_shares(path):
    """Average share of each calendar month in yearly use, over 2014 to 2025."""
    frame = pd.read_csv(path)
    frame = frame[frame["Tid"].between("2014M01", "2025M12")]
    year, month = frame["Tid"].str[:4], frame["Tid"].str[5:].astype(int)
    if not (frame.groupby(year)["value"].count() == MONTHS).all():
        raise ValueError("every year must have twelve values")
    share = frame["value"] / frame.groupby(year)["value"].transform("sum")
    return share.groupby(month).mean()


def later_mean(flexible, shares=None, first=1, minimum=MONTHS):
    """Mean flexible offer in the twelve months that start `first` months after each signing month.

    Months outside the data or missing in it count as missing, and a window with fewer than
    `minimum` values gives no result."""
    total = weight = count = 0
    for lead in range(first, first + MONTHS):
        price = flexible.shift(-lead)
        w = 1.0 if shares is None else shares.loc[(flexible.index + lead).month].to_numpy()[:, None]
        total = total + price.fillna(0) * w
        weight = weight + price.notna() * w
        count = count + price.notna()
    return (total / weight).where(count >= minimum)


def block_bootstrap(series, block, draws=DRAWS, seed=SEED):
    """95% percentile interval for the mean, from circular blocks of consecutive calendar months.

    Left-out months keep their place in the calendar and are skipped in each draw's mean."""
    values = np.asarray(series, dtype=float)
    n = len(values)
    starts = np.random.default_rng(seed).integers(0, n, size=(draws, -(-n // block)))
    index = (starts[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :n] % n
    return np.nanpercentile(np.nanmean(values[index], axis=1), [2.5, 97.5]).tolist()


def summary(series, block=24):
    used = series.dropna()
    return {
        "signing_months": len(used),
        "mean": used.mean(),
        "interval_95": block_bootstrap(series, block),
        "median": used.median(),
        "share_of_months_fixed_cheaper": (used < 0).mean(),
    }


def analyse(fixed, flexible, shares):
    signing = fixed.index[:-MONTHS]
    later = later_mean(flexible).loc[signing]
    premium = fixed.loc[signing] - later
    pooled = premium.mean(axis=1, skipna=False)
    rise = premium.loc["2021-01":"2021-12"]
    crisis = pooled.index.year.isin([2021, 2022])

    def variant(**options):
        return (fixed - later_mean(flexible, **options)).loc[signing].mean(axis=1, skipna=False)

    low, high = summary(pooled)["interval_95"]
    zones = rise.T.groupby(level="Elomrade").mean().T.mean()
    by_start = pooled.groupby(pooled.index.month).mean()
    results = {
        "unit": "ore/kWh, nominal; premium = fixed offer minus mean flexible offer afterwards",
        "primary": summary(pooled),
        "mean_flexible_afterwards": later.mean(axis=1, skipna=False).mean(),
        "H1": "supported" if low > 0 else "contradicted" if high < 0 else "inconclusive",
        "H2": "supported" if (zones < 0).all() else "contradicted" if (zones > 0).all() else "mixed",
        "signed_2021_by_zone": zones.to_dict(),
        "by_zone": {z: summary(premium[z].mean(axis=1, skipna=False)) for z in ["SE1", "SE2", "SE3", "SE4"]},
        "by_customer_type": {
            str(c): summary(premium.xs(c, axis=1, level="Kundkategori").mean(axis=1, skipna=False))
            for c in [1, 2, 3, 4]
        },
        "mean_by_signing_year": {str(y): v for y, v in pooled.groupby(pooled.index.year).mean().dropna().items()},
        "mean_by_signing_year_and_zone": {
            z: {str(y): v for y, v in s.groupby(s.index.year).mean().dropna().items()}
            for z in ["SE1", "SE2", "SE3", "SE4"]
            for s in [premium[z].mean(axis=1, skipna=False)]
        },
        "sensitivity": {
            "block_12": summary(pooled, 12),
            "block_36": summary(pooled, 36),
            "consumption_weighted": summary(variant(shares=shares)),
            "without_signing_2021_2022": summary(pooled.mask(crisis)),
            "with_2020_from_eleven_months": summary(variant(minimum=MONTHS - 1)),
            "window_from_signing_month": summary(variant(first=0)),
            "non_overlapping_subsets_min_max": [by_start.min(), by_start.max()],
        },
        "post_hoc": {
            "without_signing_2022_2023": summary(pooled.mask(pooled.index.year.isin([2022, 2023]))),
            "mean_signed_2020_from_eleven_months": variant(minimum=MONTHS - 1).loc["2020-01":"2020-12"].mean(),
        },
        "month_shares": {str(m): v for m, v in shares.items()},
    }
    return results, premium


def main():
    fixed, flexible = load_prices(HERE / "prices.csv")
    results, premium = analyse(fixed, flexible, month_shares(HERE / "use.csv"))
    rounded = json.loads(json.dumps(results), parse_float=lambda x: round(float(x), 4))
    (HERE / "results.json").write_text(json.dumps(rounded, indent=2) + "\n", encoding="utf-8")
    table = premium.copy()
    table.columns = [f"{zone}_{customer}" for zone, customer in table.columns]
    table.round(3).to_csv(HERE / "premium.csv", index_label="signing_month")
    print(json.dumps(rounded, indent=2))


if __name__ == "__main__":
    main()
