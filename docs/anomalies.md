# Anomaly log — DPE-Insight

**Snapshot:** `data/raw/dpe_93.csv.gz`, retrieved on 2026-11-18 from the ADEME API (SHA-256 in `dpe_93_manifest.json`). It holds 419,164 DPEs dated 2021-07-01 to 2026-11-11.

**Source of the counts:** `src/cleaning.py` and its report `data/processed/dpe_93_clean_report.json`. Shares are given out of 419,164 rows.

**General rule:** no row is deleted. Each anomaly is either corrected in a new column (the raw column is kept) or flagged in a `flag_*` column. Each analysis states which flags it excludes.

## Summary of the minimum checks

| Check (specification, section 8) | Result | Entries |
|---|---|---|
| 1. Exact and functional duplicates | 0 duplicate `numero_dpe`, 0 duplicate rows; functional duplicates cannot be detected | ANO-10 |
| 2. Missing values, including disguised ones | 4 columns with missing values; 2 disguised codes | ANO-02, ANO-04, ANO-07, ANO-08 |
| 3. Inconsistent types | Dates parsed with no error; INSEE codes read as text (leading zero kept); municipality names corrected | ANO-01 |
| 4. Out-of-range values or outliers | Business thresholds on year, floor area and consumption | ANO-03, ANO-05, ANO-06, ANO-11 |
| 5. Series breaks | 2 regulatory changes during the period | ANO-12, ANO-13 |
| 6. Coverage | Partial first and last months; municipalities with few DPEs | ANO-14 |
| Other | Building-level DPEs; mixed heating category | ANO-09, ANO-15 |

---

### ANO-01 — Several spellings for one municipality

- **Column(s):** `nom_commune_ban`
- **Description:** 67 spellings for 40 INSEE codes. Examples: `STAINS`, `ST DENIS`, `LesLilas`, `Ã pinay-sur-Seine`, `L'Ã le-Saint-Denis`.
- **Extent:** 1,655 rows (0.39 %), including 322 with broken encoding.
- **Probable cause:** free-text entry by the diagnostician and a character-encoding error.
- **Treatment:** **corrected**. The new column `commune` holds the most frequent name for each `code_insee_ban`. The INSEE code is reliable (40 codes, all in department 93).
- **Impact:** without the fix, municipality counts (Q1) would be split across several lines. Always group by `code_insee_ban` or `commune`.

### ANO-02 — Construction year often missing

- **Column(s):** `annee_construction`
- **Description:** empty value.
- **Extent:** 158,604 rows (37.84 %).
- **Probable cause:** optional field; the diagnostician often enters only the period.
- **Treatment:** **kept**. Analyses use `periode_construction`, which is always filled in.
- **Impact:** Q3 and H1 rely on the period. No analysis by exact year.

### ANO-03 — Construction year inconsistent with the period

- **Column(s):** `annee_construction`, `periode_construction`
- **Description:** year outside the bounds of the period, or after the DPE date. Examples: 1664 (6 rows before 1700), 2028, 1900 in period `2013-2021`.
- **Extent:** 10,891 rows (2.60 %).
- **Probable cause:** entry error, or a default value.
- **Treatment:** **flagged** (`flag_annee_incoherente`). The period is kept as the reference.
- **Impact:** none on Q3/H1, which use the period.

### ANO-04 — Floor area missing

- **Column(s):** `surface_habitable_logement`
- **Description:** empty value.
- **Extent:** 10,266 rows (2.45 %). Of these, 10,197 are `immeuble` DPEs (see ANO-09) and 69 are homes.
- **Probable cause:** a building-level DPE has no single home floor area.
- **Treatment:** **kept**, no imputation.
- **Impact:** only floor-area analyses (ANO-12, small homes); no impact on F/G shares.

### ANO-05 — Outlier floor areas

