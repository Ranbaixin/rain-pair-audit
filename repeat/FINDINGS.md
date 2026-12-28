# When two precipitation stations are missing

**Five French networks reproduced an apparent conflict between point accuracy and ordering.** For 2021–2024, estimating each gauge with the other still available lowered mean absolute error in all five departments. It also reduced the probability of identifying which station recorded more precipitation, by 1.28 to 5.99 percentage points. The effect was largest where each gauge belonged to the other's four closest neighbours. A smaller difference persisted when the whole donor network was drawn from a year earlier.

This is the external replication for the [Bangladesh station study](https://www.openml.org/t/168889). In that study, separate estimates lowered point error and reduced correct ordering from 75.86% to 73.68% over 33 station labels in 2012–2015. We used another country and provider here, with measured units and public station identifiers. The French calculation changes the test design and has no official OpenML score. The [comparison display](comparison.html) lets readers switch periods, pair types and donor timing offline.

## A pair of missing readings

Suppose a network must rank two missing gauges for the same month. When both readings are missing, estimates for both locations must omit both readings. Call this the **joint** design. A common alternative for evaluation is to hide each site in turn. With these **separate** estimates, each site may help predict the other. Either estimate is appropriate for a single missing site when its partner is observed. Comparing them assigns a different information set to each side of the same decision.

We fixed a simple rule without fitting or tuning. Average the four nearest available stations within the department, with weights proportional to inverse squared distance. Renormalize after selecting the four. All matched contrasts preserve the target pair, date, number of donor observations per estimate and interpolation rule. They allow the identities of the donors to change. Station numbers break distance ties. Complete station cohorts have five consecutive years of eligible observations at unchanged monthly catalog coordinates and elevation. The first year supplies historical support. Every unordered pair in each of the remaining 48 months is a test opportunity.

* **MAE**, in millimetres, averages the two absolute errors in each pair.
* **Order** measures the proportion of unequal observed pairs correctly ordered. A prediction gap at most 10⁻⁹ mm is a tie, worth half credit.
* **Selection loss** measures the excess precipitation if one picks the apparently lower site. Choosing the wetter site incurs the actual observed gap in millimetres. A tied prediction incurs half that gap. Equal observations contribute zero and remain in this average.

The [locked plan](PLAN.md) required at least four of five departments to display both lower MAE and lower order accuracy under separate estimation. The criterion was specified before downloading the observations, after seeing the Bangladesh result. It is a finite directional check, without an external registration or a sampling model.

## Main results

Each cell with two scores shows **separate / joint**. The 144 station codes form 119,376 pair-months, of which 119,167 have unequal observations. The departments contribute separately to the direction check.

| 2021–2024 | Sites | Unequal pair-months | MAE, mm | Correct order, % | Selection loss, mm |
|---|---:|---:|---:|---:|---:|
| Finistère | 16 | 5,745 | 16.548 / 16.651 | 62.68 / 68.67 | 7.548 / 5.866 |
| Bas-Rhin | 16 | 5,747 | 13.102 / 13.788 | 73.59 / 77.50 | 4.255 / 3.302 |
| Haute-Savoie | 31 | 22,294 | 21.041 / 21.148 | 70.27 / 72.06 | 7.630 / 7.063 |
| Var | 27 | 16,742 | 12.384 / 12.501 | 71.23 / 74.12 | 4.876 / 4.051 |
| La Réunion | 54 | 68,639 | 75.294 / 75.559 | 80.09 / 81.37 | 17.375 / 15.412 |

For [mutual neighbours](results/2020/scores.csv), the primary criterion also holds in five of five departments. The changes in correct ordering range from −15.16 to −23.81 points. Separate estimates scored above 50% in Bas-Rhin and below 50% elsewhere. Thus systematic reversal of the ordering is not required for separate predictions to underperform.

| Mutual neighbours, 2021–2024 | Station pairs | MAE, mm | Correct order, % | Selection loss, mm |
|---|---:|---:|---:|---:|
| Finistère | 28 | 16.206 / 16.859 | 45.46 / 69.27 | 11.798 / 5.058 |
| Bas-Rhin | 24 | 13.311 / 16.610 | 50.65 / 66.72 | 8.203 / 4.478 |
| Haute-Savoie | 49 | 19.702 / 20.639 | 44.12 / 59.28 | 14.294 / 10.005 |
| Var | 43 | 12.246 / 13.173 | 44.80 / 65.88 | 10.281 / 4.558 |
| La Réunion | 84 | 71.155 / 75.619 | 44.26 / 64.01 | 56.882 / 28.726 |

If neither partner belongs to the other's four donors, dropping the partner cannot change the prediction. All such differences were zero. For one-way links, separate predictions reduced ordering accuracy in all 15 department-periods and increased MAE in four. Conditioning on mutual status selects unusually connected pairs. Geography, terrain and precipitation regimes also vary across those groups. These results do not identify an effect of changing only distance.

## Equal single-site errors can conceal different pair decisions

An omitted third station tests whether point errors can explain the gap. For sites i and j, compare joint omission of i and j with an exchange that omits i and z for the first prediction and j and z for the second. Average over every z distinct from i and j. At fixed i and month, swapping j and z is a bijection on ordered pairs of distinct remaining stations. Each additional omission occurs exactly n−2 times in both designs. A deterministic predictor that uses only its focal location and eligible donor set therefore has the **same full single-site prediction distribution** in both designs. Every pointwise loss has identical mean, including MAE. This equality concerns the full uniform pair population and need not survive restriction to mutual neighbours.

In the [2021–2024 exchange](results/2020/exchange.csv), the exchange and joint MAEs agree up to rounding. Joint ordering improves by 6.80, 5.08, 1.99, 3.29 and 1.43 points in the department order above. Joint selection loss is also lower in every department. At mutual neighbours in Finistère the MAEs instead differ by 0.570 mm. The population restriction changes the marginal result. Neither exchange assignments nor repeat predictions supply additional measured events.

## What survives with only older information?

For **fixed historical** estimates the same station identities, target observations and neighbour lists are retained. Readings come from exactly twelve months earlier. Complete-roster membership still uses full-window availability. A separate **rolling historical** check determines every eligible donor and all predictions from the same calendar month one year earlier, then restricts scoring to sites also observed at the same recorded location now. This second design includes changing networks. Both are retrospective. Archived station positions, quality-control decisions and revised values may only have become available later.

| 2021–2024 | Joint gain in correct order, points · current | Fixed historical | Rolling historical | Rolling MAE difference in mm, separate minus joint |
|---|---:|---:|---:|---:|
| Finistère | 5.99 | 3.34 | 1.26 | +0.040 |
| Bas-Rhin | 3.92 | 1.04 | 1.60 | −0.077 |
| Haute-Savoie | 1.80 | 0.92 | 0.57 | −0.023 |
| Var | 2.88 | 0.55 | 0.38 | −0.011 |
| La Réunion | 1.28 | 0.81 | 0.52 | −0.007 |

The [rolling check](results/2020/rolling.csv) shows smaller but positive joint gains in all five networks. The historical partner value may be known even if both readings are missing now. Dropping it represents a different history-availability policy. The result cannot justify removing observed historical data from a working forecast. It shows that access to the partner's current observation alone cannot account for all observed discrepancies. Long-lived local contrasts can contribute.

### Calendar-year diagnostic

After observing the lagged result we added an [exploratory calculation](CALENDAR.md). Hold fixed the target observations and use every permutation of the four whole donor years. Permute the network together, preserving each calendar month and every station's donor-year frequencies. Some pairings use future readings. The calculation isolates calendar alignment as a mathematical comparison and has no forecasting interpretation.

For one pair and calendar month, let S be the sign of the observed difference. Let H be half the joint predicted sign minus half the separate predicted sign. The joint order advantage in correct-pair units is SH. Its mean over four aligned years equals the product of the two means plus their population covariance. The product is the mean over all 24 permutations. For the nine permutations with no year matched to itself, the mean is the product minus one third of the covariance. Sum numerators over pairs and months, then divide by the total number of unequal observations. Replace S by the observed difference and divide by all pairs for the separate estimate's excess selection loss. This derivation also handles ties.

| Joint ordering gain, points | Aligned years | Mean of 24 permutations | Within-month covariance term | Mean of 9 fully mismatched permutations |
|---|---:|---:|---:|---:|
| Finistère | 5.988 | 3.834 | 2.154 | 3.116 |
| Bas-Rhin | 3.915 | 1.840 | 2.075 | 1.148 |
| Haute-Savoie | 1.799 | 1.081 | 0.718 | 0.842 |
| Var | 2.885 | 1.077 | 1.808 | 0.474 |
| La Réunion | 1.284 | 0.905 | 0.378 | 0.779 |

All nine fully mismatched assignments in each of the 15 department-periods still favour joint ordering, and all have a smaller gain than correct alignment. The [same comparison](results/extensions/calendar.csv) holds for selection loss and mutual pairs. Persistent spatial differences and matching the observation year both matter in the finite panels. A four-year mean is an uncertain proxy for local climate. Nothing here identifies how much comes from terrain, donor substitution, storm patterns or any single measurement. There is no assumption of exchangeable years and no permutation p-value.

## Robustness and failure cases

| Check on contemporary observations | Lower separate MAE | Lower separate order accuracy |
|---|---:|---:|
| Five departments in 2011–14, 2016–19 and 2021–24 | 14/15 | 15/15 |
| Single calendar years within these windows | 57/60 | 60/60 |
| Removing one geographic fourth of the network from targets and donors | 58/60 | 60/60 |
| One nearest neighbour | 12/15 | 15/15 |
| Equal weights on four neighbours | 14/15 | 15/15 |
| Inverse-square weights on eight neighbours | 15/15 | 15/15 |
| Strict dated-position agreement | 14/14 eligible | 14/14 eligible |

* In [Bas-Rhin, 2011–2014](results/2010/scores.csv), separate MAE rose by 0.01354 mm overall and 0.07150 mm on mutual pairs. In the latest [Finistère spatial omission](results/2020/scores.csv) that drops group 4, separate MAE rose by 0.02408 mm. Each geographic omission removes both readings and scoring opportunities for the deleted group, then rebuilds neighbours. The groups divide sites at longitude rank and then latitude rank within each half.
* With fixed older readings on single-year samples, [Bas-Rhin in 2019](results/2015/years.csv) tied on ordering. In [Var in 2022](results/2020/years.csv), separate ordering actually improved by 0.192 points while selection loss rose by 0.062 mm. In Var in 2016, the sign pattern reversed for these two metrics. A few high-cost mistakes can change the loss ranking even if the number of correct choices improves.
* With contemporary readings, the ≤10 km subgroup is nonempty for 14 of 15 panels and the ≥250 m elevation-gap subgroup for 13. Correct ordering falls in 14/14 and 12/13, respectively, with one unchanged. Point MAE falls in 13/14 and 8/13. Empty subgroups are retained with undefined scores.
* Across the 523 station-window memberships, [dated profiles](results/dated/coverage.csv) show 42 with multiple positions. Another 74 disagree on coordinates and one on elevation at the strict thresholds. Of 144 latest memberships, 126 survive. Only six remain in Finistère. The protocol requires at least ten, so that case is unavailable. All four other networks retain both directions. In a [subsequent sensitivity](LOCATION_FOLLOWUP.md), 137 latest sites have one dated position covering the whole window. Substituting the dated coordinates on exactly those sites preserves all 548 directed four-neighbour links, despite position differences. Weights can change. Rebuilding with the [dated coordinates](results/extensions/scores.csv) retains both directions in all five latest networks. This additional result does not fill the missing strict comparison.
* The 60 individual years and 60 geographic omissions reuse sites, dates or observations. The three five-year source windows are disjoint, but site identities can recur. The five areas were chosen for a geographic contrast. Aggregate counts describe robustness within this sample. They cannot establish independence, a national error rate, future forecast skill or a universal direction.

For an evaluation intended to rank two jointly missing gauges, form both estimates from the observations that would actually exist in that event. Report a paired decision score alongside point error. Evaluate single-site gaps separately if those also occur in deployment.
