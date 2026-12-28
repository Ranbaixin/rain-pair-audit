# When separately hidden stations rank worse in pairs

**Ran Baixin** · Technical report · Version 1.0.0 · OpenAI Codex (GPT-6) assisted

[Report and supporting tables](https://doi.org/10.5281/zenodo.25714405) · [Reproduce](REPRODUCE.md) · [Sources and terms](NOTICE.md)

Suppose two gauges are unavailable at the same time. Would two separate tests of a single missing gauge tell us how well a method can rank the pair?

## What changed

On a balanced set of **33 station labels in Bangladesh** during 2012–2015, hiding the two stations separately lowered the mean absolute error of a four-neighbor interpolator from **51.779 to 51.434** in archive units. It also lowered correct ordering from **75.86% to 73.68%**. Among 45 pairs that could each use the other station as a donor, the change was from 64.00% to 40.75%. [Study and limitations](network/FINDINGS.md)

We repeated the comparison in **five French departments** in 2021–2024. In all five, separate omission reduced both point error and correct ordering. Ordering fell by 1.28 to 5.99 percentage points. [External check and exceptions](repeat/FINDINGS.md)

A second control holds the prediction distribution at every station and month fixed. The way predictions are paired still matters. A third experiment uses a common partition into pairs for all comparisons within each six-site block. Under the specified balance constraints, the 2012–2015 attainable range is **73.92618%–73.98102%**. We checked all 30,206,400 partitions across two periods by independent calculations. [Derivation and finite checks](bounds/README.md)

## Official comparisons

[Month](https://www.openml.org/r/10596377), [station and month](https://www.openml.org/r/10596380) and [year and month](https://www.openml.org/r/10596383) use the original folds of [Task 168889](https://www.openml.org/t/168889). These public records postdate the empty listing in the source notes. They score individual archived observations, including duplicates. The station-pair and French designs are separate retrospective calculations. None of these comparisons establishes forecasting ability. Station matches in Bangladesh remain hypotheses and rainfall units there are undocumented.

Use `sh reproduce.sh` for offline checks. The [full guide](REPRODUCE.md) covers independent retrieval, prediction checks, public benchmark read-back and Lean. Two offline views let readers vary the comparison in [Bangladesh](network/comparison.html) and [France](repeat/comparison.html).

## Citation and terms

The report DOI is reserved for this version. If the deposit is still being processed, use the source revision and [CITATION.cff](CITATION.cff). Code is Apache-2.0. Original text and summary material are CC BY 4.0. See [scope and attribution](NOTICE.md). This report has not undergone peer review.
