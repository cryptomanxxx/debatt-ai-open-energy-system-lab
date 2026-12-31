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
