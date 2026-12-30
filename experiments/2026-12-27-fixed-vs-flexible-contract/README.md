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

Two figures were added after the results were seen. They are marked post hoc and do not affect the verdicts.

### How to run it

```bash
python -m tools.scb fetch TAB3819 experiments/2026-12-27-fixed-vs-flexible-contract/prices.csv --select Avtalstyp=avtal1ar,rorligt
python -m tools.scb fetch TAB6399 experiments/2026-12-27-fixed-vs-flexible-contract/use.csv --select AnvOmrade=Bosts --select "Tid=from(2014M01)"
python experiments/2026-12-27-fixed-vs-flexible-contract/analyse.py
```

The two CSV files are committed here, so only the last command is needed. `figure.py` in the same folder draws the [cover image](../../research/article-images/en-001-results.png) for an article from `results.json`. It was added on 2026-12-29 and changes no result. Versions: Python 3.13 and the packages pinned in `requirements.txt`.

## Results

**H1 is inconclusive. H2 is supported.** Fixed cost more on average, but the average depends on a few extreme years, and the interval includes zero.

The offers are `measured`: SCB, TAB3819, retrieved 2026-12-27, SE1 to SE4, 2013M04 to 2026M11, öre/kWh. Every comparison below is `modelled`: it follows an assumed customer who takes the average offer of the month and then either keeps it or pays each later month's average flexible offer. All figures come from [results.json](results.json), and [premium.csv](premium.csv) has every month.

Premium in öre/kWh, where positive means that fixed cost more:

| Signing months | Number | Mean | 95% interval | Median | Months when fixed was cheaper |
| --- | --- | --- | --- | --- | --- |
| **All, primary** | 140 | 18.8 | -2.4 to 47.7 | 6.5 | 31% |
| SE1 | 140 | 19.0 | 1.3 to 42.3 | 8.3 | 29% |
| SE2 | 140 | 18.5 | 1.0 to 41.5 | 7.2 | 29% |
| SE3 | 140 | 14.6 | -8.1 to 43.5 | 5.2 | 34% |
| SE4 | 140 | 23.1 | -6.1 to 65.0 | 6.1 | 33% |

For scale, the mean flexible price in the later windows was 60.6 öre/kWh. The four customer types differ little, with means from 17.8 to 19.3. The intervals for SE1 and SE2 lie just above zero, but they are four secondary comparisons without correction and do not replace the primary result.

**The year of signing matters more than anything else:**

| 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6.7 | 7.7 | 5.5 | -3.5 | -8.5 | -3.5 | 18.2 | left out | -33.3 | 113.8 | 80.2 | 33.0 | 5.0 |

The year 2013 starts in April and 2025 ends in November.

**H2:** offers signed in 2021 turned out cheaper than flexible in all four zones: SE1 -7.1, SE2 -8.4, SE3 -60.0 and SE4 -57.6. Offers signed in 2022 and 2023 were the reverse: fixed prices were high and flexible prices then fell.

**Sensitivity checks:**

| Variant | Number | Mean | 95% interval |
| --- | --- | --- | --- |
| Blocks of 12 months | 140 | 18.8 | -1.8 to 47.0 |
| Blocks of 36 months | 140 | 18.8 | -1.2 to 47.2 |
| Consumption weights | 140 | 17.5 | -3.0 to 45.4 |
| Without signing in 2021 and 2022 | 116 | 14.4 | 0.9 to 36.1 |
| With 2020, from eleven months | 152 | 17.0 | -2.7 to 45.2 |
| Window from the signing month | 140 | 19.2 | -1.1 to 47.0 |
| Post hoc: without signing in 2022 and 2023 | 116 | 2.6 | -8.6 to 12.4 |

In the twelve subsets with one signing month per year the mean premium runs from 9.9 to 32.9. All are positive, but all include the same crisis years, so they are not twelve independent confirmations. Most of the average premium comes from offers signed in 2022 and 2023: without them it is 2.6.

## Limitations

- These are average offers for new contracts, without electricity tax, VAT, discounts or bonuses. They are not what households paid, and a customer could do better or worse than the average.
- Whether the prices include the suppliers' fixed fees was not verified: SCB's documentation site could not be reached from the session. If fees differ between contract types, the premium is affected. *Update 2026-12-30: partly settled, see [the follow-up](#follow-up-2026-12-30-are-fixed-fees-included).*
- The flexible side uses offers to new customers in each month. An existing customer may have had another price.
- Signing months in 2020 are left out of the primary result because the flexible price for 2021M01 is missing. These are contracts signed just before the rise. With the eleven months that exist, their mean premium is -3.4 (post hoc). H2 therefore rests on 2021 alone, when prices were already rising, and on one episode.
- There are about eleven independent years and one crisis. A bootstrap cannot represent crises that did not happen, and with so few independent blocks the interval is probably too narrow.
- Prices are nominal, so later years weigh more. The consumption weights are national, include services and are not specific to a customer type.
- The premium is an outcome after the fact. It does not value the protection against price swings, and says nothing about what a contract signed today will cost.

## Next step

EN-009 in the [backlog](../../docs/research-backlog.md): could the gap between fixed and flexible offers at signing have told a customer which would be cheaper? The question about fixed fees should be settled when SCB's documentation can be reached.

## Follow-up 2026-12-30: are fixed fees included?

SCB's documentation could be opened on 2026-12-30. No data, calculation or verdict above has changed. SCB's statements are summarised here in English; the documents are in Swedish.

- **2015 and 2016:** any fixed yearly fees are converted to öre per kWh, using an assumed yearly use for each type of customer, and added to the supplier's price per kWh. The flexible price is the month's average spot price including all surcharges. ([2015](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301_do_-2015.pdf), [2016](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301_do_-2016.pdf))
- **2023, 2024 and 2026:** the flexible price is calculated from the spot price, fixed surcharges and variable costs. For fixed-price contracts the documents only say that the price reported by the suppliers is averaged; they do not mention fees. ([2023](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301/en0301_st_2023_v1_20240925.pdf), [2024](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301/en0301_staf_2024_v1_20241003.pdf), [2026](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301/en0301_staf_2026_v1_20260522.pdf))
- **2022, 2023, 2025 and 2026:** SCB calls the monthly figures fully comparable between contract types. ([2022](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301/en0301_kd_2022_kh_20230308.pdf), [2023](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301/en0301_kd_2023_v1_20240925.pdf), [2025](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301/en0301_kd_2025_v1_20250324.pdf), [2026](https://www.scb.se/contentassets/1e73cca715aa4bfba4f951d86537bf59/en0301/en0301_kd_2026_v2_20261204.pdf))

**What this means:** the fees were included in 2015 and 2016, and SCB supports comparing the two contract types. That makes a distortion from fees less likely than the limitation above suggests. It is not confirmed for the whole period: no document read here states how fees in fixed-price contracts were treated in other years. Documents for 2019 to 2021 were not listed on SCB's page, and not every other year was read.
