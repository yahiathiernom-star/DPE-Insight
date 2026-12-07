# Decisions — DPE-Insight

## 2026-11-18 — Data cleaning (`src/cleaning.py`)

Run it after the download:

```bash
python src/cleaning.py
```

Output: `data/processed/dpe_93_clean.csv.gz` (one row per DPE) and `dpe_93_clean_report.json` (row counts, missing values, flags).

| Decision | Reason |
|---|---|
| Keep every row and add `flag_*` columns instead of deleting rows | Exclusions depend on the question: a record with an absurd floor area still has a valid label for F/G shares. Each analysis states which flags it excludes. |
| Usable DPE = any record with a label A–G in department 93 | All 419,164 records meet this condition. |
| `passoire` = energy label F or G (`etiquette_dpe`), not the GHG label | Project definition (see `questions.md`). |
| Municipality name taken from the INSEE code (`commune`) | 67 spellings exist for 40 municipalities. See `anomalies.md`. |
| Use `periode_construction`, not `annee_construction` | The period is complete; the year is missing for 38 % of records and contradicts the period for 10,891. |
| `avant_1975` = periods `avant 1948` and `1948-1974` | H1 threshold: the first French thermal regulation dates from 1974. |
| Heating energy grouped into `energie_chauffage` (gas, heat network, electricity, fuel oil, LPG/propane, wood, other, missing) | Several raw categories have fewer than 20 records. |
| Outlier thresholds: consumption > 1,000 kWh/m²/year; home floor area < 9 m² or > 500 m² | 9 m² is the minimum floor area for a decent home in France. The other thresholds sit well above the 99.9th percentile. |
| The last, incomplete month is flagged (`flag_mois_incomplet`) | Prevents a false drop at the end of monthly series. |

## 2026-11-19 — Anomaly log format

`anomalies.md` follows the format of the specification (section 8): one entry per anomaly (ANO-01 to ANO-15) with columns, description, extent, probable cause, treatment and impact. Added the checks that were missing: disguised missing values (ANO-08), series breaks (ANO-12, ANO-13) and coverage (ANO-14).

## Open points for the team

- **Hypotheses differ between documents.** `questions.md` has H1 (before/after 1975), H2 (houses vs. apartments) and H3 (municipality count vs. share). The team brief also lists a heating hypothesis (fuel oil / direct electric vs. gas / heat pump) and a trend hypothesis (F/G share decreasing since July 2021). Pick one list and update `questions.md`.
- **Heating hypothesis.** `type_energie_principale_chauffage` does not separate direct electric heating from heat pumps: both are `Électricité` (ANO-15). Either reword it by energy (fuel oil / electricity vs. gas / heat network), or add an ADEME field such as the heating generator type, which means changing `download.py` and downloading again.
- **Regulatory changes for Q5.** Two series breaks are documented in `anomalies.md` (ANO-12, July 2024; ANO-13, January 2026). Their dates must be confirmed in the ADEME documentation before interpreting the trend.

## 2026-12-01 — INSEE data integration and cleaning (`src/cleaning_insee.py`)

INSEE source: `DS_RP_LOGEMENT_PRINC` — *Logements - Principaux indicateurs (dossier complet)*, Recensement de la population, 2023.

Scope: Seine-Saint-Denis (department 93), 39 municipalities. Statistical unit: dwelling.

Run after the INSEE download:

```bash
python src/cleaning_insee.py
```

Output: `data/processed/insee/logements_93_2023_clean.csv.gz` (cleaned statistical observations, with an additional municipality INSEE code) and `logements_93_2023_clean_report.json` (row counts, missing values, quality flags, municipality count and dimension cardinalities).

| Decision | Reason |
|---|---|
| Keep every observation; do not delete rows during cleaning | Preserve the original statistical information. Any exclusion must be justified by the specific analysis. |
| Keep the `_T` modality | `_T` represents a total category, not a missing value. It must be distinguished from detailed categories to avoid double counting. |
| Harmonize categorical dimensions as strings | Preserve statistical codes and categories such as `_T`, `Y_LT1919` and `Y10T19` without accidental numeric conversion. |
| Convert `TIME_PERIOD` to integer and `OBS_VALUE_NIVEAU` to numeric | Ensure consistent types for filtering, validation and statistical analysis. |
| Extract `code_insee` from `GEO` | The geographical identifier `2026-COM-93001` becomes `93001`, allowing municipality-level matching with ADEME's `code_insee_ban`. |
| Keep the geographical vintage (2026) distinct from the statistical reference year (2023) | The two dates describe different concepts: geographical coding vintage and data reference period. |
| Retain the original `GEO` column | Preserve the source identifier and maintain traceability to the original INSEE extraction. |
| Add `flag_modalite_totale` when at least one statistical dimension equals `_T` | Identify total observations so that analyses can select totals or detailed categories without mixing them. |
| Add `flag_valeur_negative` for negative statistical values | Make potentially unusual values visible without deleting observations. |
| Add `flag_dimension_manquante` for missing statistical dimensions | Identify incomplete observations for further investigation. |
| Require the 2023 reference year and department 93 | Ensure that the extraction matches the project's geographical and temporal scope. |
| Require 39 distinct municipalities | Check that the extraction covers the expected municipalities of Seine-Saint-Denis. |
| Check uniqueness using the full combination of observation dimensions | Detect repeated statistical observations without relying on the numerical value alone. |
| Generate a JSON quality report | Keep a reproducible record of the cleaning results and facilitate quality checks. |
| Store raw and processed INSEE files locally | Keep datasets out of Git and avoid versioning large data files. |

