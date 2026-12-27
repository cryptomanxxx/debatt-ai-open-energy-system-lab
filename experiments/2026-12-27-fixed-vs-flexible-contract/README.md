# Fixed or flexible electricity contract: which offer was cheaper afterwards?

Backlog question EN-001.

## Question

Was a one-year fixed-price offer more expensive or cheaper than the flexible offers of the twelve months after it, per bidding zone and customer type, from April 2013?

## Hypothesis

Written before any price was looked at. Only the pattern of missing values had been inspected.

- **H1:** over the whole period, the one-year fixed offer cost more on average than the flexible offers of the following twelve months.
- **H2:** for contracts signed shortly before or early in the price rise of 2021 and 2022, it cost less.

## Method

Fixed before the run:

- **Data:** SCB table TAB3819, contract types `avtal1ar` (one year) and `rorligt` (flexible), four zones, four customer types, 2013M04 to 2026M11, in nominal öre/kWh. The weights come from TAB6399.
- **Quantity:** premium(t) = fixed offer in month t minus the mean flexible offer in months t+1 to t+12. Positive means that fixed cost more. Signing months run from 2013M04 to 2025M11.
- **Missing data:** flexible prices for 2021M01 are missing, so signing months 2020M01 to 2020M12 are left out. Nothing is filled in.
- **Primary series:** the unweighted mean of the premium over the 16 combinations of zone and customer type.
- **Consumption weights:** the average share of each calendar month in yearly use by "other (residential sector, services, etc.)" in TAB6399, for 2014 to 2025. It is national, includes services, and is the same for all customer types.
- **Interval:** 95% percentile interval for the mean from a circular moving-block bootstrap over signing months, 10,000 draws, seed 20261227, blocks of 24 months. All zones and customer types are drawn together. Blocks of 12 and 36 months are sensitivity checks. The baseline is no difference.
- **H1 is supported** if the interval of the primary series lies above zero, **contradicted** if it lies below, and otherwise **inconclusive**.
- **H2 is supported** if the mean premium for signing months 2021M01 to 2021M12 is below zero in all four zones, **contradicted** if it is above zero in all four, and otherwise **mixed**. These windows overlap almost entirely and are in effect one episode, so no interval is given.
- **Sensitivity checks:** consumption weights; leaving out signing months in 2021 and 2022; including 2020 with the mean of the eleven months that exist; a window that starts in the signing month; and the twelve subsets that hold one signing month per year, whose windows do not overlap.

## Results

Not run yet. They will be labelled `measured` (prices) and `modelled` (the comparison of contracts).

## Limitations

To be completed after the run.

## Next step

To be completed after the run.
