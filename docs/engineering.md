# Volve engineering notebook

[Open the dashboard](https://athasfin.github.io/PetroView/) · [Backtest](../backtest.csv) · [Reproduce these comparisons](study.py)

## 1. What does a month of zero oil mean?

F-12 and F-15 D both produced zero oil in December 2014. The [hours ledger](../onstream.csv) also gives zero on-stream hours for both. By January, F-12 ran for 715.6 hours and produced 25,712.55 Sm³, equivalent to 5,217 bbl/day over the calendar month. Fitting a smooth reservoir decline through December would confuse an operating interruption with a change in deliverability.

F-11 is a useful counterexample. Its calendar rate fell from 5,579 to 1,734 bbl/day in December despite 733.9 on-stream hours out of 744. Uptime alone cannot explain that fall. A next investigation would compare pressure, choke, water cut and allocation records. The monthly data do not identify the cause.

**Design decision.** Keep zero months in the economic and forecasting records. For any six-month window containing zero oil, substitute persistence for all three Arps fits and expose that substitution in the exported fallback column. The substitutes are included in the error totals so every method faces the same months.

## 2. Which rates should an engineer compare?

The dashboard divides monthly oil by calendar days after converting Sm³ to barrels. This measures delivered output, including outages. Dividing by on-stream hours and multiplying by 24 answers a different question about flowing performance. That second metric is undefined at zero hours. Water cut uses summed water divided by summed liquids. An unweighted average of well percentages would give F-5 the same influence as F-12.

| Producer | Months recorded | One-step tests | Last rate MAE | Forest MAE | Arps fallbacks | Interpretation |
|---|---:|---:|---:|---:|---:|---|
| F-12 | 104 | 80 | 1,106 | 1,664 | 6 | Largest oil contributor. Check restarts before fitting decline. |
| F-14 | 104 | 80 | 1,137 | 1,249 | 1 | Highest produced water volume. Review disposal exposure. |
| F-11 | 39 | 15 | 844 | 1,154 | 0 | December 2014 warrants a constraint review. |
| F-15 D | 33 | 9 | 270 | 447 | 1 | Log trend scored 244, but nine observations give limited evidence. |
| F-1 C | 25 | 1 | 241 | 323 | 0 | A single forecast cannot establish a ranking. |
| F-5 | 6 | 0 | — | — | — | Insufficient history. |

MAE is in bbl/day. Field tests aggregate volumes before fitting. Do not sum individual well forecasts or add the field rows to well rows.

## 3. Why the forest missed low rates

Each random forest averages targets in terminal leaves. It cannot extrapolate below the lowest rate in the training targets. In August 2010, the forest predicted 32,508 bbl/day and the last-month baseline predicted 27,115. Actual production was 13,905. Neither method anticipated the full drop.

| Realized rate relative to previous training targets | Tests | Forest MAE | Last rate MAE |
|---|---:|---:|---:|
| Below minimum | 8 | 9,201 | 5,261 |
| Remaining months | 72 | 2,528 | 2,491 |

Those eight months account for 92.2% of the sum of forest absolute errors minus the sum of baseline absolute errors. The forest beat persistence in 31 of 80 tests and overpredicted by 1,043 bbl/day on average. Grouping by the realized outcome is retrospective. It cannot select a model before the month begins. A useful future test would include only outage plans and operating constraints that were known at forecast time.

## 4. Decline models and uncertainty

The fixed-exponent Arps curves use monthly steps. Exponential uses q(t) = qi exp(−Dt). Hyperbolic and harmonic use q(t) = qi (1 + bDt)^(−1/b), with b fixed at 0.5 and 1 respectively. For each trial D between 0 and 1 per month, the log intercept is estimated by averaging observed log rates minus the log shape. The fit minimizes log residual variance over six positive observations and predicts month seven. The separate log trend benchmark fits log(1 + q) with a nonpositive slope. See [Texas A&M decline curve analysis notes](https://blasingame.engr.tamu.edu/z_zCourse_Archive/P663_20B/P663_20B_Lectures_%28web%29/P663_20B_Lec_05_PRDDCA_%28v20200729%29_%5B600_dpi%5D_%28pdf%29.pdf).

Short windows, mixed operations and new producers violate assumptions behind long-term extrapolation. The models measure one-step predictive skill only. No reserves or economic limit are inferred.

The interval adds empirical 10th, 50th and 90th percentiles of up to 24 earlier monthly rate changes to the latest observed rate, clipping negative results to zero. Percentiles are ascending statistical quantiles, not petroleum reserves exceedance labels. This common interval is independent of the selected point model. Its central 80% band covered 61 of 80 field observations (76.25%). Median width was 9,276 bbl/day. Coverage was 70/80 for F-12 and 74/80 for F-14. Coverage and width both matter. No guarantee of conditional calibration is implied.

## 5. Surveillance and commercial sensitivity

For each month compare the observed change with the median of up to 12 prior changes. Scale by the largest of 1.4826 × median absolute deviation, 5% of the median prior rate and 1 bbl/day. Require seven prior months and six positive rates. Flag absolute scores of at least three. These thresholds are screening choices. There are no verified incident labels, so precision and recall are unknown.

A $1/bbl change in disposal cost affects 15.32 million Sm³ of recorded field water, about $96.35 million across the production history. F-14 produced 7.12 million Sm³ of water versus 6.83 million for F-12, despite lower oil output. This is a useful starting point for comparing water handling exposure. Assessing an intervention would also require incremental oil, costs, constraints and timing.
