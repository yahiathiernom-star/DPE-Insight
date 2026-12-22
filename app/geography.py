"""Utilities for validating and joining commune indicators to GeoJSON."""

import json
import re
from pathlib import Path

import pandas as pd

from src.join_insee_ademe import COMMUNE_CODE_MAPPING


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_COMMUNE_GEOJSON = ROOT / "data" / "geo" / "communes_93.geojson"
INDICATOR_COLUMNS = (
    "code_insee",
    "nombre_diagnostics",
    "nombre_diagnostics_exploitables",
    "nombre_diagnostics_fg",
    "part_fg_pct",
)


def _normalize_code(value: object, source: str, position: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"Code INSEE absent ou non textuel dans {source}, ligne {position}.")
    code = value.strip()
    if not re.fullmatch(r"93\d{3}", code):
        raise ValueError(f"Code INSEE invalide dans {source}, ligne {position} : {value!r}.")
    return COMMUNE_CODE_MAPPING.get(code, code)


def join_commune_indicators_to_geojson(
    indicators: pd.DataFrame,
    geojson_path: Path = DEFAULT_COMMUNE_GEOJSON,
) -> tuple[dict, dict]:
    """Join commune indicators to GeoJSON by exact, harmonized INSEE code.

    The result includes every GeoJSON feature. Features without a matching
    indicator retain null metric values and are listed in the compatibility
    report. No name-based or approximate matching is performed.
    """
    missing_columns = [column for column in INDICATOR_COLUMNS if column not in indicators.columns]
    if missing_columns:
        raise ValueError("Colonnes indicateurs absentes : " + ", ".join(missing_columns))

    try:
        geojson = json.loads(Path(geojson_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Impossible de lire le GeoJSON communal : {exc}") from exc
    if (
        not isinstance(geojson, dict)
        or geojson.get("type") != "FeatureCollection"
        or not isinstance(geojson.get("features"), list)
    ):
        raise ValueError("Le fichier géographique doit être une GeoJSON FeatureCollection.")

    indicator_rows = {}
    for position, row in enumerate(indicators.to_dict(orient="records"), start=1):
        code = _normalize_code(row["code_insee"], "indicateurs ADEME", position)
        if code in indicator_rows:
            raise ValueError(f"Code INSEE dupliqué après harmonisation dans les indicateurs : {code}.")
        indicator_rows[code] = row

    geo_features = {}
    normalized_features = []
    for position, feature in enumerate(geojson["features"], start=1):
        if not isinstance(feature, dict) or not isinstance(feature.get("properties"), dict):
            raise ValueError(f"Feature GeoJSON invalide à la position {position}.")
        geometry = feature.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            raise ValueError(f"Géométrie communale invalide à la position {position}.")
        properties = feature["properties"]
        if properties.get("code_insee_du_departement") != "93":
            raise ValueError(f"Feature hors du département 93 à la position {position}.")
        code = _normalize_code(properties.get("code_insee"), "géométries", position)
        if code in geo_features:
            raise ValueError(f"Code INSEE dupliqué après harmonisation dans les géométries : {code}.")
        geo_features[code] = feature
        normalized_features.append((code, feature))

    indicator_codes = set(indicator_rows)
    geometry_codes = set(geo_features)
    matched_codes = indicator_codes & geometry_codes
    raw_indicator_codes = set(indicators["code_insee"].dropna().astype(str))
    raw_geometry_codes = {
        feature["properties"].get("code_insee") for feature in geojson["features"]
    }
    harmonized_codes = {
        old: new
        for old, new in COMMUNE_CODE_MAPPING.items()
        if old in raw_indicator_codes or old in raw_geometry_codes
    }
    joined = dict(geojson)
    joined["features"] = []
    for code, feature in normalized_features:
        result_feature = dict(feature)
        source_properties = feature["properties"]
        row = indicator_rows.get(code)
        name = None
        if row is not None and pd.notna(row.get("commune")):
            name = str(row["commune"])
        if name is None:
            name = source_properties.get("nom_officiel")
        properties = {
            "code_insee": code,
            "nom_commune": name,
            "nombre_diagnostics": None,
            "nombre_diagnostics_exploitables": None,
            "nombre_diagnostics_fg": None,
            "part_fg_pct": None,
        }
        if row is not None:
            properties.update(
                {
                    "nombre_diagnostics": int(row["nombre_diagnostics"]),
                    "nombre_diagnostics_exploitables": int(row["nombre_diagnostics_exploitables"]),
                    "nombre_diagnostics_fg": int(row["nombre_diagnostics_fg"]),
                    "part_fg_pct": (
                        None if pd.isna(row["part_fg_pct"]) else float(row["part_fg_pct"])
                    ),
                }
            )
        result_feature["properties"] = properties
        joined["features"].append(result_feature)

    report = {
        "nombre_communes_indicateurs": len(indicator_codes),
        "nombre_geometries": len(geometry_codes),
        "nombre_communes_associees": len(matched_codes),
        "codes_ademe_sans_geometrie": sorted(indicator_codes - geometry_codes),
        "codes_geometries_sans_indicateur_ademe": sorted(geometry_codes - indicator_codes),
        "regle_harmonisation_connue": COMMUNE_CODE_MAPPING,
        "codes_harmonises_dans_jointure": harmonized_codes,
    }
    return joined, report
