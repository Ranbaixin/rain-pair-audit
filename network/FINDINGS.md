# When two gauges are missing, separate estimates can misrank them

[Interactive comparison](comparison.html) · [Methods and proofs](METHODS.md) · [Source audit](SOURCES.md) · [Original plan](PLAN.md)

On a balanced panel of 33 Bangladesh station labels in 2012–2015, four-neighbor interpolation was slightly better at estimating individual amounts when each target was hidden separately. But comparing those two estimates was less reliable than hiding both stations together. For 45 station pairs that could use each other's measurements, **correct ordering fell from 64.00% to 40.75%** under separate omission.

A second comparison equalizes the **entire distribution of single-site predictions** at each station and month. The ordering discrepancy persists. This is relevant when the intended use involves comparing two unavailable measurements. The ordinary single-gauge holdout remains meaningful for an isolated outage.

## Primary comparison

The primary rule averages the nearest four eligible gauges with normalized inverse-square distance weights. Each estimate uses four readings. Separate omission allows a reading from the partner. Joint omission excludes both members. MAE and shortfall use the numerical rainfall scale in the file. Shortfall measures how much lower the chosen reading is than the higher of the pair, with half the gap for predicted ties. Equal observations contribute zero to shortfall and are excluded from the ordering denominator.

| Period | Unequal / total pair-months | MAE separate / joint | Correct order separate / joint | Shortfall separate / joint |
|---|---:|---:|---:|---:|
| 2009–11 pilot | 16,020 / 19,008 | 50.180 / 50.437 | 73.49% / 75.42% | 15.256 / 13.469 |
| 2012–15 later panel | 22,152 / 25,344 | 51.434 / 51.779 | 73.68% / 75.86% | 15.605 / 13.875 |
| 2016 changed roster | 5,468 / 5,952 | 60.357 / 60.587 | 71.53% / 73.39% | 20.614 / 18.511 |

The 2016 panel has 32 available labels and omits Jessore. It is a further period on largely the same network. The direction was the same in every primary test year. The same trade-off also appeared across all 48 period, roster and geographic model combinations under contemporary inputs. These comparisons share many rows, donors and sites. The count describes consistency on a fixed archive. It supplies no independent significance test.

### Where the discrepancy comes from

| 2012–15, four-neighbor interpolation | Station pairs | Unequal pair-months | MAE separate / joint | Correct order separate / joint |
|---|---:|---:|---:|---:|
| Both could use the partner | 45 | 1,821 | 45.391 / 49.656 | 40.75% / 64.00% |
| One could use the partner | 42 | 1,725 | 53.337 / 53.097 | 62.81% / 66.14% |
| Neither could use the partner | 441 | 18,606 | Identical | Identical |

The one-way cases contradict any general claim that adding the partner improves MAE. Mutual cases account for most of the overall contrast. Their mean shortfall was 34.116 under separate omission and 18.004 under joint omission. Among all 94 pairs within 100 km the ordering difference was −11.82 percentage points. For more distant pairs it was −0.14 points. No discrepancy is possible when neither estimator changes donors.

With one nearest neighbor the mechanism can be exact. For a pair of mutual first neighbors, holding out each separately swaps their observations. All 485 unequal pair-months of that type in 2012–15 were ordered incorrectly. The same logic does not apply to a lagged reading from the partner.

### Checks on location, missingness and the time of measurement

* Removing both Chattogram labels and the court abbreviation changed the four-neighbor ordering difference from −2.17 points to −2.42. On 31 shared labels the difference was −2.44 points using department coordinates and −2.23 with NOAA coordinates. The [coordinate comparison](results/followup/coordinates.csv) documents imperfect agreement.
* Deleting all evaluation pairs touching one station at a time gave ordering differences between −2.26 and −2.07 points, MAE differences from −0.377 to −0.279, and shortfall increases from 1.542 to 1.826. Donor estimates stayed fixed. Removing a station from the physical network is a different operation. See the [deletion summaries](results/later/jackknife.csv).
* Restricting the 2012–15 test to two positive recorded amounts gave a −2.22 point ordering difference. This outcome-conditioned subset diagnoses the role of zeros. It cannot serve as a prospective filter.
* Substituting the preceding year's same calendar month changed the picture. In 2012–15 the separate and joint MAEs were 108.920 and 108.853, respectively. Their order credits were 62.77% and 63.16%. In 2016 separate omission had a small order advantage, 59.21% versus 59.17%, yet shortfall was higher, 35.377 versus 35.035. Current measurements and historical observations cannot be interpreted interchangeably.

The full [pilot](results/pilot/scores.csv), [later](results/later/scores.csv) and [2016](results/roster/scores.csv) tables include the alternative inputs and all strata.

## Holding all single-site errors fixed

