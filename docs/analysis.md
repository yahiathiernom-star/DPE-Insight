
# Statistical Analysis — DPE-Insight

## 1. Objective

The objective of this analysis is to identify the territories and
housing profiles that should be prioritized for energy renovation
in Seine-Saint-Denis (department 93).

The analysis focuses on energy performance certificates (DPE)
and particularly on properties classified as F or G.

## 2. Dataset Overview

- Data source: ADEME.
- Geographic scope: Seine-Saint-Denis (93).
- Study period: July 2021 to November 2026.
- Total number of DPE records: 419,164.
- Number of variables after cleaning: 24.
- Number of commune identifiers: 40.
- Number of individual house and apartment DPE records: 408,923.
- Number of F/G records: 38,215.
- Overall F/G rate among houses and apartments: 9.35%.

Building-level certificates are excluded from housing-specific
indicators to avoid mixing different observation units.

The incomplete month of November 2026 is excluded from
temporal analyses.

## 3. Data Quality

The analysis includes:

- Identification of missing values.
- Examination of variable types.
- Calculation of variable cardinalities.
- Identification of extreme values.
- Verification of the consistency of aggregated indicators.

The main missing-value issues are:

| Variable | Missing values | Percentage |
|---|---:|---:|
| Construction year | 158,604 | 37.84% |
| Living area | 10,266 | 2.45% |
| Energy consumption | 5 | 0.0012% |
| GHG emissions | 5 | 0.0012% |

Construction periods are preferred to exact construction years
because of the high proportion of missing construction years.

Quality flags are used to exclude selected abnormal values
from quantitative analyses without deleting the original records.

## 4. Descriptive Statistics

Three quantitative variables were analyzed:

- Energy consumption (kWhEP/m²/year).
- Greenhouse gas emissions (kgCO2eq/m²/year).
- Living area (m²).

| Statistic | Consumption | Emissions | Living area |
|---|---:|---:|---:|
| Mean | 202.77 | 29.16 | 60.27 |
| Median | 180.30 | 23.00 | 59.10 |
| Standard deviation | 101.53 | 24.94 | 27.19 |
| First quartile | 130.00 | 11.20 | 43.00 |
| Third quartile | 250.50 | 40.00 | 74.00 |

The median is particularly useful for energy consumption
and emissions because extreme values can influence the mean.

The descriptive statistics use variable-specific filters.
Consumption and emissions include building-level records,
while living area is restricted to houses and apartments.

Extreme emission values are retained for investigation.
They should not automatically be considered data errors.

## 5. Business Questions

### Q1 — Where are energy-inefficient properties concentrated?

Two complementary indicators were calculated:

- Number of DPE records classified as F or G.
- Percentage of DPE records classified as F or G.

Highest number of F/G records:

| Commune | F/G records |
|---|---:|
| Montreuil | 3,798 |
| Aubervilliers | 2,702 |
| Pantin | 2,153 |
| Saint-Denis | 1,944 |
| Saint-Ouen-sur-Seine | 1,846 |

Highest F/G rates:

| Commune | F/G rate |
|---|---:|
| Le Raincy | 20.80% |
| Dugny | 20.03% |
| Drancy | 19.02% |
| Les Pavillons-sous-Bois | 18.90% |
| Villemomble | 17.01% |

Absolute counts and relative rates provide different
perspectives for renovation planning.

### Q2 — Which housing types are most affected?

| Housing type | DPE records | F/G records | F/G rate |
|---|---:|---:|---:|
| House | 36,178 | 10,825 | 29.92% |
| Apartment | 372,745 | 27,390 | 7.35% |

Houses have a substantially higher F/G rate.

However, apartments account for a larger absolute number
of F/G records.

### Q3 — Are older properties more affected?

| Construction period | F/G rate |
|---|---:|
| Before 1948 | 31.03% |
| 1948–1974 | 8.89% |
| 1975–1977 | 3.75% |
| 1978–1982 | 3.04% |
| 1983–1988 | 0.96% |
| 1989–2000 | 0.52% |
| 2001–2005 | 1.34% |
| 2006–2012 | 0.14% |
| 2013–2021 | 0.04% |
| After 2021 | 0.03% |

Older construction periods are generally associated with
higher F/G rates.

### Q4 — Which heating energy sources are associated
### with the lowest energy performance?

| Heating energy | F/G records | F/G rate |
|---|---:|---:|
| Heating oil | 3,512 | 72.53% |
| Wood | 150 | 16.23% |
| Electricity | 13,334 | 13.23% |
| Natural gas | 19,293 | 10.29% |
| LPG / propane | 41 | 4.30% |
| District heating | 1,872 | 1.64% |

Heating oil has the highest F/G rate among the identified
energy categories with sufficient observations.

Natural gas accounts for the highest absolute number
of F/G records.

The dataset does not reliably distinguish direct electric
heating from electric heat pumps.