- **Column(s):** `surface_habitable_logement`
- **Description:** home under 9 m² or over 500 m² (minimum 3 m², maximum 6,284 m² for an apartment).
- **Extent:** 92 rows (0.02 %).
- **Probable cause:** entry error (unit or extra digit), or a whole building entered as one home.
- **Treatment:** **flagged** (`flag_surface_aberrante`). Business threshold: 9 m² is the minimum floor area of a decent home in France; 500 m² is well above the 99.9th percentile (252 m²). `immeuble` DPEs are not checked.
- **Impact:** exclude from floor-area analyses. The label stays usable for F/G shares.

### ANO-06 — Outlier energy consumption

- **Column(s):** `conso_5_usages_par_m2_ep`
- **Description:** primary energy use over 1,000 kWh/m²/year (maximum 23,766).
- **Extent:** 56 rows (0.01 %).
- **Probable cause:** entry error, or a floor area that is too small in the calculation.
- **Treatment:** **flagged** (`flag_conso_aberrante`). The threshold is well above the 99.9th percentile (798 kWh/m²/year).
- **Impact:** exclude from consumption averages. Use the median, which is robust to these values.

### ANO-07 — Consumption and emissions missing

- **Column(s):** `conso_5_usages_par_m2_ep`, `emission_ges_5_usages_par_m2`
- **Description:** empty value in both columns, for the same records.
- **Extent:** 5 rows (< 0.01 %).
- **Probable cause:** incomplete record sent to ADEME.
- **Treatment:** **kept**. The energy label is present.
- **Impact:** negligible.

### ANO-08 — Disguised missing values

- **Column(s):** `type_energie_principale_chauffage`, `emission_ges_5_usages_par_m2`
- **Description:** heating energy `Non affecté` (11 rows); emissions equal to 0 (3 rows). No empty strings or `-1` codes were found in other columns.
- **Extent:** 14 rows (< 0.01 %).
- **Probable cause:** a default value instead of a real entry.
- **Treatment:** `Non affecté` is grouped as `Non renseigné` in `energie_chauffage`; zero emissions are kept.
- **Impact:** negligible. The `Non renseigné` category is too small to interpret.

### ANO-09 — Building-level DPEs (`immeuble`)

- **Column(s):** `type_batiment`
- **Description:** DPE covering a whole building, not one home.
- **Extent:** 10,241 rows (2.44 %).
- **Probable cause:** a different kind of diagnosis, published in the same dataset.
- **Treatment:** **kept**.
- **Impact:** Q2 and H2 compare `maison` with `appartement`. `immeuble` is reported separately and never added to home counts.

### ANO-10 — Functional duplicates (several DPEs for one home)

- **Column(s):** none available
- **Description:** a home may be diagnosed again (new sale, rental, correction).
- **Extent:** unknown. The extract has no address or home identifier, by choice (personal data).
- **Probable cause:** how the DPE system works.
- **Treatment:** **not treated, documented**.
- **Impact:** every count is a number of **DPEs**, not of homes. Stated in the README and dashboard limits.

### ANO-11 — G label with low consumption

- **Column(s):** `etiquette_dpe`, `conso_5_usages_par_m2_ep`
- **Description:** some G labels have consumption below the usual G threshold. Example: 51 kWh/m²/year.
- **Extent:** 122 G labels at or below 330 kWh/m²/year (0.03 %).
- **Probable cause:** since July 2021, the label is the worse of the energy and greenhouse-gas classes. We checked that no energy label is better than its GHG label. Small homes also have adjusted thresholds (ANO-12).
- **Treatment:** **kept**. The label is never recomputed from consumption.
- **Impact:** none. The project definition relies on `etiquette_dpe`.

### ANO-12 — Series break: small-home thresholds (July 2024)

- **Column(s):** `etiquette_dpe`, `date_etablissement_dpe`, `surface_habitable_logement`
- **Description:** the F/G share of homes under 40 m² falls from 16.2 % (July 2021–June 2024) to 12.7 % (July 2024–December 2025). Over the same periods, homes of 40 m² or more go from 8.8 % to 7.5 %.
- **Extent:** 85,892 DPEs under 40 m² (20.49 %).
- **Probable cause:** label thresholds for small homes were adjusted from 1 July 2024. To confirm in the ADEME documentation.
- **Treatment:** **documented**. Q5 marks this date on time charts.
- **Impact:** part of the F/G decrease after July 2024 may come from the rule change, not from renovations. Interpret the trend in H4 with caution.

