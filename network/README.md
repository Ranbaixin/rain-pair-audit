# When two stations are missing

Ran Baixin with OpenAI Codex (GPT-6) · B23

[Report](FINDINGS.md) · [Interactive comparison](comparison.html) · [Proofs and implementation](METHODS.md) · [Public sources and prior work](SOURCES.md)

On 33 Bangladesh station labels, estimating two sites separately lets each see the other. For pairs that could both use the partner's rainfall, this reduced the point error but lowered correct ordering from 64.00% to 40.75% in 2012–2015. In a second comparison, two networks of predictions have exactly the same single-site distribution at every site and date. Their ordering scores still differ. The findings are conditional on the archive and its proposed station links.

The [official reference](https://www.openml.org/t/168889) uses only fields from [OpenML 41539](https://www.openml.org/d/41539). A separate spatial test uses public station metadata and changes the holdout. The [local plan](PLAN.md), [follow-up](FOLLOWUP.md) and [checkpoint records](stages.csv) document the sequence. This package reports local analyses. There was no external preregistration or independent evaluation of the geographic test.

## Offline checks

Use CPython 3.12 or later with assertions enabled, from this directory.

    python3 -IB run.py

This verifies package hashes, 38 local checkpoint entries, finite counterexamples, aggregate consistency and the locally generated figure. It needs only the Python standard library. Open [comparison.html](comparison.html) in a browser to explore 72 combinations across periods, methods, donor timing and station subsets. All figures are computed from embedded aggregate data. The page makes no external requests.

## Full replay

The source calculation uses Python plus the packages in [requirements.txt](requirements.txt) and the command-line program pdftotext from Poppler. It was tested on a 64-bit system with CPython 3.12.16 and pdftotext 26.11.0. Four [public inputs](inputs.csv) total approximately 22 MB. The original archive, source PDF, station catalog, split indices and individual predictions are excluded from this package.

If the files are available in a local directory with the names listed in inputs.csv, use the first command. Alternatively, use the second to request missing public files using anonymous HTTPS GET.

    python3 -IB run.py --inputs ../inputs
    python3 -IB run.py --fetch ../inputs

Existing inputs must match the recorded checksums. For the regularly updated NOAA catalog an identical station-and-coordinate projection is also accepted. The original URLs may change. If a server no longer provides a matching file, use a verified archived copy. No account is required. The calculation writes temporary predictions, performs the independent recalculation and compares all 20 tables against the supplied 3,020 aggregate rows. It checks integer entries exactly and numerical results to absolute tolerance 2 × 10⁻⁹ or relative tolerance 5 × 10⁻¹¹. The temporary figures and observations are never published by the script. The selected input directory is preserved.

## What can be audited

| Component | What to look for |
|---|---|
| [Source checks](source.py), [roster audit](site_check.py), [crosswalk](crosswalk.csv) | Annual coverage, same-label collisions, second coordinate source, omissions |
| [Official task](official.py) | Direct cell means, feature restrictions, fold-wise training availability, duplicate exposure and order comparisons |
| [Spatial analysis](geography.py) | Matched tests, four geographic rules, mean control, lag and site-deletion checks |
| [Additional controls](exchange.py) | An omitted third station and a common exclusion of two folds |
| [Independent numerical check](audit.py) | Separate ARFF parsing, independent distance calculation on unit vectors, direct fold complements and a second enumeration by omitted station |
| [Finite checks](tables.py), [figure code](chart.py) | Small exact examples, aggregate comparisons and the interactive display |

Panel tables use separate and joint for distinct and shared holdouts. The field k counts actual donor readings. The field strict counts unequal observed pairs. A prediction tie contributes half credit. The third-site table counts every additional omission as one assignment. Divide n and strict by multiple for the number of underlying pair-months. These assignments are deterministic enumerations. They are not new observations. In the spatial tables, changed_gauges is the count of labels flagged for potential ambiguity that remain in the roster, without implying a physical move. See the [report](FINDINGS.md) for the interpretation limits.

[NOTICE](NOTICE) lists the author, AI assistance, source credits and modifications. Original software is under [Apache-2.0](LICENSE). Original text, analysis and figures use [CC BY 4.0](LICENSE-DOCUMENTATION). Source material retains its own terms.
