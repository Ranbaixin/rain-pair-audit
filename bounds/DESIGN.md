# A balanced set of paired folds

This is exploratory work after the Bangladesh results in the companion were known. The order of analysis within this supplement is recorded locally. No external preregistration is claimed. The aim is to keep each site's full prediction distribution, compare the same station pairs with the same weights, and constrain predictions to arise from one valid partition within a six-site block. This is a diagnostic for cross-fold ranking. It does not replace a shared holdout for simultaneous outages.

## Allocation

Use the complete monthly rosters in the companion, 33 sites in 2009–2011 and 2012–2015, 32 in 2016. Assign integers from zero in sorted label order. For each seed multiply all six entries by every unit modulo the roster size, add each possible common offset modulo that size, sort and collect the resulting blocks with the weights shown. These choices were found by arithmetic on roster sizes alone. For each roster the integer-weighted pair counts must all agree.

| Sites | Seed | Weight |
|---|---|---|
| 33 | 0 1 2 3 4 12 | 15 |
| 33 | 0 3 6 9 12 15 | 1 |
| 32 | 0 1 2 3 4 8 | 26 |
| 32 | 0 1 2 16 17 18 | 4 |
| 32 | 0 4 8 16 20 24 | 1 |

For any block, distribute mass on partitions into three unordered pairs so each of its 15 edges occurs with probability 1/5. Each edge of a partition is a separate test fold, using all sites outside that pair as eligible donors. Other stations in the block can thus supply readings to that fold. Score all 15 comparisons among the six predictions. Compare uniform choice among the 15 partitions, the same-pair predictions and the third-site rule. Verify that single-site prediction multiplicities agree at each date, and every scored pair has equal aggregate weight. Reproduce the companion's simultaneous inverse-square four-neighbor estimates and the mean over all eligible stations. Keep its convention on strict outcomes, predicted ties and shortfall. Inspect historical inputs as a secondary sensitivity.

## Questions

1. Derive sharp extrema across balanced probability laws on paired folds for an arbitrary expected score, separately by model and metric. A law may depend on the block, and must be the same for all comparisons in it and all dates of the period. Use 2012–2015 as the main descriptive comparison. The resulting extremes are hindsight diagnostics. Contrast independent maximization per comparison with the bound using one common law. Check whether random mixtures of five-round schedules already suffice. Check that same-fold scores cannot account for any spread.
2. As a timing control, use the 2009–2011 results to choose the two endpoint laws in each block and evaluate them unchanged in 2012–2015. Break ties by enumeration order, using five-round schedules first. Do this separately for ordering and shortfall. The overall design and the archive were already inspected, so this is a retrospective calculation. For 2016 report its own bounds. Do not infer independent replication from overlaps among blocks, dates or years.
3. Recompute the exact centered product for unequal official fold sizes, the effect of excluding the two folds together and partner-only removal. For equal size-two folds analyze the sign and shortfall of complementary contemporaneous means. Keep distinct mathematical claims for means and numerical results for geographic weights. Independently check the finite six-site geometry and a counterexample if the per-comparison relaxation fails.

All calculations use frozen public inputs and aggregate outputs only. Reuse of the source crosswalk inherits the companion's location uncertainty. Do not publish station-level predictions, locations, fold membership or panels.
