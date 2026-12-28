# Design and finite identities

[Initial plan](PLAN.md) · [Follow-up after fitting](FOLLOWUP.md) · [Inputs and prior work](SOURCES.md)

## Separating the questions

The official task estimates missing rows under the published folds. The spatial study asks how well two unavailable gauges can be compared when selected readings elsewhere are available. The historical control substitutes the same calendar month one year earlier for each donor. The archive contains no real-time reporting deadlines. The latest roster is used retrospectively to choose the common support for comparison. The historical control is a past-input calculation, without a claim that this roster could have been known prospectively.

The task uses the original 16,755 rows, in order. The pair study uses only complete monthly rosters with unique station-year-month keys. The pilot covers 2009–2011. The main comparison covers 2012–2015. A final check covers 2016 with one fewer station. Data from 2008 supply the first required lag. These periods are disjoint in target dates but overlap in lagged inputs and locations. [Local checkpoints](stages.csv) document the order of computation. The source review preceded these checkpoints.

## What the original folds measure

[official.py](official.py) restricts each predictor to Month, Station and Month, or Year and Month. Each model uses only the selected fields, ordinal encoding with unseen-category fallback and a squared-error regression tree with random state 41539 and otherwise default settings. Each fold is fit independently. The tree agrees with direct training-cell means for every test row. That agreement and positive support in every test cell are checked numerically. No general claim is made that arbitrary trees interpolate all data. We also change unused test fields and verify that predictions are unchanged.

Year and Month together identify an observation period. Thus a model can use readings at other locations from the month being estimated, even when station names are removed. Station and Month can use earlier and later years at that station. The MAE of either model has a different interpretation from a forecast issued before observing any rain in the target month.

### Within-cell covariance for unequal fold sizes

Consider any one cell of rows sharing a specified key. Let $n$ be its size, $\mu$ the cell mean, and $F_f$ the subset in test fold $f$ with size $n_f$. Set $g_f=\sum_{i\in F_f}(y_i-\mu)$. Each row is tested once and each represented fold leaves at least one training row in that cell. For the mean fitted on the complement, each held-out row satisfies

$$
p_i=\frac{n\mu-\sum_{j\in F_f}y_j}{n-n_f}
=\mu-\frac{g_f}{n-n_f}.
$$

The centered observations sum to zero. The centering constant subtracted from predictions therefore has no effect on the cross-product, even if $\bar p\ne\mu$. Summing over all nonempty test folds gives

$$
\sum_i (y_i-\mu)(p_i-\bar p)
=-\sum_f\frac{g_f^2}{n-n_f}\leq 0.
$$

Equality requires every held-out subset in the cell to have the cell mean. This is an identity for a complement-of-fold training mean on a fixed partition. It need not hold for shrinkage, a varying training window, missing keys with a fallback, external predictors or arbitrary regression models. The aggregate within-cell correlation concatenates residuals after centering each field within its own cell. It is not an average of cell-specific correlations. A positive overall correlation can reflect between-cell variation.

For a singleton test row, leaving it out of the cell mean orders all unequal outcomes in reverse. For larger folds, negative covariance does **not** force pair accuracy below one half. Consider two folds with values $(0,1,100)$ and $(10,11,12)$ in one cell. The fitted means for the respective folds are $11$ and $101/3$. The cross-product is negative. Six cross-fold pairs are ordered correctly and three incorrectly. All six within-fold pairs are tied. The resulting credit is $9/15=60\%$. The [offline checker](tables.py) verifies this example and the covariance identity for small unequal partitions.

## Comparing spatial holdouts

For each period we enumerate unordered pairs of different stations. Let $i,j$ denote a pair on a given date. Sort potential donors by spherical great-circle distance using radius 6,371 km and break ties by label. The primary estimator uses the nearest four eligible gauges, with weights proportional to inverse squared distance and normalized to sum to one. Additional estimators use one nearest gauge, four equal weights or eight inverse-square weights. The coordinates and name crosswalk are external aids for these local tests only.

