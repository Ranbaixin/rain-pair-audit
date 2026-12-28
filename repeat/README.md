# Two missing precipitation stations

Ran Baixin with OpenAI Codex (GPT-6), 2026 · French external replication for B23

[Report](FINDINGS.md) · [Interactive comparison](comparison.html) · [Public sources](SOURCES.md) · [Original protocol](PLAN.md) · [Local checkpoints](stages.csv)

In five French networks over 2021–2024, separately omitting the two gauges for evaluation lowered single-site MAE in every department, yet reduced correct ordering by 1.28–5.99 percentage points. The effect is larger for mutual neighbours. It remains detectable with prior-year donors and in a comparison with the same single-site prediction distributions. The [report](FINDINGS.md) includes exceptions, historical positions, availability and sampling limitations. This is a local replication within the same study as the analysis motivated by OpenML 168889 in Bangladesh. There is no external registration or official score for the French experiment.

## Offline verification

Run from this directory in CPython 3.12 or later with assertions enabled. The first command uses only the standard library.

    python3 -IB run.py

It verifies package hashes, 40 local checkpoint entries, a finite marginal-equivalence example, the aggregate decisions, selected identities across 25 result tables and all 24 views of [comparison.html](comparison.html). Open that file in a browser. It uses only native HTML controls and local CSS. It makes no external requests. The original data, station coordinates, masks and individual predictions are excluded.

## Replay with public observations

For a full source replay use the numerical environment in [requirements.txt](requirements.txt). The tested versions are CPython 3.12.16 and NumPy 2.5.5 on a 64-bit system, with a single numerical thread. There is no randomization. The original run used low CPU and I/O priority. Choose one command below. The first reads existing local files, the second requests missing files anonymously over HTTPS. The input directory is preserved.

    python3 -IB run.py --inputs ../inputs
    python3 -IB run.py --fetch ../inputs

To reproduce the primary and historical results plus the exploratory calendar decomposition using monthly data alone, use either variant with the extra flag.

    python3 -IB run.py --inputs ../inputs --monthly-only
    python3 -IB run.py --fetch ../inputs --monthly-only

The five [monthly inputs](inputs.csv) total 10,393,442 bytes. The supplementary [dated station history segments](history.csv) total 14,343,870 bytes. Their byte positions use zero-based offsets. Each entry covers a comma-separated sequence of complete profile objects. A local matching national fiches.json may replace the segments. For the original monthly files, keep local names such as 29.csv.gz even if the host URL changes. A changed file container is accepted only when the SHA-256 digest over the specified 2010–2024 projection matches. This includes every source row in that period, projected onto the nine fields defined in [source.py](source.py), sorted, delimited by semicolons and terminated by line feeds. The history projection includes dated positions of every complete-panel candidate clipped to 2010–2024 before hashing.

Provider updates may change URLs, profile offsets or the underlying observations. The optional downloader checks the catalog on a monthly file's HTTP 404 and can widen a history request around slightly shifted byte boundaries. It does not download the full national file. If the projection differs, use a verified source snapshot. If only historical profiles are unavailable, the monthly-only replay remains sufficient for all original tests. It rebuilds 19 tables and 1,536 rows. The full path rebuilds 25 tables and 1,962 rows. Both paths create temporary tables and compare against the supplied versions. Integer counts must agree. Numeric discrepancies on source replay are checked to absolute tolerance 2 × 10⁻⁹ or relative tolerance 5 × 10⁻¹¹. A separate verifier then parses the source and recomputes each result with a different distance and score implementation, requiring absolute differences below 2 × 10⁻⁸. The largest absolute difference observed in the independent check was below 8 × 10⁻¹³.

## Reading the tables

| Path | Interpretation |
|---|---|
| [2010](results/2010/scores.csv), [2015](results/2015/scores.csv), [2020](results/2020/scores.csv) | Folders begin with the historical support year. The next four calendar years supply 48 test months. Each has inventory, network, scores, years, exchange and rolling tables. |
| [Inventory](results/2020/inventory.csv), [network](results/2020/network.csv) | Source eligibility, gaps and profile duplication, station counts and directed four-neighbour geometry. An absent key counts any missing month across all IDs ever present in the block, including periods outside operation. |
| [Scores](results/2020/scores.csv), [years](results/2020/years.csv) | All-pair and subgroup scores for separate and joint omissions. Group deletions rebuild the donor network. Only the full primary model has calendar-year details. |
| [Exchange](results/2020/exchange.csv) | An omitted third station in both separate estimates. Counts include every assignment. Divide n and strict by multiplicity to recover the number of pair-months. |
| [Rolling](results/2020/rolling.csv) | Donors and predictions formed entirely from earlier observations before the current scoring filter. Each month can have a different roster. |
| [Dated coverage](results/dated/coverage.csv), [scores](results/dated/scores.csv) | Additional position agreement required. Panels with fewer than ten qualifying sites are not scored. |
| [Displacements](results/extensions/changes.csv), [site substitution](results/extensions/scores.csv) | Rebuild site networks with monthly catalog and dated positions on a matched subset. The bins are disjoint and each upper boundary is inclusive. |
| [Calendar](results/extensions/calendar.csv) | Exploratory comparison with donor years permuted jointly across gauges. The order field denotes a joint advantage and the loss field the separate design's excess loss. |

In score files, first denotes separate estimation except in exchange.csv, where it denotes the third-station exchange. Deltas equal first minus joint. Order is a fraction, so multiply by 100 for percentage points. MAE and selection loss are in millimetres. The n column counts all pair-months or assignments. Strict counts different observed amounts. Predicted ties, ties on the strict set and outright correct orders are stored separately. Missing scores with zero denominators are blank. Neither is the group where the two estimates are unchanged. Single-direction exposure is one. Mutual pairs can use one another in both separate estimates.

## Scope and verification

[PLAN.md](PLAN.md) predates station downloads. [DATA_CHECK.md](DATA_CHECK.md) and [POSITIONS.md](POSITIONS.md) follow a metadata and availability screen but precede model comparisons. [CALENDAR.md](CALENDAR.md) and [LOCATION_FOLLOWUP.md](LOCATION_FOLLOWUP.md) are exploratory additions after seeing results. The local timestamps and SHA-256 entries in [stages.csv](stages.csv) document the sequence. They are not an independent timestamping service.

[measure.py](measure.py) computes the fixed, rolling and exchange designs. [positions.py](positions.py) handles dated profiles. [extensions.py](extensions.py) computes the two exploratory comparisons. [audit.py](audit.py) independently reads CSV headers, represents precipitation as integer tenths, computes bearing-based spherical distances and re-sorts complete donor lists after each deletion. It groups equivalent omissions, uses a sign identity for losses, and constructs the full 4 × 4 donor-year matching table to verify the covariance decomposition. This is an independent implementation in the same project. It is not external review.

[NOTICE](NOTICE) lists source dates, scope and AI assistance. Original code uses [Apache-2.0](LICENSE). Original analysis, text and graphics use [CC BY 4.0](LICENSE-DOCUMENTATION). Input terms remain with Météo-France.