The Other and Unknown categories are excluded from this
comparison because they contain fewer than 30 observations.

### Q5 — How has energy performance evolved over time?

Monthly and annual indicators were calculated, including:

- Number of DPE records.
- Number of F/G records.
- Percentage of F/G records.
- Distribution of energy classes from A to G.

| Year | F/G rate |
|---|---:|
| 2021 | 22.34% |
| 2022 | 13.27% |
| 2023 | 9.21% |
| 2024 | 7.35% |
| 2025 | 9.48% |
| 2026 | 7.85% |

The overall trend is downward, although an increase
is observed in 2025.

The years 2021 and 2026 have partial coverage.

Changes in the composition of diagnosed properties
and in DPE regulations must be considered when
interpreting this evolution.

## 6. Hypothesis Testing

Chi-square tests of independence were used to assess
associations between categorical variables and F/G status.

The significance threshold was set at 5%.

Categories containing fewer than 30 observations were
excluded from the relevant statistical tests.

### H1 — Construction period

Properties built before 1975 are expected to have
higher F/G rates.

Results:

- Before 1975: 15.14%.
- From 1975 onwards: 1.11%.

The chi-square test indicates a statistically significant
association.

Conclusion: H1 is supported by the observed data.

### H2 — Heating energy

Heating oil and electricity are expected to be associated
with poorer energy performance than selected alternatives.

Results:

- Heating oil: 72.53%.
- Electricity: 13.23%.
- Natural gas: 10.29%.
- District heating: 1.64%.

The global chi-square test indicates a statistically
significant association.

Conclusion: H2 is partially supported.

The available energy categories do not allow a direct
comparison between electric resistance heating and
heat pumps.

The global test does not establish the significance
of every individual pairwise comparison.

### H3 — Housing type

Houses are expected to have a higher F/G rate
than apartments.

Results:

- Houses: 29.92%.
- Apartments: 7.35%.

The chi-square test indicates a statistically significant
association.

Conclusion: H3 is supported by the observed data.

### H4 — Temporal evolution

The proportion of F/G records is expected to decrease
over the study period.

The monthly trend and annual indicators show an overall
decline, despite temporary increases.

Conclusion: H4 is descriptively supported.

This analysis does not demonstrate a causal effect
of renovation policies.

## 7. Cross-Analysis

Several combinations of variables were analyzed:

- Construction period and housing type.
- Heating energy and housing type.
- Construction period and heating energy.
- Year and housing type.
- Year and heating energy.
- Housing type, construction period and heating energy.

These analyses provide more detailed housing profiles
and help identify potential confounding factors.

Examples:

| Housing profile | F/G rate |
|---|---:|
| Houses built before 1948 | 42.93% |
| Houses heated with oil | 81.61% |
| Houses built before 1948 and heated with oil | 87.91% |
| Houses built in 1948–1974 and heated with oil | 80.85% |

Groups containing fewer than 30 records are excluded
from the advanced profile rankings.

## 8. Correlation Analysis

Spearman's rank correlation coefficient was used to
measure associations between quantitative variables.

| Variables | Spearman correlation |
|---|---:|
| Energy consumption and GHG emissions | 0.48 |
| Energy consumption and living area | -0.19 |
| GHG emissions and living area | 0.05 |

Energy consumption and emissions show a moderate
positive association.

Living area has a weak negative association with
energy consumption per square meter.

The association between living area and emissions
per square meter is close to zero.

Correlation does not imply causation.

## 9. Regulatory Periods

The temporal analysis distinguishes three periods:

| Period | F/G rate |
|---|---:|
| Before July 2024 | 10.38% |
| July 2024 to December 2025 | 8.65% |
| From January 2026 | 7.85% |

These periods are intended to account for changes
in DPE assessment rules.

The observed differences cannot be attributed directly
to regulatory changes without further analysis.

Official regulatory references should be added
to support the interpretation of these periods.

## 10. Renovation Priorities

The analysis identifies two complementary approaches.

### Territorial priorities

Prioritize communes with:

- A high absolute number of F/G records.
- A high proportion of F/G records.

Montreuil and Aubervilliers have high absolute counts.

Le Raincy, Dugny and Drancy have high relative rates.

### Housing priorities

Particular attention should be given to:

- Houses built before 1975.
- Properties heated with oil.
- Older apartments with high absolute F/G counts.

Apartments built before 1948 and heated with electricity
represent 7,992 F/G records.

Houses built before 1948 and heated with oil have
an F/G rate of 87.91%.

These profiles represent potential renovation priorities
within the observed dataset, not estimates of the entire
housing stock.

## 11. Consistency Checks

The aggregated indicators were checked against
their reference datasets.

| Analysis | DPE records | F/G records |
|---|---:|---:|
| Q1 - Communes | 408,923 | 38,215 |
| Q2 - Housing types | 408,923 | 38,215 |
| Q3 - Construction periods | 408,923 | 38,215 |
| Q4 - Heating energy | 408,923 | 38,215 |
| Q5 - Temporal evolution | 407,775 | 38,053 |