* **Separate holdout.** Estimate $i$ excluding $i$, and $j$ excluding $j$. This is useful for independent single-site outages. In simultaneous data each estimator can see the answer for its partner.
* **Joint holdout.** Exclude both $i$ and $j$ before selecting the donors for either estimate. Both estimates have a common eligible network. The actual nearest donors may differ by target.
* **Exposure.** Check which station would use its partner under separate omission. Neither, one or both directions may occur. When neither occurs, all predictions and scores must agree. For mutual first neighbors under simultaneous inputs, separate predictions are exactly the two observations exchanged. They reverse every unequal pair.

Each spatial estimator uses the same number of readings per target under both rules. Separate omission nevertheless gives a larger set of eligible donors. The exchange below controls this difference. For the one-year lag, the possible partner reading is historical and does not reveal the partner's target-month outcome.

For each pair, point loss averages the absolute errors at its two members. Ordering earns one for a correct sign, zero for an incorrect one and one half when predictions differ by at most $10^{-9}$ in absolute value. Remove equal observed values only from the ordering denominator. Shortfall from choosing the lower value is the absolute observed difference on a wrong decision, half the difference for a predicted tie and zero for a correct decision. Its average uses all pairs. Equal outcomes contribute zero. A pair-month is an evaluation case. Repeated locations, dates and training sets preclude treating these cases as independent replications.

The station deletion diagnostic removes incident evaluation pairs one station at a time without changing the donor estimates for remaining pairs. It measures scoring sensitivity. It is not the effect of physically closing a station.

## Identical single-site predictions in distribution

This section gives the planned mean control and its exploratory extension to geographic rules. Let $h_i(u)$ be any deterministic estimate for site $i$ when excluding sites $i$ and $u$ from the roster of $n\ge3$ sites. It can use locations, a fixed historical record and eligible donor data. It must depend on which sites are omitted, without any extra dependence on the identity of the comparison partner.

Enumerate all unordered pairs $\{i,j\}$ uniformly. For each pair, choose a third site $z$ uniformly outside the pair. In the joint design use $(h_i(j),h_j(i))$. In the third-site design use $(h_i(z),h_j(z))$. In both designs each prediction has $n-2$ eligible sites.

For a fixed date and focal site $i$, the ordered pair $(j,z)$ is uniform over distinct other sites. Interchanging $j,z$ is a bijection. Each omitted site therefore occurs $n-2$ times in each design. For any point loss $\ell$, including functions of the realized observation at $i$,

$$
\sum_{j\ne i}\sum_{z\notin\{i,j\}}\ell(y_i,h_i(j))
=\sum_{j\ne i}\sum_{z\notin\{i,j\}}\ell(y_i,h_i(z)).
$$

The entire empirical distribution of focal predictions agrees. The two within-pair prediction distributions need not agree. This proof is conditional on the fixed roster and date. Restricting $j$ to nearby sites, to different observed amounts or to mutual neighbors can destroy the symmetry. A third-site estimate can still use its partner. It is a diagnostic of what pointwise scores miss.

For the arithmetic mean of contemporaneous eligible readings, let $S$ be the sum over all stations. Joint predictions both equal $(S-y_i-y_j)/(n-2)$. The third-site prediction difference is

$$
\frac{S-y_i-y_z}{n-2}-\frac{S-y_j-y_z}{n-2}
=\frac{y_j-y_i}{n-2}.
$$

Every unequal pair reverses. Joint predictions tie every pair. The empirical point loss distributions agree even though the order scores are zero and one half. The corresponding expected shortfall in the third-site design is twice the joint shortfall. Historical data replace $y_i,y_j$ on the right by the earlier values, eliminating the guarantee about current outcomes.

## A common training set for the official folds

The [exploratory code](exchange.py) reconstructs three calendar controls for unique station-date pairs. First, keep the original test-fold complement for each member. Next, also remove the partner's current row if present, keeping the two other training sets distinct. Finally, remove the union of both test folds when fitting both members. If both members share a fold, all three agree. For Year × Month and Month, the common fit necessarily ties the two predictions. For Station × Month, the partner's current row belongs to a different cell. Its removal cannot change that fitted value. Withholding both stations across **all** months would instead leave no training examples for either station-specific key, so that score is undefined under the stated model.

For the geographic two-fold control, remove all current-date gauges belonging to the target's own test fold or the union of both folds. Retain four eligible readings per estimate. This changes the pool of potential donors as well as the joint observability of partners. It does not model the outage of just two stations. No modified score is attributed to the official service.