### ANO-13 — Series break: electricity conversion factor (January 2026)

- **Column(s):** `etiquette_dpe`, `conso_5_usages_par_m2_ep`, `date_etablissement_dpe`
- **Description:** the primary energy factor for electricity was lowered at the start of 2026. In the data, the F/G share of electrically heated homes goes from 13.3 % (before 2026) to 14.3 % (2026).
- **Extent:** 15,566 electrically heated DPEs dated 2026.
- **Probable cause:** regulatory change. To confirm in the ADEME documentation. Its expected effect (better labels for electric homes) does not show in the raw numbers, so other factors may be involved (which homes get diagnosed).
- **Treatment:** **documented**. Q4 and Q5 compare the periods before and after 2026 separately.
- **Impact:** comparisons of electric homes across 2026 are not fully comparable.

### ANO-14 — Partial coverage at the start and end of the period, and small municipalities

- **Column(s):** `date_etablissement_dpe`, `code_insee_ban`
- **Description:** July 2021 has 868 DPEs and August 2021 has 763, against a median of 6,297 per month. November 2026 stops on the 11th. Three municipalities have fewer than 2,000 DPEs (Coubron 715, Gournay-sur-Marne 1,122, Vaujours 1,649).
- **Extent:** 1,185 rows in the incomplete month (0.28 %).
- **Probable cause:** gradual start of the new DPE in July 2021; extraction date; municipality size.
- **Treatment:** the last month is **flagged** (`flag_mois_incomplet`). The first months are kept but commented on.
- **Impact:** exclude the last month from monthly series (Q5). Show counts next to F/G shares for small municipalities (Q1).

### ANO-15 — The `Électricité` category mixes heating systems

- **Column(s):** `type_energie_principale_chauffage`
- **Description:** `Électricité` covers both direct electric heating and heat pumps.
- **Extent:** 103,026 rows (24.58 %) in `energie_chauffage = Électricité`.
- **Probable cause:** this field describes the energy, not the heating equipment.
- **Treatment:** **documented**. Heating energies are grouped in `energie_chauffage`.
- **Impact:** a hypothesis comparing direct electric heating with heat pumps cannot be tested with this field. Compare by energy: fuel oil, electricity, gas, heat network.

## Interpretation limits (not anomalies)

- **DPEs are not a representative sample of the housing stock.** They are mostly carried out for sales and rentals.
- **An association between a characteristic and a poor label does not prove causation.**
- **Fewer F/G DPEs over time does not prove the housing stock is improving.** See ANO-12 and ANO-13.


# Anomaly log — DPE-Insight

**Snapshot:** `data/raw/insee/logements_93_2023.csv.gz`, extracted from the INSEE dataset `DS_RP_LOGEMENT_PRINC` — *Logements - Principaux indicateurs (dossier complet)*, reference year 2023.

**Geographical scope:** Seine-Saint-Denis (department 93), 39 municipalities.

**Statistical unit:** dwelling.

**Source of the initial checks:** exploration of the raw INSEE extraction using pandas. The cleaning script is `src/cleaning_insee.py`. Its report is generated at `data/processed/insee/logements_93_2023_clean_report.json`.

**General rule:** no observation is deleted during cleaning. Statistical categories are preserved, and potential quality issues are identified through `flag_*` columns. Any exclusion must be justified by the specific analysis.

## Summary of the initial quality checks

| Check | Result | Status |
|---|---:|---|
| Number of observations | 4,017 | Verified |
| Number of source columns | 14 | Verified |
| Missing values | 0 | No missing values detected |
| Exact duplicate rows | 0 | No duplicates detected |
| Distinct municipalities | 39 | Expected coverage |
| Reference year | 2023 only | Consistent |
| Observations per municipality | 103 | Uniform in this extraction |
| Geographical identifier | `2026-COM-XXXXX` | Requires code extraction |
| Negative statistical values | Not yet assessed in the initial exploration | To verify in the cleaning report |

