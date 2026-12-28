# Source records, validation and earlier work

## Public data

Météo-France publishes [monthly climate observations](https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-mensuelles) and [dated station information](https://www.data.gouv.fr/datasets/informations-sur-les-stations-metadonnees) under France’s [Open Licence 2.0](https://www.etalab.gouv.fr/wp-content/uploads/2018/11/open-licence.pdf). See [NOTICE](NOTICE) for attribution, update dates and changes. The [monthly catalog](https://www.data.gouv.fr/api/1/datasets/6569b3d7d193b4daf2b43edc/) and [station catalog](https://www.data.gouv.fr/api/1/datasets/656dab84db1bdf627a40eaae/) identified the provider and both licenses as lov2 on 28 December 2026. No accounts, special access agreements or location-inference services were used. Local checkpoint times use the research machine's clock. Source modification dates refer to the catalog or HTTP response.

The five department archives span 1950–2024. We read only the 2010–2024 projection for this study. [inputs.csv](inputs.csv) records resource IDs, names, URLs, sizes, update dates and SHA-256 digests. The [field list](https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/MENS/MENSQ_descriptif_champs.csv) and [monthly validation guide](https://static.data.gouv.fr/resources/donnees-climatologiques-de-base-mensuelles/20260603-085345/climatologie-donnees-mensuelles-descriptif-20260603.pdf) describe the columns and quality codes. Outdoor precipitation is recorded as a depth in millimetres to tenths. It may include solid precipitation. No amount conversion between the Bangladesh and French studies is assumed.

| Field | Use |
|---|---|
| NUM_POSTE | Eight-digit station identifier retained as a string |
| LAT, LON, ALTI | Decimal degrees with west and south negative, plus elevation in metres |
| AAAAMM | Calendar year and month |
| RR | Reported monthly precipitation, in millimetres |
| QRR | Accept 0 or 1 for validated data. Exclude 9 after initial filtering and 2 for unresolved quality |
| NBRR | Require one available daily precipitation value per day of the calendar month, including leap February |
| RR_ME | Distinct estimate field. Never a substitute for RR. Also examine complete exclusion when this field is nonempty |

The primary gate preserves reported zero. Within all three support windows the five archives provide 44,405 rows. There are no repeated station-month keys. A total of 1,974 rows have absent or negative amounts, 509 carry code 9, 21 carry code 2 and 742 otherwise eligible rows fail daily coverage. These categories are assigned successively. All 41,159 remaining rows have code 1, including 209 zeros. Four eligible rows in La Réunion have a simultaneous estimate field. Excluding them removes one site in the latest complete roster, with a same-month order difference of −1.292 percentage points on 53 sites. The original 54-site estimate is −1.284. No eligible monthly horizontal positions coincide and no two retained complete station histories within a panel have identical precipitation vectors. No raw record, station mask or coordinate is in this package.

The source describes quality control but does not establish that every input is independent of other gauges or that the archived value was available when first measured. Missing data may be weather-related. Excluding incomplete years changes network density. Station labels and data quality do not guarantee physically unchanged instrumentation. The unit of geographic comparison is the selected within-department network. In particular, omitting neighbours outside the administrative boundary can change local estimates.

## Dated station metadata

The public [station file](https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/METADONNEES_STATION/fiches.json) is an array of profiles indexed by station number. The catalog describes a GeoJSON distribution. The response used here contains dated positions within each profile. Its size at acquisition was 200,278,183 bytes. Requests used bounded byte ranges. The selected offsets are in [history.csv](history.csv). Each segment includes complete station objects for one department and omits the surrounding array brackets. All complete-panel keys were covered by the main source. A station outside the complete cohorts in La Réunion lacked a match there and was unnecessary for this check. The historical analysis applies only to complete networks.

The monthly data never change a station's recorded coordinate or elevation within a study block. The history file does report multiple positions for some sites. [POSITIONS.md](POSITIONS.md) specifies the dated check fixed before calculating the main estimates. [LOCATION_FOLLOWUP.md](LOCATION_FOLLOWUP.md) specifies the subsequent experiment replacing the monthly coordinates. An apparent disagreement can reflect rounding, a revision, a different effective date or a move. We have not determined its cause.

## Related research and distinction

| Work | Comparison |
|---|---|
| [Muttur, Lollchund and Bessafi, 2018](https://doi.org/10.18638/quaesti.2018.6.1.392), [author copy](https://www.researchgate.net/publication/331242338_Comparative_study_of_spatial_interpolation_methods_for_mapping_rainfall_data_over_a_complex_terrain) | Compares five monthly rainfall interpolation methods including inverse-distance weighting and evaluates leave-one-out prediction. Here the basic interpolation rule stays fixed while the two masked sites change together or separately. |
| [Spatial interpolation of seasonal precipitation from French gauges and climate simulations](https://doi.org/10.1002/joc.8662) | Uses observations across France, geography and terrain to estimate seasonal precipitation. Our fixed simple rule omits altitude correction and examines pairwise decisions conditional on the donor network. |
| [Ensemble spatial precipitation analysis in the European Alps](https://doi.org/10.1029/2018JD030004) | Examines spatial uncertainty in gauge-derived precipitation fields. We do not estimate a precipitation ensemble or its coverage. We assess how missingness affects ordering and the loss from choosing the apparently lower gauge. |
| [Airola et al., 2010](https://proceedings.mlr.press/v8/airola10a.html) and [tournament leave-pair-out evaluation](https://pmc.ncbi.nlm.nih.gov/articles/PMC6745617/) | Shared pair exclusion and the dangers of ranking predictions from different training sets are established. Our comparison holds geographic inputs per prediction fixed and checks actual station exposure, alternative time windows and a matched marginal distribution. |
| [Distributional bias in leave-one-out validation](https://pmc.ncbi.nlm.nih.gov/articles/PMC12662204/) | Mean shifts can create negative dependence between training and test statistics. With spatially heterogeneous weights and precipitation, the signed empirical effect can also persist with prior-year donors. |

The methods question follows the paired-station experiment originally motivated by [OpenML task 168889](https://www.openml.org/t/168889). The French panels share no station records, coordinates, split files or fitted predictions with that task. They use one other provider and five selected geographic networks. This is one extension to the same study. The comparison with earlier research is focused and does not establish priority.
