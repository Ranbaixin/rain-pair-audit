# Local prospective plan for B23

This checkpoint follows a source, metadata and prior-work screen. We have inspected the schema, station names, key counts, repeated rows, year coverage, sparse zero-heavy histories, possible station matches and the official task description. No model or comparative error calculation has been run locally. This is an exploratory local analysis, with no external preregistration.

## Question

Two missing stations may need to be ranked within one month. Can comparing predictions from two separate single-station holdouts misrepresent that task? In particular, could access to the other station's observed value lower pointwise MAE while degrading the ordering of the two stations? Use the same pair, date, location, donor count and rule within each comparison. Distinguish retrospective estimates made with concurrent observations from estimates made with historical observations alone.

## Official reference and algebra

Use OpenML 41539 v3 and the ten folds of regression task 168889 without modifying any row or adding external predictors. Verify hashes, splits, repeat, station spelling and month interpretation. Report MAE per fold and pooled over test rows. Compute three fully grown squared-error regression trees with fixed random state 41539 after ordinal encoding. Select only Month, Station × Month, or Year × Month. Confirm all test keys have training support. Cross-check predictions by explicit training-group means. Evaluate pooled and within-date prediction associations and the fraction of pairs from different folds. Report duplicates, future and simultaneous training exposure separately.

For any partition of one group with no empty complement, its out-of-fold group means have nonpositive within-group covariance with the observed values. Check the identity for unequal fold sizes. A leave-one-out mean has strictly reversed order on all distinct pairs. Neither result establishes the empirical magnitude of order loss for geographic interpolation. Show why stripping the station name can leave dependence on the identity of the withheld rows.

Do not assume all zeros represent dry conditions. The source offers no missing-code dictionary or documentation of site moves. Keep all rows in the official calculation. Diagnose sensitivity on the already fitted predictions by excluding duplicated keys and station-years with at least eight recorded zeros. Do not declare undocumented amounts to have verified physical units.

## Paired station experiment

Use the complete 33-station monthly panel in 2008–2015 as historical support. Use 2009–2011 for the pilot, 2012–2015 for a locked later comparison and 2016 for the changed-roster check on stations with complete coverage. Each target year must have a complete preceding year for the selected roster. No current-year information is used to choose or tune a rule. The old timing and paired-monitor questions in other domains remain separate. Seal the pilot before scoring 2012–2015 and seal that before 2016. Compute the original official controls separately from this experiment.

Use a documented name-to-WMO crosswalk and the coordinates in the Bangladesh Meteorological Department's station table, ordered by great-circle distance. Treat names as station labels. The crosswalk is approximate because the primary file has no WMO codes. Omit both Chattogram labels and the abbreviated court name in one control. Compare the common roster under the department table and NOAA station metadata, requiring an exact matching WMO number and coverage dates spanning 2008–2015 in that catalog. Station and month keys must be unique in all panels.

For every unordered pair of stations within a month, hide each station independently in the separate protocol. In the joint protocol hide both stations at once. Locations are public auxiliary attributes for this local test. The primary estimator uses inverse squared distance weights on the nearest four eligible donors with weights normalized to sum to one. Secondary estimators use the nearest one, an unweighted mean of four, or inverse squared distance on eight. Break exact distance ties by station label. Hold the number of donor readings per prediction fixed. For each protocol compare same-month donors and exactly one year earlier at the same calendar month. In the historical joint protocol omit the two stations even from the prior donor pool. Use no target history, later outcomes, fitted parameters or pooled current-year preprocessing. For each comparison count whether neither, one or both predictions would have used their partner in the separate design. Changes with neither exposed are required to be zero.

Include a position-free control. Compare a mean withholding both stations with one withholding each station separately and also dropping the same uniformly chosen third station, averaging exactly over all possible third stations. These protocols each use n−2 labels per estimate. Analyze the anti-ordering identity for contemporary data and check its boundary with historical inputs.

## Outcomes and stress tests

* Primary outcomes are point MAE averaged over both stations of each pair and the fraction of correctly ordered strictly different observations. Predicted ties within 1e-9 earn half credit. Also calculate mean shortfall from selecting the lower of two values, counting half the difference for a predicted tie, averaging over all pairs. Compare separate minus joint. Show absolute levels for both.
* Report all pairs and mutual, one-way and non-exposed strata. Include all distinct-outcome denominators and predicted ties. Label station pairs within 100 km as a distance control, without calibrating this threshold. Report each year separately and summarize after holding out each station's incident evaluation pairs. The latter is a scoring sensitivity only.
* On the main roster also report pairs with both recorded values positive as an outcome-conditioned sensitivity, never as a rule for future selection. Retain contrary signs across periods, rosters, inputs or estimators. No claim of independent trials from repeated months, overlapping pairs, nearby locations or training sets.
* Verify with a second parsing and numerical implementation. Keep individual predictions local. Only aggregate diagnostics, original analysis code and source references are eligible for handoff.

The calendar controls in the official task and the pairwise geographic analysis have different training information. Scores cannot be substituted across these experiments. This is a retrospective methods check, without real-time data availability assurances.