---

### ANO-01 — Geographical identifier includes a vintage prefix

- **Column(s):** `GEO`
- **Description:** geographical identifiers follow the format `2026-COM-93001`, rather than the five-character municipality code alone.
- **Extent:** 39 distinct municipality identifiers.
- **Probable cause:** INSEE uses a geographical coding vintage in addition to the municipality identifier.
- **Treatment:** **normalized**. A new column, `code_insee`, extracts the five-character municipality code. For example, `2026-COM-93001` becomes `93001`. The original `GEO` column is preserved.
- **Impact:** the extracted code is used to prepare the municipality-level join with ADEME's `code_insee_ban`. The geographical vintage (2026) must not be confused with the statistical reference year (2023).

### ANO-02 — Total categories (`_T`) coexist with detailed categories

- **Column(s):** `CARS`, `BUILD_END`, `NRG_SRC`, `TDW`, `TSH`, `CARPARK`, `NOR`, `OCS`, `L_STAY`
- **Description:** `_T` appears as a statistical modality in several dimensions. It represents a total category and not a missing value.
- **Extent:** observed in several dimensions. The initial extraction contains 4,017 observations.
- **Probable cause:** the INSEE dataset provides both aggregated totals and detailed breakdowns.
- **Treatment:** **kept and flagged**. The cleaning script creates `flag_modalite_totale` when at least one of the selected dimensions equals `_T`.
- **Impact:** totals must not be added to their detailed categories. Each analysis must select compatible modalities to avoid double counting.

### ANO-03 — Different measurement families in the same dataset

- **Column(s):** `RP_MEASURE`, `OBS_VALUE_NIVEAU`
- **Description:** the extraction contains four measurement families: `DWELLINGS`, `DWELLINGS_POPSIZE`, `DWELLINGS_ROOMS` and `DWELLING_L_STAY`.
- **Extent:** four distinct measurement families in the initial extraction.
- **Probable cause:** the INSEE dataset combines several indicators describing housing and its characteristics.
- **Treatment:** **kept and documented**. The measurement family is preserved in `RP_MEASURE`.
- **Impact:** observations from different measurement families must not be combined or compared without checking their statistical meaning and units. The relevant measures must be selected according to the research question.

### ANO-04 — Geographical vintage differs from the statistical reference year

- **Column(s):** `GEO`, `TIME_PERIOD`
- **Description:** the geographical identifier contains the prefix `2026`, whereas `TIME_PERIOD` is `2023`.
- **Extent:** all 4,017 observations.
- **Probable cause:** the dataset uses the geographical vintage of 1 January 2026 while describing the 2023 population census.
- **Treatment:** **kept and documented**. `TIME_PERIOD` remains the statistical reference year; the original geographical identifier is retained.
- **Impact:** the two dates describe different concepts and must not be interpreted as contradictory reference years.

### ANO-05 — Uniform number of observations per municipality

- **Column(s):** `GEO`, statistical dimensions
- **Description:** each of the 39 municipalities has 103 observations in the extraction.
- **Extent:** 39 municipalities, with 103 observations each.
- **Probable cause:** the same set of statistical breakdowns is available for each municipality in this extraction.
- **Treatment:** **documented**. No rows are removed based on this distribution.
- **Impact:** this regularity is a structural observation, not proof that all indicators have the same meaning or that their values are directly comparable.

### ANO-06 — Aggregated INSEE statistics and individual ADEME DPE records

- **Column(s):** `RP_MEASURE`, `GEO`, `OBS_VALUE_NIVEAU`; ADEME: `numero_dpe`, `code_insee_ban`
- **Description:** INSEE provides aggregated housing statistics, while ADEME provides individual energy performance diagnoses.
- **Extent:** affects the interpretation of the entire joined dataset.
- **Probable cause:** the two sources describe different statistical populations and collection processes.
- **Treatment:** **documented**. The join is performed at municipality level using the INSEE code. The original source variables are preserved.
- **Impact:** the number of DPE records must not be interpreted as the total number of dwellings. A municipality-level association does not establish causality or representativeness.

