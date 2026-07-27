"""
list_validator.py — eVOV
Validates a user-supplied species list, evaluating the ecological
plausibility of detecting each species via eDNA near the query location.

Metrics computed per species:
  1. nearest_distance_km   — closest GBIF record to query point
  2. n50 / n100 / n250     — multi-scale occurrence density
  3. recency_score         — fraction of records from last 10 years
  4. spatial_spread_deg    — std dev of occurrence coords
  5. geographic_compat     — biogeographic range check
  6. ecological scores     — aquatic_score, drinking_score, body_mass from DB

Probability label thresholds (based on nearest distance, density, recency):
  Very likely   — ≤50 km AND density well-supported
  Likely        — ≤150 km, reasonable density
  Possible      — ≤400 km
  Unlikely      — ≤1000 km
  Very unlikely — >1000 km or geographic incompatibility
"""
from __future__ import annotations
import math, time, logging
from datetime import datetime
import requests

from app.geo_utils   import haversine_distance
from app.geo_filter  import detect_regions, is_compatible
from app.scorer      import _density_score, IUCN_MULT

logger = logging.getLogger(__name__)
GBIF_BASE = "https://api.gbif.org/v1"
CURRENT_YEAR = datetime.utcnow().year
RECENCY_WINDOW = 10


# ── Probability from combined metrics ────────────────────────────────────────

def _prob_label_and_score(nearest_km, n50, n100, n250, recency, geo_ok):
    """
    Assign a probability label and numeric score (0-1).
    Combines distance, density, recency, and geographic compatibility.
    """
    # Geographic incompatibility overrides everything
    if not geo_ok:
        return "Unlikely (outside range)", 0.10

    # No data at all
    if nearest_km is None:
        return "No GBIF data", 0.25

    # ── Distance component (0-1)
    if nearest_km <= 50:
        dist_comp = 1.0
    elif nearest_km <= 150:
        dist_comp = 0.75 - (nearest_km - 50) / 400
    elif nearest_km <= 400:
        dist_comp = 0.50 - (nearest_km - 150) / 1000
    elif nearest_km <= 1000:
        dist_comp = 0.25 - (nearest_km - 400) / 4000
    else:
        dist_comp = 0.05

    # ── Density component (0-1)
    density_raw = _density_score({"n50": n50, "n100": n100, "n250": n250})
    density_comp = density_raw / 5.0

    # ── Recency component (0-1)
    recency_comp = recency if recency is not None else 0.3

    # ── Combined score
    score = (dist_comp * 0.55) + (density_comp * 0.30) + (recency_comp * 0.15)
    score = max(0.02, min(score, 1.0))

    # ── Label from distance (primary axis for interpretability)
    if nearest_km <= 50:
        label = "Very likely"
    elif nearest_km <= 150:
        label = "Likely"
    elif nearest_km <= 400:
        label = "Possible"
    elif nearest_km <= 1000:
        label = "Unlikely"
    else:
        label = "Very unlikely"

    return label, round(score, 3)


# ── GBIF fetch ────────────────────────────────────────────────────────────────

def _fetch_multi_scale(species_name: str, lat: float, lon: float,
                       outer_km: float = 1500) -> dict:
    """
    Fetch occurrences within outer_km, compute all band counts and recency.
    """
    dlat = outer_km / 111.0
    dlon = outer_km / (111.0 * max(math.cos(math.radians(lat)), 0.01))
    params = {
        "scientificName": species_name,
        "decimalLatitude":  f"{lat-dlat:.4f},{lat+dlat:.4f}",
        "decimalLongitude": f"{lon-dlon:.4f},{lon+dlon:.4f}",
        "hasCoordinate": "true", "hasGeospatialIssue": "false",
        "occurrenceStatus": "PRESENT", "limit": 300,
    }
    try:
        r = requests.get(f"{GBIF_BASE}/occurrence/search", params=params,
                         timeout=20, headers={"User-Agent": "eVOV/1.0"})
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        logger.warning("GBIF error for %s: %s", species_name, e)
        return {"error": str(e), "n50": 0, "n100": 0, "n250": 0,
                "nearest_distance_km": None, "recency_score": 0.3,
                "spatial_spread_deg": 0.0, "occurrence_count_nearby": 0}

    results = data.get("results", [])
    total   = data.get("count", len(results))

    n50 = n100 = n250 = 0
    nearest = float("inf")
    recent  = 0
    lats, lons = [], []

    for rec in results:
        rlat = rec.get("decimalLatitude")
        rlon = rec.get("decimalLongitude")
        if rlat is None or rlon is None:
            continue
        d = haversine_distance(lat, lon, rlat, rlon)
        if d < nearest:
            nearest = d
        if d <= 50:  n50  += 1
        if d <= 100: n100 += 1
        if d <= 250: n250 += 1
        lats.append(rlat); lons.append(rlon)
        yr = rec.get("year")
        if yr and int(yr) >= CURRENT_YEAR - RECENCY_WINDOW:
            recent += 1

    # Spatial spread
    spread = 0.0
    if len(lats) >= 2:
        ml = sum(lats)/len(lats); mn = sum(lons)/len(lons)
        vl = sum((x-ml)**2 for x in lats)/len(lats)
        vn = sum((x-mn)**2 for x in lons)/len(lons)
        spread = round((vl + vn)**0.5, 3)

    recency = round(recent / max(len(lats), 1), 3) if lats else 0.3

    return {
        "n50":   n50, "n100": n100, "n250": n250,
        "nearest_distance_km":  round(nearest, 1) if nearest < float("inf") else None,
        "recency_score":        recency,
        "spatial_spread_deg":   spread,
        "occurrence_count_nearby": total,
    }


