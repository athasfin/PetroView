# PetroView

[**Open the interactive dashboard**](https://athasfin.github.io/PetroView/) · [Watch the 51-second demo](https://athasfin.github.io/PetroView/PetroView-demo.mp4) · [Engineering notebook](docs/engineering.md) · [Download the project](https://github.com/athasfin/PetroView/archive/refs/heads/main.zip)

**When Volve's oil rate fell by two thirds in December 2014, was the reservoir declining?** Two producers reported zero on-stream hours that month. A third kept running for 734 hours while its rate fell sharply. Those observations call for different investigations.

PetroView connects monthly production, uptime, six forecasting methods and water handling costs across six North Sea producers. The historical record spans February 2008 to September 2016.

[![Volve production history, flagged changes and well contributions](docs/PetroView-Preview.png)](https://athasfin.github.io/PetroView/)

## Try the December 2014 case

1. In **Production**, choose F-12 and switch from oil to on-stream hours.
2. In **Events**, compare the December drop with January's restart. Switch to F-11 and inspect the same month.
3. In **Forecasts**, select All producers. Compare the forest with the previous month's rate. Hover or tap a point for the percentile estimates.
4. In **Economics**, change the water cost from $3 to $4 per barrel. The modeled margin falls by $96.35 million over the full field history.

Every view exports a CSV. The [offline dashboard](PetroView-Volve.html) also works locally after downloading the project.

## Forecast results

Across 80 rolling one-month tests, repeating the last measured rate beat the random forest by **427 bbl/day** in mean absolute error. Eight months below the training range accounted for 92% of this gap. The [error analysis](docs/engineering.md) explains the limitation and why this hindsight diagnosis cannot be used as a forecast rule.

| Method | Field MAE (bbl/day) |
|---|---:|
| Last month | 2,768 |
| Random forest | 3,196 |
| Arps harmonic | 3,375 |
| Arps hyperbolic | 3,436 |
| Log trend | 3,506 |
| Arps exponential | 3,506 |

The independent P10–P90 interval covered **61 of 80** field months against a nominal 80% target. The field history includes shutdown effects. These comparisons do not establish future field performance.

![Recorded monthly rates and forest predictions](docs/field.svg)

## Production by well

| Producer | Oil (million bbl) | Share of field oil | Cumulative water cut |
|---|---:|---:|---:|
| 15/9-F-12 | 28.80 | 45.6% | 59.9% |
| 15/9-F-14 | 24.80 | 39.3% | 64.4% |
| 15/9-F-11 | 7.22 | 11.4% | 48.7% |
| 15/9-F-1 C | 1.12 | 1.8% | 53.8% |
| 15/9-F-15 D | 0.93 | 1.5% | 26.1% |
| 15/9-F-5 | 0.26 | 0.4% | 24.7% |

The two largest producers supplied about 85% of recorded oil. Water cut here is total produced water divided by total oil and water over each well’s reported history. Wells have different production periods, so these figures alone cannot establish relative well efficiency.

## Data and controls

- [Equinor Volve field data](https://www.equinor.com/energy/volve-data-sharing), provided by Equinor and the Volve licence partners under the Equinor Open Data Licence. This independent analysis transforms the original workbook into monthly summaries and predictions. No endorsement is implied.
- [Pinned workbook mirror](https://github.com/f0nzie/volve_eclipse_reservoir/blob/0d34eaf1be7003a6c251dea938de3e3738501d71/inst/rawdata/Volve%20production%20data.xlsx). The importer checks its SHA-256. The raw workbook is excluded.
- The importer filters 15,634 daily rows by flow kind, retains 9,161 production rows and checks for duplicate well dates. SQLite aggregates the daily volumes. Monthly sheet totals for oil, gas and produced water match the daily sums within 0.01 Sm³ at each well and month, comparing missing totals as zero for this audit only.
- production.csv contains 311 monthly records from six producers. All three volume columns are standard cubic metres. Source zero months remain. Months without an oil entry are excluded. The field series sums reporting wells. Annual totals include the partial first and final years.
- Daily oil rate = monthly oil × 6.28981077 divided by calendar days. Water cut = produced water divided by oil plus water. Zero liquids give a missing ratio.


## Methodology

Each test uses only prior observations. The first 24 months provide six lagged rates and 18 training targets. The random forest uses 80 trees, minimum leaf size two, seed 42, six monthly oil rates, the previous water cut (−1 when undefined) and the previous daily average gas rate. It is refitted before each prediction. No post-closure production is forecast.

The [engineering module](engineering.py) fits three fixed-exponent Arps models, estimates historical percentiles and flags abrupt rate changes. The [notebook](docs/engineering.md) documents parameter bounds, zero-month fallbacks, interval coverage and per-well limitations.

| Output | Contents |
|---|---|
| [Production](production.csv) and [on-stream hours](onstream.csv) | Monthly well volumes in Sm³ and hours by producer |
| [Forecasts](backtest.csv) | Actual and modeled rates in bbl/day, percentiles, fallback flag and training range |
| [Event log](events.csv) | Prior and current rates, robust deviation scores |
| [Presentation guide](docs/walkthrough.md) | Timed prompts for a live demonstration |

## Excel and Power BI

In **Volve-Economics.xlsx**, change C6:C9 to compare illustrative oil and gas revenue less variable oil and water costs. Prices and costs are assumed. Actual realized prices, gas sales, taxes, capital costs and fixed costs are unavailable. The workbook is a scenario exercise and does not estimate Equinor's reported earnings.

Open **PowerBI/PetroView.pbip** in [Power BI Desktop with project and enhanced report support](https://learn.microsoft.com/power-bi/developer/embedded/projects-enhanced-report-format). Refresh the model to load embedded Power Query tables. The first page has a producer slicer, oil and water-cut charts and a well table. The second page compares field test results. The project is supplied as source files. Report JSON passed schema validation. Desktop rendering and model refresh remain unverified.

## Rebuild

Use Python 3.11 or 3.12. From this directory run

```sh
python -m pip install -r requirements.txt
python build.py
python powerbi.py
python docs/figure.py
python verify.py
python docs/study.py
```

For full source verification replace the build step with `python build.py "Volve production data.xlsx"` using the pinned workbook. Otherwise the production and on-stream CSV files support an offline rebuild. The Excel file is a separate editable snapshot tied to annual.csv by the verification script. Rebuilding does not overwrite it. The .pbip file must stay alongside its two directories.


## Implementation

| File | Role |
| --- | --- |
| [build.py](build.py) | Checks the source workbook, fits the models and renders the HTML report. |
| [production.sql](production.sql) | Aggregates daily records into monthly well volumes with SQLite. |
| [template.html](template.html) | Provides the dashboard layout, charts and CSV export. |
| [powerbi.py](powerbi.py) | Creates the report and semantic model with embedded data. |
| [verify.py](verify.py) | Checks annual Excel totals, field rates, baseline predictions and dashboard consistency. |

## Credits

Portfolio project by [Thasfin Ahmed](https://github.com/athasfin), Petroleum and Mining Engineering, Shahjalal University of Science and Technology. Developed with AI assistance using public Volve data.
