# Research backlog

Prioritised questions for the autonomous sessions. A hypothesis is an expectation, not a result.

## How to use this list

- Take the first question marked `open` that the available tools and data allow. A better question may replace it if the report says why.
- The hypothesis here is a starting point. Fix the exact method, parameters and success criterion in the experiment's `README.md` before running anything.
- Do one question per session. If it proves too large, answer a smaller part and add the rest here as a new question.
- In the experiment's pull request, set the status to `done`, `inconclusive` or `blocked`, link the report, and add follow-up questions that the result raised.
- SCB publishes monthly values, so its data cannot answer questions about hours, price peaks or grid capacity. For hours and prices, use ENTSO-E ([tools and data](tools.md)).
- Monthly series have strong seasons and trends. Remove both before correlating two of them, and do not read a correlation as a cause.

## Questions

### EN-001: Fixed or flexible contract: which offer was cheaper afterwards?

Status: `inconclusive` ([report](../experiments/2026-12-27-fixed-vs-flexible-contract/README.md))

- **Result:** fixed cost 18.8 öre/kWh more on average, but the 95% interval is -2.4 to 47.7 and most of the difference comes from offers signed in 2022 and 2023. Offers signed in 2021 were cheaper than flexible in all four zones.

- **Hypothesis:** over the whole period, a one-year fixed offer cost more on average than the flexible offers of the following twelve months, but less for contracts signed shortly before the price rise of 2021 and 2022.
- **Data:** TAB3819, per bidding zone and customer type, from April 2013.
- **Method:** for each signing month, compare the fixed offer with the mean flexible price over the next twelve months. Report it both unweighted and weighted by a stated monthly consumption profile. Flexible prices for January 2021 are missing: leave out the windows that need them.
- **Baseline:** no difference. Windows overlap, so use a block bootstrap for the interval.
- **Limits:** offered prices for new contracts, excluding tax, VAT and discounts. Not what households actually paid.

### EN-002: How well can monthly electricity use be forecast?

Status: `done` ([report](../experiments/2026-12-31-monthly-use-forecast/README.md))

- **Result:** supported. Calendar month and a linear trend over ten years gave 25.4% lower error than last year's value from 2019 onwards, 95% interval 13.5% to 33.5%. A model without trend already gave 20.7%. With horizons 3 to 12 only, the interval starts at 9.4%.

- **Hypothesis:** a model with trend and season beats repeating last year's value by at least 10% in mean absolute error, one to twelve months ahead.
- **Data:** TAB6399, domestic consumption, monthly from 1990.
- **Method:** rolling-origin evaluation. Choose the model on data up to 2018 and test it once on 2019 onwards.
- **Baseline:** the same month last year.
- **Limits:** temperature is not included, since no weather source has been set up.

### EN-003: Does hydropower offset wind power from month to month?

Status: `open`

- **Hypothesis:** after season and trend are removed, months with unusually much wind power have unusually little hydropower.
- **Data:** TAB1011 for the country, TAB78 per bidding zone from 2021.
- **Method:** regress hydropower anomalies on wind power anomalies, with errors that allow for autocorrelation.
- **Baseline:** the same analysis with the years of one series shuffled.
- **Limits:** water inflow affects hydropower and may be related to wind. The balancing within days and weeks is invisible here.

### EN-004: When did contract prices in the south and north drift apart?

Status: `open`

- **Hypothesis:** the difference between SE4 and SE1 in flexible contract prices has a clear break, and it lies between 2020 and 2022.
- **Data:** TAB3819, and TAB78 for the balance of each zone from 2021.
- **Method:** estimate the number and dates of breaks with one method chosen in advance, and check them against a second method.
- **Baseline:** a model without breaks.
- **Limits:** a date does not show the cause.

### EN-005: How much seasonal storage would southern Sweden need to cover its own use?

Status: `open`

- **Hypothesis:** the storage needed is many times larger for a mix dominated by solar power than for one dominated by wind power.
- **Data:** TAB78 for SE3 and SE4. The result is `modelled`.
- **Method:** scale solar and wind production in a linear program until yearly production covers use, and find the smallest storage for each mix and each year.
- **Baseline:** today's production mix scaled up evenly.
- **Limits:** monthly data hide all shorter variation, so the result is a lower bound. Use per zone is model-based according to SCB.

### EN-006: What would new data centres do to the yearly balance of each bidding zone?

Status: `open`

- **Hypothesis:** a constant load of 500 MW, about 4.4 TWh a year, changes the sign of the yearly balance in no zone.
- **Data:** TAB78. The added load is an assumption, not a forecast. The result is `modelled`.
- **Method:** add 100 to 2,000 MW of constant load to each zone and compare with production minus use for each full year.
- **Baseline:** the measured production minus the model-based use, without the added load.
- **Limits:** nothing about grid capacity, hours of shortage or prices.

### EN-007: Did households change contract type when prices rose?

Status: `open`

- **Hypothesis:** the share of flexible contracts in SE3 and SE4 changed more than in SE1 and SE2 during 2021 and 2022.
- **Data:** TAB3571 and TAB3819.
- **Method:** compare changes in shares between north and south around dates chosen in advance.
- **Baseline:** the changes in the same months of earlier years.
- **Limits:** the shares cover all customers, not only households. Hourly contracts are shown separately only from February 2023, and SCB has corrected several periods: read the notes.

### EN-008: What could a battery earn on price differences within the day?

Status: `open`

- **Hypothesis:** a rule that uses only yesterday's prices earns at least half of what perfect foresight earns.
- **Data:** ENTSO-E day-ahead prices for SE1 to SE4. Do not commit them. The result is `modelled`.
- **Method:** a battery of 1 MW and 2 MWh with a stated efficiency and cost of wear. Find the best dispatch per day with a linear program, and run the rule on the same days.
- **Baseline:** no battery, and charging at the same fixed hours every day.
- **Limits:** the battery is assumed not to affect prices. Grid fees, taxes and other markets such as frequency reserves are left out. Handle the change from hourly to 15-minute prices on 2025-10-01.

### EN-009: Does the gap at signing tell which contract becomes cheaper?

Status: `open`

- **Hypothesis:** the larger the gap between the one-year fixed offer and the flexible offer in the signing month, the more the fixed contract costs compared with flexible afterwards.
- **Data:** TAB3819, as in EN-001.
- **Method:** choose a simple rule on signing months up to 2019, and test once on later months whether it beats always choosing flexible.
- **Baseline:** always flexible, and always fixed.
- **Limits:** EN-001 has already shown the outcomes by year, so the later months are not an untouched test set. There is only one price crisis in the data.

### EN-010: How much of the error in forecasts of monthly use is temperature?

Status: `open`

- **Hypothesis:** if the temperature of the target month were known, the error of the model chosen in EN-002 would fall by at least a third.
- **Data:** TAB6399, and monthly temperatures from a source that has to be set up first, for example SMHI's open data. Whether it can be reached, and its licence, have not been checked.
- **Method:** add heating degree days to the model from EN-002, chosen on data up to 2018, and use the temperature that occurred.
- **Baseline:** the same model without temperature.
- **Limits:** the temperature is not known in advance, so this explains the error and is not a forecast. EN-002 has already shown the test period, so it is not an untouched test set.