## Data integration considerations

| Point | Decision / limitation |
|---|---|
| INSEE and ADEME statistical units | INSEE provides aggregated housing statistics, whereas ADEME contains individual DPE records. They must not be interpreted as equivalent observations. |
| Join key | Use INSEE municipality code: `code_insee` (INSEE) and `code_insee_ban` (ADEME). |
| Join level | Municipality level, using the five-character INSEE code. |
| Reference periods | INSEE describes the 2023 population census; ADEME records DPEs established from July 2021 onwards. The periods and populations covered differ. |
| Interpretation | A municipality-level join enables contextual comparisons but does not establish causality or imply that INSEE housing totals correspond to the number of DPE records. |
| Statistical modalities | Select compatible measures and dimensions before aggregation or comparison. Never sum total modalities (`_T`) together with their detailed categories. |

## Open points for the team

- **INSEE indicator selection.** The 14 source columns describe several dimensions and four measurement families (`DWELLINGS`, `DWELLINGS_POPSIZE`, `DWELLINGS_ROOMS`, `DWELLING_L_STAY`). The team must identify which measures and modalities are relevant to the validated research questions.
- **Total versus detailed categories.** Define the appropriate filtering rules for each indicator before calculating municipality-level statistics. Mixing `_T` totals with detailed categories would lead to double counting.
- **INSEE/ADEME comparison.** The joined dataset must preserve the distinction between the number of DPE records and INSEE housing estimates. Any ratio using these two sources requires an explicit denominator and a clear interpretation.
- **Quality flags.** Review the generated JSON report after execution. Negative values or missing dimensions, if any, must be investigated before deciding whether they can be used in an analysis.


---

## 2026-12-01 — ADEME and INSEE data integration

### DEC-XX — Municipality-level integration

**Decision:** Integrate ADEME and INSEE data using the five-character INSEE municipality code.

- ADEME key: `code_insee_ban`.
- INSEE key: `code_insee`.
- Geographic level: municipality.
- Department: Seine-Saint-Denis (93).

The integration is performed at municipality level because INSEE provides aggregated housing statistics, whereas ADEME provides individual DPE records.

### DEC-XX — Historical municipality code harmonization

**Decision:** Map the former municipality code `93059` (Pierrefitte-sur-Seine) to `93066` (Saint-Denis).

This harmonization is necessary to obtain a consistent geographical scope of 39 municipalities.

The mapping concerns 5,505 DPE records, including 413 F/G records.

### DEC-XX — INSEE reference period

**Decision:** Use the 2023 INSEE housing statistics.

The geographical vintage is 2026, but the statistical reference year remains 2023. These two dates represent different concepts and must not be confused.

### DEC-XX — INSEE total and detailed categories

**Decision:** Select statistical modalities according to the indicator being calculated.

For total dwellings:
- `RP_MEASURE = DWELLINGS`.
- All nine statistical dimensions must equal `_T`.

For construction-period breakdowns:
- `RP_MEASURE = DWELLINGS`.
- `OCS = DW_MAIN`.
- `TDW = _T`.
- `BUILD_END` must correspond to a detailed construction period.

The aggregate `Y_LT2021` must not be added to its six detailed construction periods.

### DEC-XX — Statistical interpretation

**Decision:** Do not calculate a direct ratio between ADEME DPE records and INSEE dwelling estimates as if they represented the same statistical unit.

ADEME counts DPE records, while INSEE provides statistical estimates of dwellings.

The joined dataset is intended for municipality-level contextual analysis. It does not establish causality or representativeness of the entire housing stock.

### DEC-XX — Final validation

**Decision:** Accept the municipality-level join after validation.

Validation results:
- 39 INSEE municipalities.
- 39 ADEME municipalities after code harmonization.
- 39 municipalities in the final dataset.
- No duplicate municipality codes.
- No municipality without DPE records.
- Construction-period totals consistent with detailed categories.

Output:
`data/processed/dpe_insee_communes_93.csv.gz`

Validation report:
`data/processed/dpe_insee_communes_93_report.json`

### DEC-XX — Data versioning

**Decision:** Keep raw and processed datasets outside Git.

The directories `data/raw/` and `data/processed/` must remain ignored by Git. Only scripts, documentation and project code should be versioned.