# ── IUCN API fetch (optional) ─────────────────────────────────────────────────

def _fetch_iucn_status(species_name: str, api_token: str = None) -> str | None:
    """
    Try to fetch IUCN Red List status via public API.
    Returns IUCN category string or None if unavailable.
    """
    if not api_token:
        return None
    try:
        r = requests.get(
            f"https://apiv3.iucnredlist.org/api/v3/species/{species_name}",
            params={"token": api_token},
            timeout=10,
            headers={"User-Agent": "eVOV/1.0"},
        )
        if r.status_code == 200:
            data = r.json()
            results = data.get("result", [])
            if results:
                return results[0].get("category", None)
    except Exception:
        pass
    return None


# ── Main validator ────────────────────────────────────────────────────────────

def validate_list(species_names: list, lat: float, lon: float,
                  db: dict, iucn_token: str = None,
                  quiet: bool = False) -> list:
    """
    Evaluate ecological plausibility for each species in the list.
    """
    query_regions = detect_regions(lat, lon)
    results = []

    for i, sp in enumerate(species_names):
        sp = sp.strip()
        if not sp or " " not in sp:
            continue
        if not quiet:
            logger.info("Validating %d/%d: %s", i + 1, len(species_names), sp)

        eco    = db.get(sp, {})
        in_db  = bool(eco)
        region = eco.get("americas_region", "Americas")
        geo_ok = is_compatible(sp, region, query_regions)

        # GBIF multi-scale fetch
        gbif = _fetch_multi_scale(sp, lat, lon)
        time.sleep(0.3)

        # IUCN status (from DB first, then API if token provided)
        iucn_status = eco.get("iucn_status", "NE")
        if iucn_token and iucn_status in ("NE", ""):
            fetched = _fetch_iucn_status(sp, iucn_token)
            if fetched:
                iucn_status = fetched

        nearest  = gbif.get("nearest_distance_km")
        n50      = gbif.get("n50",  0)
        n100     = gbif.get("n100", 0)
        n250     = gbif.get("n250", 0)
        recency  = gbif.get("recency_score", 0.3)
        spread   = gbif.get("spatial_spread_deg", 0.0)

        label, score = _prob_label_and_score(nearest, n50, n100, n250, recency, geo_ok)

        # IUCN correction: boost score for poorly-surveyed threatened species
        iucn_mult = IUCN_MULT.get(iucn_status, 1.0)
        if iucn_mult > 1.0 and nearest is not None:
            score = min(score * iucn_mult, 1.0)

        notes = []
        if nearest is not None:
            notes.append(f"Nearest GBIF record: {nearest:.0f} km")
            if n50:  notes.append(f"{n50} records within 50 km")
            elif n100: notes.append(f"{n100} records within 100 km")
            elif n250: notes.append(f"{n250} records within 250 km")
        else:
            notes.append("No GBIF records found within 1,500 km")
        if recency < 0.2 and nearest is not None:
            notes.append("Few recent records (< 10 years)")
        if not geo_ok:
            notes.append("Outside expected biogeographic range for this region")
        if not in_db:
            notes.append("Not in eVOV ecology database")

        results.append({
            "species":                  sp,
            "common_name_pt":           eco.get("common_name_pt", ""),
            "common_name_en":           eco.get("common_name_en", ""),
            "group":                    eco.get("group", ""),
            "order":                    eco.get("order", ""),
            "family":                   eco.get("family", ""),
            "in_evov_db":               in_db,
            "geographically_compatible":geo_ok,
            "nearest_distance_km":      nearest,
            "n50":                      n50,
            "n100":                     n100,
            "n250":                     n250,
            "recency_score":            recency,
            "spatial_spread_deg":       spread,
            "occurrence_count_nearby":  gbif.get("occurrence_count_nearby", 0),
            "probability_label":        label,
            "plausibility_score":       round(score, 3),
            "iucn_status":              iucn_status,
            "americas_region":          region,
            "aquatic_score":            eco.get("aquatic_score", "—"),
            "drinking_score":           eco.get("drinking_score", "—"),
            "body_mass_kg":             eco.get("body_mass_kg", "—"),
            "notes":                    "; ".join(notes),
        })
        time.sleep(0.1)

    results.sort(key=lambda x: x["plausibility_score"], reverse=True)
    return results


def parse_list(text: str) -> list:
    species = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            species.append(f"{parts[0]} {parts[1]}")
    return list(dict.fromkeys(species))