The planned station-free mean control compares two rules under exactly the same number of eligible donors. In the joint rule both targets are excluded. In the other rule each target and a common third gauge are excluded, averaging over every possible third gauge. Under uniform enumeration of all pairs, a focal station sees every possible second missing location with exactly the same frequency under both rules. The distribution of its individual errors is therefore identical for each date. [The proof](METHODS.md) also applies to geographic estimators. Extending this check to those estimators was an [exploratory step](FOLLOWUP.md).

| 2012–15, all station pairs | Common point MAE | Third-site / joint order | Third-site / joint shortfall |
|---|---:|---:|---:|
| Station-free contemporary mean | 88.980 | 0.00% / 50.00% | 119.912 / 59.956 |
| Nearest gauge | 61.549 | 70.78% / 72.42% | 18.283 / 16.980 |
| Four equal weights | 56.172 | 71.10% / 73.96% | 19.400 / 16.519 |
| Four inverse-square weights | 51.779 | 73.47% / 75.86% | 15.910 / 13.875 |
| Eight inverse-square weights | 51.901 | 73.69% / 76.08% | 15.691 / 13.649 |

The station-free mean reverses every unequal pair in the third-site design and ties every pair in the joint design. Thus even complete knowledge of point losses cannot identify the joint ordering risk. All 12 contemporary period-by-rule geographic comparisons favored joint omission for both order and shortfall. With historical inputs, the pilot nearest-neighbor order slightly favored the third-site estimator, 61.754% versus 61.726%. Its shortfall was higher.

The equal-marginal statement requires the complete pair set, with uniform pair and third-station probabilities. On the limited subset of mutual neighbors the geographically weighted four-neighbor point MAEs were 45.623 and 49.656. This is a counterexample to extending the equality to arbitrary subsets. See the [exchange comparison](results/followup/exchange.csv) and [frequency checks](results/followup/margins.csv).

## Why dropping the station name is insufficient

On OpenML task 168889, all 16,755 original test predictions have both another station in the same year and month and a training observation from the same station in the same calendar month. In 16,309 cases there is a later year in that station-month cell. The fully grown trees agree exactly with the corresponding training-cell means on every held-out row.

| Predictor key | Pooled MAE | Mean of ten fold MAEs | Overall correlation | Within-key correlation | Order within date |
|---|---:|---:|---:|---:|---:|
| Month | 102.0198 | 102.0200 | 0.740 | −0.087 | 48.32% |
| Station × Month | 85.6554 | 85.6553 | 0.828 | −0.412 | 66.22% |
| Year × Month | 87.1779 | 87.1780 | 0.791 | −0.477 | 33.96% |

The final column uses 215,660 unequal same-date pairs of different stations. Pooled correlation can be positive while the prediction-label covariance inside each fitted key is nonpositive. The Year × Month estimator had negative centered cross-products in 555 of 564 date cells and zero in nine. The sign follows from the training complement, including unequal fold sizes. Correlation alone does not force the observed ordering rate. [The finite example](METHODS.md) has a negative cross-product with 60% correct ordering.

The no-station Year × Month estimator ties every same-fold pair. Its across-fold order credit was only 32.18%. Each member's value can depress or raise the prediction for the other member. [Official scores](results/official/scores.csv), [folds](results/official/folds.csv), [covariance](results/official/identity.csv), [overlap](results/official/exposure.csv) and [ordering](results/official/ordering.csv) provide the checks.

## Using one training set for a pair

On the 2012–15 balanced panel, Year × Month correctly ordered 35.64% of unequal pairs under the original folds. Also removing the partner's exact record separately from each training set gave 51.69%. Excluding both test folds jointly yielded 50% by construction. Station × Month gave 68.50%, 68.50% and 68.12%. It still uses other years from both stations. If both entire station histories are removed the two station-specific means cannot be fitted.

In a separate four-neighbor computation, changing from separate fold omission to the union increased point MAE from 52.775 to 54.111 and improved ordering from 73.16% to 74.71%. This [two-fold diagnostic](results/followup/joint_folds.csv) excludes other gauges in addition to the focal pair. It changes the available network and should not be used as the direct estimate for a two-site outage.

## Data limitations

The [coverage audit](results/followup/coverage.csv) found 16,736 distinct keys, 16 duplicated twice and one appearing four times. The 19 surplus rows repeat the same numerical values. Thirty-four test rows have a matching training key. Across the complete archive, 17 site labels have gaps between recorded years. The 1,391 complete station-year profiles are distinct. No site-year included in the balanced experiment has eight or more zeros. Eight early station-years do. Omitting all repeated keys and these zero-heavy station-years from scoring the unchanged official predictions gave MAEs of 101.608, 85.209 and 86.900 in the table's order. This is a scoring check without refitting.

The dataset provides no codebook resolving zeros or independently validating the amount units, names, station history and measurement process. Two metadata sources support the geography check without proving that each station stayed fixed. The findings are conditional on these data and candidate rosters. No claim of performance at an unseen country, an independent network or a future operational forecast is warranted.