All five automated consistency checks passed.

The difference in Q5 is explained by the exclusion
of the incomplete month of November 2026.

## 12. Limitations

- A DPE record does not necessarily represent a unique property.
- Repeated certificates may affect statistical independence.
- Diagnosed properties may not represent the entire housing stock.
- Statistical associations do not demonstrate causality.
- Changes in DPE regulations affect temporal comparability.
- Exact construction years contain many missing values.
- Small categories may produce unstable percentages.
- Heating energy categories do not identify every heating technology.
- Historical commune identifiers require harmonization
  before joining external geographic datasets.

Normalization against external housing-stock data
would improve territorial comparisons.

The external INSEE data integration remains to be
completed or confirmed at project level.

## 13. Technical Implementation

The statistical analysis is implemented in:

`src/indicators.py`

The main libraries used are:

- Pandas: data manipulation and aggregation.
- NumPy: numerical calculations and temporal trends.
- SciPy: statistical hypothesis testing.
- Pathlib: portable file paths.

Reusable functions are provided for integration into
the notebook and dashboard.

### Installation

From the project root:

    python -m pip install -r requirements.txt

### Execution

    python src/indicators.py

The cleaned dataset must be available at:

`data/processed/dpe_93_clean.csv.gz`

## 14. Conclusion

The analysis identifies construction period, housing type
and heating energy as important variables associated
with energy performance.

Older houses and properties heated with oil present
particularly high F/G rates.

Territorial renovation strategies should consider both
absolute counts and relative rates.

These results provide a statistical basis for the
project's notebook, dashboard and final recommendations.


## 4. À ajouter à `analysis.md`

Ton analyse contient déjà les résultats ADEME de l'ancienne extraction. Ajoute cette section à la fin pour présenter la nouvelle intégration INSEE sans mélanger les deux versions.

```markdown
---

## 15. INSEE Data Integration

### 15.1 Objective

INSEE housing statistics were integrated to provide additional territorial context for the ADEME analysis.

The objective is to compare municipality-level energy performance indicators with housing characteristics.

### 15.2 INSEE Dataset

The selected dataset is `DS_RP_LOGEMENT_PRINC` — Housing: Main Indicators.

- Reference year: 2023.
- Geographical vintage: 2026.
- Department: Seine-Saint-Denis (93).
- Municipalities: 39.
- Observations: 4,017.
- Statistical unit: dwelling.

### 15.3 Data Preparation

The geographical identifier was extracted from the `GEO` column.

For example:

`2026-COM-93001` becomes `93001`.

The original `GEO` column was preserved.

Statistical dimensions were retained as categorical variables, and total modalities (`_T`) were treated as statistical categories rather than missing values.

### 15.4 Municipality Harmonization

ADEME contained 40 municipality codes because of the historical code for Pierrefitte-sur-Seine (`93059`).

This code was mapped to Saint-Denis (`93066`) to match the INSEE geographical scope.

The final integration covers 39 municipalities.

### 15.5 Join Method

The integration was performed using:

- ADEME: `code_insee_ban`.
- INSEE: `code_insee`.

The join was performed at municipality level.

### 15.6 Construction Period Indicators

The INSEE construction-period breakdown uses:

- `RP_MEASURE = DWELLINGS`.
- `OCS = DW_MAIN`.
- `TDW = _T`.
- Detailed values of `BUILD_END`.

The six detailed construction periods were checked against the aggregate `Y_LT2021`.

The maximum absolute difference was approximately 0.00001, with no municipality exceeding a difference of 0.01.

### 15.7 Final Integration Results

| Indicator | Result |
|---|---:|
| INSEE municipalities | 39 |
| ADEME municipalities after harmonization | 39 |
| Final joined municipalities | 39 |
| ADEME DPE records | 421,339 |
| ADEME F/G records | 39,537 |
| Overall ADEME F/G share | 9.38% |
| Duplicate municipality codes | 0 |
| Municipalities without DPE records | 0 |

All municipality-level join validation checks passed.

### 15.8 Output Files

Main joined dataset:

`data/processed/dpe_insee_communes_93.csv.gz`

Validation report:

`data/processed/dpe_insee_communes_93_report.json`

Municipality-name enriched dataset:

`data/processed/dpe_insee_communes_93_indicators_named.csv.gz`

### 15.9 Interpretation Limitations

INSEE provides statistical estimates of dwellings, whereas ADEME provides individual DPE records.

Consequently:
- A DPE record must not be interpreted as a unique dwelling.
- The number of DPE records is not the total number of dwellings.
- The two datasets do not describe exactly the same statistical population or reference period.
- Municipality-level associations do not demonstrate causality.
- The INSEE construction-period breakdown described above concerns main residences.

The integration provides additional contextual information for territorial analysis, but it does not estimate the energy performance of the entire housing stock.

