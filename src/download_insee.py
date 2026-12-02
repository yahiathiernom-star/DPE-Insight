
"""Download INSEE housing data for Seine-Saint-Denis (93), 2023."""

import csv
import gzip
import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


# INSEE Melodi API
API_URL = "https://api.insee.fr/melodi/data/DS_RP_LOGEMENT_PRINC"

# API officielle des communes
COMMUNES_URL = (
    "https://geo.api.gouv.fr/departements/93/communes?fields=code"
)

DEPARTMENT = "93"
YEAR = "2023"
MAX_RESULTS = 40_000

# Local output
OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "raw"
    / "insee"
    / "logements_93_2023.csv.gz"
)


def get_json(url):
    """Retrieve JSON data from an API."""

    request = Request(
        url,
        headers={
            "User-Agent": "DPE-Insight student project",
            "Accept": "application/json",
        },
    )

    with urlopen(request, timeout=180) as response:
        return json.load(response)


def calculate_sha256(path):
    """Calculate the SHA-256 checksum of a file."""

    digest = hashlib.sha256()

    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def download():
    """Download and save INSEE data for department 93."""

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    # STEP 1: Retrieve the 39 communes of department 93
    print("Récupération des communes du département 93...")

    communes = get_json(COMMUNES_URL)
    commune_codes = [commune["code"] for commune in communes]

    print(f"{len(commune_codes)} communes trouvées.")

    if not commune_codes:
        raise RuntimeError("Aucune commune trouvée pour le département 93.")

    # STEP 2: Build the API request
    params = [
        ("GEO", f"COM-{code}")
        for code in commune_codes
    ]

    params.extend([
        ("TIME_PERIOD", YEAR),
        ("maxResult", str(MAX_RESULTS)),
    ])

    url = f"{API_URL}?{urlencode(params)}"

    # STEP 3: Retrieve INSEE observations
    print("Interrogation de l'API INSEE...")

    data = get_json(url)
    observations = data.get("observations", [])

    if not observations:
        raise RuntimeError(
            "L'API INSEE n'a retourné aucune observation."
        )

    print(f"{len(observations)} observations reçues.")

    if len(observations) >= MAX_RESULTS:
        raise RuntimeError(
            "La limite de résultats est atteinte. "
            "Il faudra découper la requête en plusieurs parties."
        )

    # STEP 4: Convert observations into CSV rows
    rows = []

    for observation in observations:

        row = dict(observation.get("dimensions", {}))

        measures = observation.get("measures", {})

        for name, measure in measures.items():

            if isinstance(measure, dict):
                row[name] = measure.get("value")
            else:
                row[name] = measure

        rows.append(row)

    # STEP 5: Verify that all observations belong to department 93
    expected_geos = {
        f"COM-{code}"
        for code in commune_codes
    }

    for row in rows:

        geo_code = str(row.get("GEO", ""))

        # INSEE may return codes such as 2026-COM-93001.
        # We compare the end of the code to the expected commune code.
        if not any(
            geo_code.endswith(expected_code)
            for expected_code in expected_geos
        ):
            raise ValueError(
                f"Code géographique inattendu : {geo_code}"
            )

        if row.get("TIME_PERIOD") != YEAR:
            raise ValueError(
                f"Période inattendue : {row.get('TIME_PERIOD')}"
            )

    print("Vérification géographique et temporelle réussie.")

    # STEP 6: Prepare CSV columns
    columns = list(dict.fromkeys(
        column
        for row in rows
        for column in row.keys()
    ))

    # STEP 7: Save compressed CSV safely
    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(
            dir=OUTPUT.parent,
            suffix=".tmp",
            delete=False
        ) as temp_file:

            temp_path = Path(temp_file.name)

        with gzip.open(
            temp_path,
            "wt",
            encoding="utf-8",
            newline=""
        ) as compressed:

            writer = csv.DictWriter(
                compressed,
                fieldnames=columns
            )

            writer.writeheader()
            writer.writerows(rows)

        # Replace the final file only after successful writing
        temp_path.replace(OUTPUT)

    except Exception:

        if temp_path and temp_path.exists():
            temp_path.unlink()

        raise

    # STEP 8: Calculate file checksum
    digest = calculate_sha256(OUTPUT)

    # STEP 9: Create extraction manifest
    manifest = {
        "source": API_URL,
        "dataset": "DS_RP_LOGEMENT_PRINC",
        "department": DEPARTMENT,
        "year": YEAR,
        "geographic_reference": "2026",
        "number_of_communes": len(commune_codes),
        "number_of_observations": len(rows),
        "columns": columns,
        "retrieved_at_utc": datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds"),
        "file": OUTPUT.name,
        "sha256_gzip": digest,
    }

    manifest_path = OUTPUT.with_name(
        "logements_93_2023_manifest.json"
    )

    manifest_path.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    # STEP 10: Display results
    print("\n===================================")
    print("TÉLÉCHARGEMENT INSEE TERMINÉ")
    print("===================================")
    print("Département :", DEPARTMENT)
    print("Année :", YEAR)
    print("Communes :", len(commune_codes))
    print("Observations :", len(rows))
    print("Colonnes :", len(columns))
    print("Fichier :", OUTPUT)
    print("SHA-256 :", digest)
    print("Manifeste :", manifest_path)


if __name__ == "__main__":
    download()