### ANO-07 — Negative statistical values

- **Column(s):** `OBS_VALUE_NIVEAU`
- **Description:** negative values were not assessed in the initial exploration.
- **Extent:** to be determined from the cleaning report.
- **Probable cause:** unknown until the relevant observations and measurement definitions have been examined.
- **Treatment:** **flagged if present** using `flag_valeur_negative`. No observation is deleted automatically.
- **Impact:** negative values must be investigated in the context of their measurement family before being included in an analysis.

### ANO-08 — Missing statistical dimensions

- **Column(s):** `CARS`, `BUILD_END`, `NRG_SRC`, `TDW`, `TSH`, `CARPARK`, `NOR`, `OCS`, `L_STAY`
- **Description:** no missing values were detected in these columns during the initial exploration.
- **Extent:** 0 missing values in the initial extraction.
- **Probable cause:** not applicable to the initial snapshot.
- **Treatment:** **checked** using `flag_dimension_manquante` in the cleaning script. The report must be reviewed after execution.
- **Impact:** any missing dimension detected in a future extraction must be investigated before filtering or aggregation.

## Interpretation limits (not anomalies)

- **INSEE observations are aggregated statistics.** They do not represent individual dwellings with an identifiable address.
- **The 2023 census and the ADEME DPE extraction do not cover exactly the same population or reference period.**
- **A municipality-level join provides contextual information.** It does not establish a causal relationship between housing characteristics and energy performance.
- **Total modalities and detailed categories must not be added together.** The statistical dimensions and measurement family must be checked before aggregation.
- **The 39 municipalities and 4,017 observations describe this extraction snapshot.** They should be checked again if the source dataset or extraction parameters change.



## ADEME–INSEE municipality-level join

The integration of ADEME and INSEE data was completed on 1 December 2026.

### ADEME municipality harmonization

- The ADEME extraction initially contained 40 municipality codes.
- The former Pierrefitte-sur-Seine code (`93059`) was mapped to the current Saint-Denis code (`93066`).
- This harmonization adds 5,505 DPE records, including 413 F/G records, to Saint-Denis.
- The final geographical scope contains 39 municipalities.

### Final ADEME extraction

- Total DPE records: 421,339.
- F/G records: 39,537.
- Overall F/G share: 9.38%.
- These figures concern DPE records, not unique dwellings.

### INSEE quality checks

The cleaned INSEE dataset contains:

- 4,017 observations.
- 39 municipalities.
- Reference year: 2023.
- Geographical vintage: 2026.
- No missing values.
- No negative statistical values.
- No duplicate observations.

### Construction-period consistency

The six detailed construction periods were compared with the INSEE aggregate `Y_LT2021`.

- Maximum absolute difference: approximately 0.00001.
- Municipalities with a difference greater than 0.01: 0.
- The detailed periods are therefore consistent with the aggregate, within floating-point precision.

### Final join validation

- INSEE municipalities: 39.
- ADEME municipalities after harmonization: 39.
- Final joined municipalities: 39.
- Municipalities without DPE records: 0.
- Duplicate municipality codes: 0.
- F/G count consistency: validated.

The final join is available in:

`data/processed/dpe_insee_communes_93.csv.gz`

The validation report is available in:

`data/processed/dpe_insee_communes_93_report.json`

### Vérification des données brutes ADEME — 02/12/2026

Un contrôle du fichier `data/raw/dpe_93.csv.gz` a été effectué avant la relance du pipeline.

Résultats :
- Nombre de lignes : 421 339.
- Nombre de codes communaux distincts : 40.
- Département : 93 pour l'ensemble des 421 339 enregistrements.

Le nombre de 40 codes communaux côté ADEME, contre 39 communes côté INSEE, s'explique par la fusion de Pierrefitte-sur-Seine (93059) avec Saint-Denis (93066).

Cette différence est prise en compte dans le script `join_insee_ademe.py` grâce au mapping communal.

Conclusion : le fichier brut ADEME est lisible et les contrôles de périmètre sont cohérents.