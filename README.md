# DPE-Insight

DPE-Insight is an exploratory Streamlit dashboard for energy performance certificates (DPEs) recorded in Seine-Saint-Denis (department 93). It uses ADEME open data to help the departmental housing service explore the volume and distribution of diagnostics rated F or G and the housing characteristics recorded alongside them.

## Project scope and interpretation

- **Territory:** Seine-Saint-Denis (93), with commune-level indicators and a map of its 39 communes.
- **Main source:** [ADEME — existing homes DPE records](https://data.ademe.fr/datasets/meg-83tjwtg8dyz4vv7h1dqe).
- **Working definition:** an energy-inefficient diagnostic has an energy label F or G. This uses the energy label, not the greenhouse-gas label.
- **Geometries:** IGN ADMIN EXPRESS COG CARTO, under Licence Ouverte Etalab 2.0. Source and retrieval information are in [`data/geo/communes_93_manifest.json`](data/geo/communes_93_manifest.json).

The dashboard describes recorded diagnostics, not an exhaustive census of homes. One home may have more than one DPE. Counts are therefore counts of diagnostics, and the F/G share among classifiable DPEs is not the prevalence of energy-inefficient housing in the housing stock. Characteristic comparisons are descriptive and do not establish causality. INSEE indicators are not currently integrated into the dashboard.

## Quick start

Use Python 3.11 or later. From the project root, create a virtual environment and install the pinned project dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

### Prepare the data

The raw ADEME extract and cleaned CSV are local files excluded from Git. If they are not already available, download and clean the department 93 extract:

```bash
python src/download.py
python src/cleaning.py
```

The dashboard expects the cleaned file at `data/processed/dpe_93_clean.csv.gz`. The download script writes `data/raw/dpe_93.csv.gz` and a manifest; the cleaning script writes the processed CSV and a quality report. ADEME data may change when refreshed, so retain the extraction date and manifest when comparing analyses.

The commune GeoJSON is already included in `data/geo/communes_93.geojson`; no geographic download is required to launch the dashboard.

### Launch the dashboard

From the project root, with the virtual environment active and the processed file present:

```bash
python3 -m streamlit run app/dashboard.py
```

Streamlit prints a local URL, usually `http://localhost:8501`. If you already have the processed ADEME file, you can launch the dashboard directly without rerunning the download or cleaning steps.

## Dashboard contents

Global filters for DPE year and housing type apply across the dashboard.

The default overview is arranged for a single desktop screen: diagnostic totals and the A–G distribution appear above the commune map and Top 15 ranking. Monthly evolution, housing-characteristic comparisons, and detailed tables remain available in tabs. On smaller screens the layout allows normal scrolling so that content does not get clipped.

1. **Overview:** total diagnostics, F/G diagnostics, F/G share among classifiable A–G diagnostics, communes covered, and the A–G label distribution.
2. **Monthly evolution:** number of dated diagnostics per month, with incomplete months identified.
3. **Territorial distribution:** interactive map of the 39 communes, commune selection and detail, Top 15 ranking, and an expandable full commune table. Commune codes remain text and `93059` is harmonized to `93066`.
4. **Housing characteristics:** F/G share by construction period with A–G counts; energy-label distribution by main heating energy with category sizes; F/G volume and share by housing type.

F/G shares use classifiable A–G diagnostics as their denominator. The heating-energy category “Électricité” does not distinguish direct electric heating from heat pumps. Missing or unclassifiable values are handled explicitly where relevant.

## Tests and checks

The test suite uses pytest. Install it in the active environment if it is not already available, then run:

```bash
python -m pip install pytest
python -m pytest -q
python -m compileall -q app tests
git diff --check
```

## Project structure

```text
app/dashboard.py          Streamlit entry point and page layout
app/data.py               Data loading and global filters
app/metrics.py            Dashboard aggregations and indicator definitions
app/geography.py          Validated commune-to-GeoJSON join
app/map_visualization.py  Interactive Plotly commune map
app/visualizations.py     Housing-characteristic Plotly figures
src/download.py           ADEME data download
src/cleaning.py           Data cleaning and quality report
src/indicators.py         Existing analysis indicators
data/geo/                 Commune GeoJSON and source manifest
data/raw/                 Local source extract (not tracked by Git)
data/processed/           Local cleaned data (not tracked by Git)
docs/                     Analysis questions, decisions, anomalies, and methods
tests/                    Dashboard data, metric, map, and visualization tests
```

The INSEE scripts in `src/` are separate from the dashboard. Their data files are not included in the repository, and the dashboard does not display INSEE indicators.
