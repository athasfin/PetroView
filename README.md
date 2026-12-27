# PetroView

**Oilfield production analytics and forecasting for Norway’s Volve field**

### [Open the live dashboard ↗](https://athasfin.github.io/PetroView/)

Select a well, switch between oil, gas and water cut, or compare three forecasts against recorded production. The dashboard runs in your browser without a download or sign-in.

[![PetroView dashboard preview showing field production, forecast errors and well rankings](docs/PetroView-Preview.png)](https://athasfin.github.io/PetroView/)

PetroView uses Python and SQLite to turn daily production records from six North Sea wells into a dashboard, an Excel operating margin model and a Power BI report. It tracks oil, gas and produced water from February 2008 through September 2016.

**Key finding** — Across 80 monthly tests, using the previous month’s oil rate reduced mean absolute error by 427 barrels per day compared with a random forest.

[Download the complete project](https://github.com/athasfin/PetroView/archive/refs/heads/main.zip) · [Compare models](#which-model-performed-best) · [Reproduce the results](#rebuild) · [Report a problem](https://github.com/athasfin/PetroView/issues/new/choose)

## Explore the project

For offline access, extract the ZIP and open `PetroView-Volve.html` in a browser. The dashboard works offline without Python or a server.

| Start here | What to explore |
| --- | --- |
| [Interactive dashboard](https://athasfin.github.io/PetroView/) | Open in a browser. Switch producers, inspect water cut and export predictions. |
| [Excel economics](Volve-Economics.xlsx) | Change the price and cost assumptions to see annual operating margins. |
| [Power BI project](PowerBI/PetroView.pbip) | Open the complete project folder in Power BI Desktop. |
| [Monthly volumes](production.csv) | Inspect 311 well-month records in standard cubic metres. |
| [Forecast results](backtest.csv) | Check predictions against observations in barrels per day. |

## Which model performed best?

![Volve recorded oil rates and one-month random forest forecasts from 2010 to 2016](docs/field.svg)

Each model predicted the next month’s average daily oil rate. The table shows mean absolute error (MAE) from February 2010 through September 2016, including shutdowns. Lower values indicate smaller errors.

| Field model | MAE (bbl/day) |
|---|---:|
| Previous month | 2,768 |
| Random forest | 3,196 |
| Exponential decline | 3,506 |

The plots show retrospective predictions through September 2016, when field production stopped. No post-closure volumes are projected.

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
- This is an AI-assisted educational project. The analysis is specific to one historical field.

## Model design

Each forecast uses the preceding six contiguous monthly rates, previous water cut (−1 for undefined) and previous average daily gas. Each field or well gets a separate 80-tree random forest with at least two observations per leaf. Each test uses all earlier eligible training rows, starting after 18 training targets. No target-month inputs are used. The decline baseline fits a nonpositive linear trend to log(1 + rate) over the preceding six months and floors the result at zero. Persistence uses the last rate. Scores include shutdown effects. One-month errors do not establish multi-year accuracy. F-5 has too little history and F-1 C has just one test. Never sum field and well rows in backtest.csv.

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
```

For full source verification replace the build step with `python build.py "Volve production data.xlsx"` using the pinned workbook. Otherwise production.csv supports an offline rebuild. The Excel file is a separate editable snapshot tied to annual.csv by the verification script. Rebuilding does not overwrite it. The .pbip file must stay alongside its two directories.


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
