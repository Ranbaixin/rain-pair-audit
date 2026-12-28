# Which rankings can one balanced allocation produce?

Ran Baixin with OpenAI Codex (GPT-6) · Mathematical supplement to the Bangladesh station study

The companion study compares two ways of estimating sites in pairs. Across a full roster, each station has exactly the same distribution of point predictions under the two controls. Would either ranking score be possible if each station had to use a single prediction in **all** its comparisons within a test block?

We examine one explicit allocation. Select six sites, partition them into three test pairs, fit each pair with the entire remaining network eligible, and compare the six predictions. Use a distribution on the 15 partitions that assigns every site to each of its five partners with probability one fifth. Use one such distribution per block for every comparison and date in the period. Blocks are weighted so that every roster pair is scored equally often. This preserves the point predictions in distribution at every site and month. Twelve of the fifteen comparisons cross folds and entail different training sets. This diagnostic concerns the consequences of ranking cross-fold predictions.

## Findings

For the contemporary four-neighbor inverse-square rule, **neither companion score can be reached** under the specified allocation. In 2012–2015 its full attainable interval is only 0.05483 percentage points wide. The two original diagnostics differ by 2.38703 points. The corresponding site-level mean absolute error is 51.778717 in all cases.

| All six-site subsets | Joint holdout | Shared allocation, sharp interval | Uniform partitions | Third-site control |
|---|---:|---:|---:|---:|
| 2012–2015 order | 75.85545% | 73.92618%–73.98102% | 73.95391% | 73.46843% |
| 2012–2015 shortfall | 13.87451 | 15.47692–15.53657 | 15.50654 | 15.91035 |
| 2016 order | 73.39064% | 71.62668%–71.72569% | 71.67546% | 71.25945% |
| 2016 shortfall | 18.51058 | 20.52388–20.64475 | 20.58570 | 21.08454 |

Order is the fraction correct for unequal observations, with half credit for a predicted tie. Shortfall is the observed difference lost when selecting the lower site. It averages over all pairs, counts half on predicted ties and uses the numerical scale of the archive. The split over all six-site subsets is a [follow-up](EXTENSION.md) to the smaller [initial design](DESIGN.md). It removes the dependence of the smaller design on label order. Both use the same observations. [Complete results and integer numerators](tables/complete.csv) · [Control scores](tables/controls.csv)

The [smaller design](tables/bounds.csv) gives 73.92055%–73.97269% for the same 2012–2015 order score. Optimizing each comparison separately within each block over its own feasible laws would suggest 73.89977%–73.99377%. The outer endpoints cannot be achieved by one law shared across comparisons. For each endpoint, [220 of 825 distinct blocks](tables/blocks.csv) show a strict discrepancy. The five-round schedules alone attain both endpoints for this smaller geographic comparison. In the complete design, ten-round complements strictly improve the minima in 56 of 1,107,568 blocks and the maxima in 26. The overall effect of including these schedules is below 0.000001 percentage points at either endpoint.

**A timing check gives a smaller effect.** Selecting the two endpoint laws from 2009–2011 and applying them in 2012–2015 without updating gives 73.94290% and 73.95038% on the smaller design. The corresponding analysis with previous-year donor inputs gives 62.83167% and 62.83178%. For shortfall with those lagged inputs, the selected endpoints switch order at 25.33774 and 25.33726. These are retrospective comparisons after the archive was inspected. The larger intervals use outcomes to select endpoints. No generalization claim follows.

**A result independent of this geography.** Suppose forecasts are arithmetic means over the contemporaneous eligible sites. For six distinct observations the expected order accuracy under any balanced paired-fold law lies in **[43/150, 47/150]**, or 28.67%–31.33%. Both endpoints are attained, regardless of the spacings of the six observations or a common background of other sites. The synthetic observations 0 through 5 give an explicit counterexample to choosing a different optimum for every comparison. This relaxation would suggest [31/150, 57/150]. With ties the upper bound of one half still applies whenever accuracy is defined. The narrow interval requires distinct observations. In the main period, 36,422,012 of 53,163,264 possible six-site block-months have six distinct observations. With actual ties retained, the smaller design gives a 28.71421%–29.27963% interval for the mean over the period.

[Derivation, exact example, limitations and related work](THEORY.md) · [Integer totals for the initial design](tables/exact.csv)

## What was checked

- One representation uses a balanced incomplete block design. The full calculation uses 1,107,568 six-site sets in 2012–2015 and 906,192 in 2016. A Python calculation accumulates only the interactions where **both** omissions affect forecasts. An independent C++ implementation scores all 30,206,400 partitions using a second prediction calculation. Both agree on every aggregate integer endpoint, mean numerator and count of affected blocks in the complete table.
- The [calendar check](center.py) verifies the unequal-fold centered-product identity on 972 keys across the three reference models with exact rational arithmetic. It also reconstructs 99 rows covering the original fold exclusions, partner-only deletion where applicable and union of test folds. Inputs retain the companion's duplicate policy.
- The [Lean file](Paired.lean) proves the integer incidence reduction, mixture algebra, linear score bound, four-value calculation, six-site coefficient identity, the half-credit cap, a shortfall identity and cancellation of inactive interactions. [Twelve axiom reports](axioms.txt) and a kernel replay pass. The application to real laws, the incidence and score-coefficient enumeration and the observations are checked separately in writing and code.
- The interval is specific to balanced two-site folds inside six-site test blocks. There is no claim about arbitrary fold sizes, other block sampling or all possible distributions with equal point scores. Blocks, dates and paired comparisons overlap. They are neither independent trials nor estimates of uncertainty. Station name links, unknown source units, zeros, chronology and location uncertainty follow the companion.

## Reproduce

Use the frozen companion folder as `COMPANION`. Its `crosswalk.csv` and original aggregate tables must be present. Set `INPUTS` to the directory holding `rainfall.arff`, `splits-168889.arff` and `stations.pdf` named in the companion's `inputs.csv`. The scripts verify the three input digests and the crosswalk. Run inside this folder with new build directory names. The numeric programs use Python 3.11 or later, Poppler's `pdftotext` and, for the independent enumeration, a C++17 compiler named `g++`. Only the formal check requires Lean 4.36.0 with `leanchecker` on the executable path.

    sha256sum --quiet -c SHA256SUMS
    python3 -IB example.py
    python3 -IB center.py "$INPUTS" "$COMPANION"
    python3 -IB bounds.py "$INPUTS" "$COMPANION"
    python3 -IB all_blocks.py "$INPUTS" "$COMPANION"
    python3 -IB independent.py "$INPUTS" "$COMPANION" ../../station-cpp-build
    python3 -IB proof_check.py ../../station-lean-build

The two numerical bound scripts compare recomputed tables byte for byte with [the supplied tables](tables/bounds.csv). The exact tables store integer numerators over the corresponding `divisor`. All comparisons use a prediction tie tolerance of $10^{-9}$, except the exact rational calendar comparisons where the results agree. The [replay log](replay.log) records a local run with CPython 3.14.10. No project script uses credentials or writes to a public service.

[Rainfall data, Yousuf Zaman, OpenML 41539](https://www.openml.org/d/41539) under CC0 · [Official split 168889](https://www.openml.org/t/168889) · [Bangladesh Meteorological Department, Table 1.1](https://presite.bmd.gov.bd/file/2024/02/27/pdf/162368.pdf#page=8). The modified spatial results are local calculations. No original station readings or site-level predictions are included. The companion's Apache-2.0 terms cover the original source code and CC BY 4.0 covers the original text and summaries. Codex assisted with design, proofs, computation, independent checks and writing.
