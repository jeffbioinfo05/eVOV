"""
gbif_client.py — eVOV
GBIF REST API client.
Fetches multi-scale occurrence densities (50 / 100 / 250 km bands),
recency data, and spatial spread for each species.
"""
from __future__ import annotations
import math, time, logging
from collections import defaultdict
from datetime import datetime
import requests

logger = logging.getLogger(__name__)
GBIF_BASE = "https://api.gbif.org/v1"

VERTEBRATE_CLASS_KEYS = {
    "Mammals":    359,   # Mammalia
    "Birds":      212,   # Aves
    "Reptiles":   358,   # Reptilia
    "Amphibians": 131,   # Amphibia
    "Fish":       204,   # Actinopterygii (covers most freshwater fish)
}

AMERICAS_BBOX = dict(min_lat=-56.0, max_lat=83.0, min_lon=-168.0, max_lon=-34.0)
CURRENT_YEAR  = datetime.utcnow().year
RECENCY_WINDOW = 10  # years


def _bbox(lat: float, lon: float, radius_km: float) -> dict:
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * max(math.cos(math.radians(lat)), 0.01))
    return {
        "min_lat": max(lat - dlat, AMERICAS_BBOX["min_lat"]),
        "max_lat": min(lat + dlat, AMERICAS_BBOX["max_lat"]),
        "min_lon": max(lon - dlon, AMERICAS_BBOX["min_lon"]),
        "max_lon": min(lon + dlon, AMERICAS_BBOX["max_lon"]),
    }


def _haversine(lat1, lon1, lat2, lon2) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl   = math.radians(lon2 - lon1)
    a    = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(a))


def fetch_occurrences(lat: float, lon: float, radius_km: float = 250,
                      groups: list = None, max_records: int = 5000,
                      quiet: bool = False) -> list:
    """
    Fetch occurrence records within radius_km.
    Uses the largest bbox (radius_km) to get all records,
    then distance-filtering is done client-side per band.
    """
    if groups is None:
        groups = list(VERTEBRATE_CLASS_KEYS.keys())

    # Use 250 km as outer fetch radius; actual radius passed by user may differ
    fetch_radius = max(radius_km, 250)
    bb = _bbox(lat, lon, fetch_radius)
    session = requests.Session()
    session.headers["User-Agent"] = "eVOV/1.0"
    all_results = []

    for grp in groups:
        class_key = VERTEBRATE_CLASS_KEYS.get(grp)
        if not class_key:
            continue
        offset = 0
        grp_count = 0
        per_grp_max = max_records // len(groups)
        while grp_count < per_grp_max:
            params = {
                "classKey": class_key,
                "decimalLatitude":  f"{bb['min_lat']},{bb['max_lat']}",
                "decimalLongitude": f"{bb['min_lon']},{bb['max_lon']}",
                "hasCoordinate": "true",
                "hasGeospatialIssue": "false",
                "occurrenceStatus": "PRESENT",
                "limit": 300, "offset": offset,
            }
            try:
                r = session.get(f"{GBIF_BASE}/occurrence/search",
                                params=params, timeout=30)
                r.raise_for_status()
                data = r.json()
            except Exception as e:
                if not quiet:
                    logger.warning("GBIF error (%s): %s", grp, e)
                break
            results = data.get("results", [])
            all_results.extend(results)
            grp_count += len(results)
            if data.get("endOfRecords", True) or not results:
                break
            offset += 300
            time.sleep(0.2)

    return all_results


def aggregate_by_species(occurrences: list, center_lat: float,
                         center_lon: float, user_radius_km: float = 100) -> dict:
    """
    Aggregate records by species, computing multi-scale density metrics.

    Returns dict keyed by binomial name, each value containing:
        n50, n100, n250          — counts per radius band
        occurrence_count         — total within user_radius_km
        nearest_distance_km      — distance to closest record
        recency_score            — fraction of records from last 10 years
        spatial_spread_deg       — std dev of coords (proxy for distribution spread)
        years                    — sorted list of unique years
        gbif_taxon_key, family, order, class, vernacular_name
    """
    agg: dict[str, dict] = {}

    for occ in occurrences:
        sp = occ.get("species") or occ.get("acceptedScientificName") or ""
        if not sp or " " not in sp:
            continue
        parts = sp.strip().split()
        if len(parts) < 2:
            continue
        binomial = f"{parts[0]} {parts[1]}"

        rlat = occ.get("decimalLatitude")
        rlon = occ.get("decimalLongitude")
        if rlat is None or rlon is None:
            continue

        dist = _haversine(center_lat, center_lon, rlat, rlon)

        if binomial not in agg:
            agg[binomial] = {
                "species":            binomial,
                "gbif_taxon_key":     occ.get("speciesKey") or occ.get("taxonKey"),
                "order":              occ.get("order", ""),
                "family":             occ.get("family", ""),
                "class":              occ.get("class", ""),
                "vernacular_name":    occ.get("vernacularName", ""),
                "n50":  0, "n100": 0, "n250": 0,
                "occurrence_count":   0,
                "nearest_distance_km": dist,
                "lats": [], "lons": [],
                "years": set(),
                "recent_count": 0,
            }

        rec = agg[binomial]

        # Update nearest distance
        if dist < rec["nearest_distance_km"]:
            rec["nearest_distance_km"] = dist

        # Multi-scale density
        if dist <= 50:
            rec["n50"]  += 1
        if dist <= 100:
            rec["n100"] += 1
        if dist <= 250:
            rec["n250"] += 1

        # Total within user_radius (used for display)
        if dist <= user_radius_km:
            rec["occurrence_count"] += 1

        # Spatial spread data
        rec["lats"].append(rlat)
        rec["lons"].append(rlon)

        # Recency
        year = occ.get("year")
        if year:
            yr = int(year)
            rec["years"].add(yr)
            if yr >= CURRENT_YEAR - RECENCY_WINDOW:
                rec["recent_count"] += 1

    # Post-process: compute derived metrics
    for rec in agg.values():
        # Spatial spread (std dev of coords in degrees)
        if len(rec["lats"]) >= 2:
            mean_lat = sum(rec["lats"]) / len(rec["lats"])
            mean_lon = sum(rec["lons"]) / len(rec["lons"])
            var_lat  = sum((x - mean_lat)**2 for x in rec["lats"]) / len(rec["lats"])
            var_lon  = sum((x - mean_lon)**2 for x in rec["lons"]) / len(rec["lons"])
            rec["spatial_spread_deg"] = round((var_lat + var_lon)**0.5, 3)
        else:
            rec["spatial_spread_deg"] = 0.0

        # Recency score (0-1): fraction of all records that are recent
        total_with_year = len(rec["years"])
        rec["recency_score"] = round(
            rec["recent_count"] / max(len(rec["lats"]), 1), 3
        )

        rec["nearest_distance_km"] = round(rec["nearest_distance_km"], 1)
        rec["years"] = sorted(rec["years"])
        del rec["lats"], rec["lons"], rec["recent_count"]

    return agg
