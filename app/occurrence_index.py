"""
occurrence_index.py — eVOV
Runtime interface to the pre-built occurrence index.

When occurrence_index.json exists (built by scripts/build_full_index.py),
the API uses it instead of querying GBIF live. This gives:
  - Faster responses (local lookup vs API call)
  - Reproducible results
  - Curated, multi-layer validated data
  - Full ~17k species coverage

If the index does not exist, the app falls back to live GBIF queries.
"""
from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

INDEX_PATH = Path(__file__).parent.parent / "data" / "occurrence_index.json"

_index: Optional[dict] = None   # species_name → record
_loaded = False


def _load():
    global _index, _loaded
    if _loaded:
        return
    _loaded = True
    if not INDEX_PATH.exists():
        log.info("occurrence_index.json not found — using live GBIF mode")
        _index = None
        return
    try:
        raw = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        _index = raw.get("species", {})
        log.info("Loaded occurrence index: %d species", len(_index))
    except Exception as e:
        log.error("Failed to load occurrence index: %s", e)
        _index = None


def is_available() -> bool:
    _load()
    return _index is not None and len(_index) > 0


def query_species(species_name: str, lat: float, lon: float,
                  radius_km: float = 100) -> dict:
    """
    Query the local index for a species at the given location.

    Returns dict with:
        n50, n100, n250         — records within each radius band
        nearest_distance_km     — km to nearest curated cell centroid
        recency_score           — mean recency of nearby cells
        n_cells_total           — total cells in index for this species
        in_index                — bool
    """
    _load()
    if not _index or species_name not in _index:
        return {"in_index": False, "n50": 0, "n100": 0, "n250": 0,
                "nearest_distance_km": None, "recency_score": 0.3,
                "n_cells_total": 0}

    rec   = _index[species_name]
    cells = rec.get("occurrence_cells", {})

    if not cells:
        return {"in_index": True, "n50": 0, "n100": 0, "n250": 0,
                "nearest_distance_km": None, "recency_score": 0.3,
                "n_cells_total": 0}

    n50 = n100 = n250 = 0
    nearest = float("inf")
    recency_vals = []

    for cell_data in cells.values():
        clat = cell_data["lat"]
        clon = cell_data["lon"]

        # Haversine distance to cell centroid
        phi1, phi2 = math.radians(lat), math.radians(clat)
        dphi = math.radians(clat - lat)
        dl   = math.radians(clon - lon)
        a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dl/2)**2
        d = 2 * 6371.0 * math.asin(math.sqrt(a))

        weight = cell_data.get("n_records", 1)
        if d < nearest:
            nearest = d

        # Count records per band (weighted by records in cell)
        if d <= 50:
            n50  += weight
        if d <= 100:
            n100 += weight
        if d <= 250:
            n250 += weight

        if d <= radius_km and cell_data.get("recency_score") is not None:
            recency_vals.append(cell_data["recency_score"])

    recency = (sum(recency_vals) / len(recency_vals)) if recency_vals else rec.get("recency_score", 0.3)

    return {
        "in_index":             True,
        "n50":                  n50,
        "n100":                 n100,
        "n250":                 n250,
        "nearest_distance_km":  round(nearest, 1) if nearest < float("inf") else None,
        "recency_score":        round(recency, 3),
        "n_cells_total":        len(cells),
        "n_curated_records":    rec.get("n_curated_records", 0),
        "n_specimens":          rec.get("n_specimens", 0),
        "iucn_status":          rec.get("iucn_status", "NE"),
        "year_max":             rec.get("year_max"),
    }


def get_all_species_for_region(lat: float, lon: float,
                                radius_km: float = 250) -> list[dict]:
    """
    Return all index species with at least one curated cell within radius_km.
    Used as the primary species pool when index is available.
    """
    _load()
    if not _index:
        return []

    results = []
    for sp_name, rec in _index.items():
        cells = rec.get("occurrence_cells", {})
        if not cells:
            continue

        # Quick check: any cell centroid within radius_km?
        has_nearby = False
        nearest = float("inf")
        n50 = n100 = n250 = 0

        for cell_data in cells.values():
            clat, clon = cell_data["lat"], cell_data["lon"]
            phi1, phi2 = math.radians(lat), math.radians(clat)
            dphi = math.radians(clat - lat)
            dl   = math.radians(clon - lon)
            a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dl/2)**2
            d = 2 * 6371.0 * math.asin(math.sqrt(a))

            w = cell_data.get("n_records", 1)
            if d < nearest:
                nearest = d
            if d <= 50:
                n50  += w
            if d <= 100:
                n100 += w
            if d <= 250:
                n250 += w
            if d <= radius_km:
                has_nearby = True

        if has_nearby or nearest <= radius_km * 1.5:
            entry = {k: v for k, v in rec.items() if k != "occurrence_cells"}
            entry["nearest_distance_km"] = round(nearest, 1)
            entry["n50"]  = n50
            entry["n100"] = n100
            entry["n250"] = n250
            results.append(entry)

    return results
