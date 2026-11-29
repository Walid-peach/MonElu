"""Seat identity for the circonscription lookup (ADR-047).

A seat is `(department, circonscription)`: the department code as `deputies.department`
codes are normalized by `api.departments_data.normalize_department_code` ("01", "2A",
"971", "99") and the circonscription number as an int.

The boundary source codes overseas départements with the Ministère de l'Intérieur's
letter codes (ZA for Guadeloupe ...) and writes circonscriptions as "0104" or "ZA01";
`seat_key_from_source` is the one place that translation happens.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely

INTERIOR_OVERSEAS_CODES = {
    "ZA": "971",
    "ZB": "972",
    "ZC": "973",
    "ZD": "974",
    "ZM": "976",
    "ZS": "975",
    "ZX": "977",
    "ZW": "986",
    "ZP": "987",
    "ZN": "988",
    "ZZ": "99",
}


def seat_key_from_source(department: str, circonscription: str) -> tuple[str, int]:
    """("ZA", "ZA01") -> ("971", 1); ("01", "0104") -> ("01", 4); ("2A", "2A02") -> ("2A", 2)."""
    department = department.strip().upper()
    department = INTERIOR_OVERSEAS_CODES.get(department, department)
    number = int(circonscription.strip()[-2:])
    return department, number


BOUNDARY_FILE = Path(__file__).resolve().parent.parent / "data" / "geo" / "circonscriptions.geojson"

BOUNDARY_SOURCE = {
    "name": "Contours géographiques des circonscriptions législatives (p20, simplifié)",
    "producer": "Jérôme Desboeufs, à partir des contours de bureaux de vote (INSEE) "
    "et de la liste des bureaux par circonscription (Ministère de l'Intérieur)",
    "page": "https://www.data.gouv.fr/datasets/contours-geographiques-des-circonscriptions-legislatives",
    "download_url": "https://www.data.gouv.fr/api/1/datasets/r/67c0f382-dc8d-4d1f-8a76-1162c53b9dfe",
    "version": "2024-06-13",
    "licence": "Licence Ouverte / Open Licence 2.0",
}

TOTAL_SEATS = 577

BOUNDARY_TOLERANCE_M = 50

EARTH_RADIUS_M = 6_371_000
METRES_PER_DEGREE = math.pi * EARTH_RADIUS_M / 180


def ground_distances_m(lon, lat, geoms, within_m: float) -> np.ndarray:
    """Distance on the ground, in metres, from each point to its geometry.

    Measured in a local frame around each point, where a degree of longitude is
    `cos(lat)` times shorter than a degree of latitude, so the nearest point is
    the nearest on the ground (#746). The nearest point in raw degrees is not:
    across an oblique edge it is farther, and a seat 49 m away read as 53 m.
    Each geometry is first cut to the square of side 2 * `within_m` around its
    point, which holds every point closer than `within_m`; a geometry with
    nothing left in it is farther and reads as infinity, as does any distance
    beyond `within_m`. `lon`, `lat` and `geoms` are parallel sequences.
    """
    lon = np.asarray(lon, dtype=np.float64)
    lat = np.asarray(lat, dtype=np.float64)
    geoms = np.asarray(geoms, dtype=object)
    if len(geoms) == 0:
        return np.empty(0)
    scale = np.cos(np.radians(lat))
    half_lat = within_m / METRES_PER_DEGREE
    half_lon = half_lat / scale
    near = shapely.intersection(
        geoms, shapely.box(lon - half_lon, lat - half_lat, lon + half_lon, lat + half_lat)
    )
    coords, owner = shapely.get_coordinates(near, return_index=True)
    local = np.column_stack(
        (
            (coords[:, 0] - lon[owner]) * scale[owner] * METRES_PER_DEGREE,
            (coords[:, 1] - lat[owner]) * METRES_PER_DEGREE,
        )
    )
    near = shapely.set_coordinates(near, local)
    metres = shapely.distance(near, shapely.points(np.zeros(len(near)), np.zeros(len(near))))
    return np.where(np.isnan(metres) | (metres > within_m), np.inf, metres)


SEATS_WITHOUT_SHAPE: dict[str, tuple[int, ...]] = {
    "977": (1,),
    "986": (1,),
    "987": (1, 2, 3),
    "988": (1, 2),
    "99": tuple(range(1, 12)),
}

ABROAD_DEPARTMENT = "99"

ABROAD_SEAT_REGIONS: dict[int, str] = {
    1: "Canada et États-Unis",
    2: "Amérique latine et Caraïbes",
    3: "Europe du Nord (Royaume-Uni, Irlande, pays nordiques et baltes)",
    4: "Benelux",
    5: "Espagne, Portugal, Andorre et Monaco",
    6: "Suisse et Liechtenstein",
    7: "Allemagne, Europe centrale et Balkans",
    8: "Italie, Grèce, Turquie, Israël, Chypre et Malte",
    9: "Maghreb et Afrique de l'Ouest",
    10: "Afrique centrale, orientale et australe, Proche et Moyen-Orient",
    11: "Europe de l'Est, Asie et Océanie",
}


def iter_features(path: Path = BOUNDARY_FILE) -> Iterator[dict]:
    """The features of the boundary file, one at a time.

    `scripts/export_circonscriptions.py` writes one feature per line, so this never
    parses the whole file at once: loading it that way kept about 130 MB of parsed
    coordinates in the API process, a line at a time keeps about 18 MB.
    """
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if line.startswith('{"type":"Feature"'):
                yield json.loads(line)
