# How well can monthly electricity use be forecast?

Backlog question EN-002.

## Question

Does a model with trend and season forecast Sweden's monthly electricity use one to twelve months ahead better than repeating the value of the same month last year, and by how much?

## Hypothesis

Written before any forecast was computed. Of the series used here, only its length, missing values and notes had been inspected.

A model with trend and season, chosen on data up to 2018, has at least 10% lower mean absolute error (MAE) than the baseline from 2019 onwards.

## Method

Fixed before the run:

- **Data:** SCB table TAB6399, domestic consumption (`FörBrILandet`), GWh per month, 1990M01 to 2026M10. All 442 months have a value.
- **Forecasts:** at the end of each month (the origin), forecast the next twelve months using only values up to and including that month. Models are fitted again at every origin.
- **Baseline:** the same month last year, in GWh, unadjusted.
- **Candidates:** seven models with trend and season. All work on the logarithm of use per day, so that leap years are handled, and are converted back to GWh.
  - `drift_3`, `drift_5`, `drift_10`: the mean of the last twelve months, plus the average seasonal deviation over the last 3, 5 or 10 years, plus the average yearly change over the same years.
  - `regression_5`, `regression_10`, `regression_15`: least squares with one constant per calendar month and a linear trend, on the last 5, 10 or 15 years.
  - `holt_winters`: additive Holt-Winters with damped trend. At each origin its parameters are the point in a fixed grid (in `analyse.py`) with the lowest sum of squared one-month-ahead errors from 1995 to the origin.
- **Selection:** the candidate with the lowest MAE over all origins from 2004M12 to 2017M12 and all twelve horizons. Every target month is in 2018 or earlier.
- **Test:** the selected model once, on origins 2018M12 to 2025M10 (83 origins, 996 forecasts, target months 2019M01 to 2026M10).
- **Primary measure:** the reduction in MAE compared with the baseline, over all test origins and horizons.
- **Interval:** 95% percentile interval from a circular moving-block bootstrap over origins, 10,000 draws, seed 20261231, blocks of 24 months. The twelve forecasts of an origin are kept together.
- **The hypothesis is supported** if the whole interval is at or above 10%, **contradicted** if the whole interval is below 10%, and otherwise **inconclusive**.
- **Sensitivity checks:** blocks of 12 and 36 months; horizons 3 to 12 only, since SCB publishes with a delay.
- **Descriptive, without effect on the verdict:** the reduction per horizon and per target year, the test result of every candidate, and `level_3`, `level_5`, `level_10`, which are the drift models without the yearly change.

### How to run it

```bash
python -m tools.scb fetch TAB6399 experiments/2026-12-31-monthly-use-forecast/use.csv --select AnvOmrade=FörBrILandet
python experiments/2026-12-31-monthly-use-forecast/analyse.py
```

The data are committed here, so only the second command is needed. It was run with Python 3.13 and the versions in `requirements.txt`. The plan above and `analyse.py` were committed before the run and have not changed since.

## Results

The input is `measured`: Swedish Energy Administration via SCB, table TAB6399, CC0, retrieved 2026-12-31, whole country, GWh per month, 1990M01 to 2026M10. Everything below is `modelled` from it. All numbers are in [results.json](results.json), and every test forecast is in [test_forecasts.csv](test_forecasts.csv).

**The hypothesis is supported.** Selection on data up to 2018 chose `regression_10`: one constant per calendar month and a linear trend, fitted on the last ten years.

| Test, target months 2019M01 to 2026M10 | Model | Baseline |
| --- | --- | --- |
| Mean absolute error, GWh per month | 382.5 | 513.0 |
| Mean error (forecast minus outcome), GWh per month | 65.8 | 41.5 |

The model's error is 25.4% lower, with a 95% interval of 13.5% to 33.5%. Mean use in the test is 11,412 GWh per month, so the model misses by 3.4% of it and the baseline by 4.5%.

**Most of the gain does not need a trend.** `level_10`, the same kind of model without any yearly change, already has a 20.7% lower error than the baseline. A likely reason is that a single year carries that year's weather, while an average over many years does not. This was not tested.

| Model | MAE in selection | MAE in test | Reduction in test |
| --- | --- | --- | --- |
| `regression_10` (chosen) | 399.8 | 382.5 | 25.4% |
| `holt_winters` | 401.5 | 406.8 | 20.7% |
| `drift_10` | 421.1 | 408.4 | 20.4% |
| `regression_5` | 444.7 | 410.6 | 20.0% |
| `regression_15` | 456.9 | 366.1 | 28.6% |
| `drift_5` | 457.1 | 429.6 | 16.3% |
| `drift_3` | 477.1 | 479.2 | 6.6% |
| `level_10` (no trend) | 405.5 | 406.7 | 20.7% |
| `level_5` (no trend) | 420.4 | 413.0 | 19.5% |
| `level_3` (no trend) | 437.3 | 430.2 | 16.1% |
| Baseline | 510.0 | 513.0 | |

`regression_15` did best in the test, but that could not be known in advance, and its figure is not the result.

**The gain varies between years.** It is a loss in 2026, where only January to October are covered and the early months weigh most.

| Target year | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Forecasts | 78 | 144 | 144 | 144 | 144 | 144 | 143 | 55 |
| Reduction | 24.2% | 7.2% | 24.7% | 49.0% | 14.8% | 46.7% | 11.8% | -9.3% |

By horizon the reduction falls from 32.4% one month ahead to 23.3% twelve months ahead, and is lowest at eleven months, 22.6%.

**Sensitivity checks:**

| Variant | Reduction | 95% interval |
| --- | --- | --- |
| Blocks of 12 months | 25.4% | 15.0% to 34.2% |
| Blocks of 36 months | 25.4% | 13.8% to 32.8% |
| Horizons 3 to 12 only | 24.1% | 9.4% to 33.5% |

With horizons 3 to 12 only, the interval reaches just below 10%. By the same rule that variant would have been inconclusive.

## Limitations

- The test has 83 overlapping origins, fewer than four independent blocks of 24 months. The interval is probably too narrow, and one unusual year can move the result.
- The forecasts use today's version of the statistics. A real forecaster would have had the figures published at the time, which may since have been revised.
- Figures come with a delay: October 2026 was the latest month in a table updated on 2026-12-10. The shortest horizons are therefore not available in practice. The check with horizons 3 to 12 is the more realistic one.
- Temperature is not included, so the models forecast use in average weather. How much of the remaining error is weather is unknown.
- The baseline is simple. Beating it does not show that the model is good compared with professional forecasts.
- One national series was tested. Nothing follows for bidding zones, hours, peaks or years after 2026, and a trend from the last ten years cannot foresee new large users.
- Domestic consumption includes network losses, and SCB's notes to the table (shown by `python -m tools.scb describe TAB6399`) say that one of its parts, "other (residential sector, services, etc.)", is a residual.

## Next step

EN-010 in the [backlog](../../docs/research-backlog.md): how much of the remaining error is temperature? It needs a weather source, which has not been set up.
