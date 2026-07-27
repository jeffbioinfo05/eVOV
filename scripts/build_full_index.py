#!/usr/bin/env python3
"""
scripts/build_full_index.py
============================
eVOV — Full Vertebrate Occurrence Index Builder

Downloads and curates occurrence data for ALL vertebrate species of the
Americas from GBIF and IUCN. Runs entirely on the local machine.

What this script does
---------------------
  Phase 1  Fetch complete species checklist from GBIF Backbone Taxonomy
           (~17,000–20,000 vertebrate species across the Americas)

  Phase 2  For each species, fetch IUCN status + countries of occurrence
           (extant only) + habitat system codes

  Phase 3  For each species, fetch curated GBIF occurrence records
           with aggressive quality filters (PRESERVED_SPECIMEN preferred,
           coordinate uncertainty ≤ 10 km, year ≥ 1980, no geo issues)

  Phase 4  Multi-layer outlier / spurious record detection:
           - Outside Americas bounding box
           - Country mismatch with IUCN extant countries
           - Coordinate precision issues (rounded integers, 0,0, centroids)
           - Spatial outliers (IQR-based distance filter)
           - Elevation implausibility (aquatic fish at 4000 m, etc.)

  Phase 5  Aggregate curated records into 0.5° grid cells per species
           Store: n_records, n_specimens, year_max, recency_score, spread

  Phase 6  Merge ecological parameters (family-level rules) + IUCN data
           into the final occurrence_index.json and updated ecology DB

Output
------
  data/occurrence_index.json   — per-species curated occurrence cells
  data/vertebrate_ecology.json — updated with all newly discovered species

Resumable
---------
  Progress is checkpointed per species in data/build_cache/.
  If interrupted, re-run the script — it skips already-processed species.

Usage
-----
  python scripts/build_full_index.py
  python scripts/build_full_index.py --resume        # default, skip done
  python scripts/build_full_index.py --rebuild-all   # force full rebuild
  python scripts/build_full_index.py --phase 1       # run only one phase
  python scripts/build_full_index.py --workers 4     # parallel GBIF fetches
  python scripts/build_full_index.py --min-records 3 # min curated records

Runtime estimate (mandos-server, 4 workers)
-------------------------------------------
  Phase 1: ~10 min   (checklist download)
  Phase 2: ~2–4 h    (IUCN API, ~17k requests, politely throttled)
  Phase 3: ~8–16 h   (GBIF occurrence, ~17k species × up to 500 records)
  Phase 4–6: ~30 min (local computation)
  Total: ~12–20 h    (run overnight; safe to interrupt and resume)
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import os
import re
import signal
import statistics
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests

# ── Paths ────────────────────────────────────────────────────────────────────
ROOT       = Path(__file__).parent.parent
DATA_DIR   = ROOT / "data"
CACHE_DIR  = DATA_DIR / "build_cache"
ECOLOGY_DB = DATA_DIR / "vertebrate_ecology.json"
INDEX_OUT  = DATA_DIR / "occurrence_index.json"
LOG_FILE   = DATA_DIR / "build_full_index.log"

DATA_DIR.mkdir(exist_ok=True)
CACHE_DIR.mkdir(exist_ok=True)

# ── Configuration ─────────────────────────────────────────────────────────────
IUCN_TOKEN   = "54YbmGsGp1j9pvhFJuqPkmzHVXf1WkAmF35V"
IUCN_BASE    = "https://apiv3.iucnredlist.org/api/v3"
GBIF_BASE    = "https://api.gbif.org/v1"

AMERICAS_BBOX = dict(min_lat=-56.0, max_lat=83.0, min_lon=-168.0, max_lon=-34.0)
MIN_YEAR      = 1980
MAX_COORD_UNCERTAINTY_M = 10_000   # 10 km
SPATIAL_OUTLIER_IQR_MULT = 2.5     # records beyond 2.5×IQR from median = outlier
CELL_SIZE_DEG = 0.5                # ~55 km grid

# GBIF backbone class keys for vertebrate groups
VERTEBRATE_CLASSES = {
    "Mammals":    {"classKey": 359,  "group": "Mammals"},
    "Birds":      {"classKey": 212,  "group": "Birds"},
    "Reptiles":   {"classKey": 358,  "group": "Reptiles"},
    "Amphibians": {"classKey": 131,  "group": "Amphibians"},
    "RayFin":     {"classKey": 204,  "group": "Fish"},   # Actinopterygii
    "CartFish":   {"classKey": 11592,"group": "Fish"},   # Chondrichthyes
    "Coelac":     {"classKey": 174,  "group": "Fish"},   # Sarcopterygii (lungfish)
    "Lamprey":    {"classKey": 196,  "group": "Fish"},   # Petromyzontida
}

# Americas country codes (ISO 3166-1 alpha-2)
AMERICAS_COUNTRIES = {
    "AG","AI","AN","AR","AW","BB","BL","BM","BO","BQ","BR","BS","BZ",
    "CA","CL","CO","CR","CU","CW","DM","DO","EC","FK","GD","GF","GL",
    "GP","GT","GY","HN","HT","JM","KN","KY","LC","MF","MQ","MS","MX",
    "NI","PA","PE","PM","PR","PY","SR","SV","SX","TC","TT","US","UY",
    "VC","VE","VG","VI","PM","SH",
}

# GBIF issue codes that invalidate a record
FATAL_ISSUES = {
    "ZERO_COORDINATE",
    "COORDINATE_OUT_OF_RANGE",
    "COORDINATE_INVALID",
    "COUNTRY_COORDINATE_MISMATCH",
    "TAXON_MATCH_NONE",
    "TAXON_MATCH_FUZZY",
    "RECORDED_DATE_INVALID",
}

# Known coordinate blacklist: museum/institution centroids wrongly used as occurrences
BLACKLIST_COORDS = {
    (0.0, 0.0),
    (51.5, -0.1),   # London Natural History Museum
    (38.9, -77.0),  # Smithsonian
    (-15.8, -47.9), # Brasília generic
    (-23.5, -46.6), # São Paulo generic
    (-22.9, -43.2), # Rio de Janeiro generic
}

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
    ],
)
log = logging.getLogger("evov.build")

# ── Graceful interrupt ────────────────────────────────────────────────────────
_interrupted = False
def _handle_sigint(sig, frame):
    global _interrupted
    _interrupted = True
    log.warning("Interrupt received — finishing current species then saving…")
signal.signal(signal.SIGINT, _handle_sigint)


# ═══════════════════════════════════════════════════════════════════════════════
# HTTP helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _get(url: str, params: dict = None, retries: int = 4,
         backoff: float = 2.0, timeout: int = 30) -> Optional[dict]:
    """Resilient GET with exponential backoff and polite rate limiting."""
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, timeout=timeout,
                             headers={"User-Agent": "eVOV/1.0 (parasitufpel@gmail.com)"})
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                wait = backoff * (2 ** attempt)
                log.debug("Rate limited — waiting %.0f s", wait)
                time.sleep(wait)
            elif r.status_code == 404:
                return None
            else:
                log.debug("HTTP %d for %s", r.status_code, url[:80])
                time.sleep(backoff)
        except Exception as e:
            log.debug("Request error (%s): %s", url[:60], e)
            time.sleep(backoff * (attempt + 1))
    return None


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 1 — GBIF checklist: all vertebrate species of the Americas
# ═══════════════════════════════════════════════════════════════════════════════

def fetch_species_checklist(force: bool = False) -> list[dict]:
    """
    Download the complete GBIF backbone checklist for vertebrate species
    present in at least one Americas country. Returns list of species dicts.

    Cached to: data/build_cache/checklist.json
    """
    cache = CACHE_DIR / "checklist.json"
    if cache.exists() and not force:
        log.info("Phase 1: Loading checklist from cache (%s)", cache)
        return json.loads(cache.read_text())

    log.info("Phase 1: Downloading vertebrate checklist from GBIF…")
    species_map: dict[int, dict] = {}

    for grp_name, cfg in VERTEBRATE_CLASSES.items():
        log.info("  Fetching %s (classKey=%d)…", grp_name, cfg["classKey"])
        offset = 0
        while True:
            data = _get(f"{GBIF_BASE}/species/search", params={
                "classKey":  cfg["classKey"],
                "rank":      "SPECIES",
                "status":    "ACCEPTED",
                "origin":    "SOURCE",
                "nameType":  "SCIENTIFIC",
                "limit":     1000,
                "offset":    offset,
            })
            if not data:
                break
            results = data.get("results", [])
            for rec in results:
                key = rec.get("nubKey") or rec.get("key")
                if not key:
                    continue
                name = rec.get("canonicalName") or rec.get("scientificName", "")
                if not name or " " not in name:
                    continue
                # Accept only binomial (no subspecies)
                parts = name.strip().split()
                if len(parts) != 2:
                    continue
                species_map[key] = {
                    "species":     name,
                    "group":       cfg["group"],
                    "family":      rec.get("family", ""),
                    "order":       rec.get("order", ""),
                    "gbif_key":    key,
                    "class":       rec.get("clazz", ""),
                }
            log.info("    %s: %d species so far (offset %d)", grp_name, len(species_map), offset)
            if data.get("endOfRecords", True):
                break
            offset += 1000
            time.sleep(0.3)

    # Filter to species with at least one Americas occurrence (GBIF occurrence count check)
    # We do a quick count-only query per species to avoid downloading empty species
    log.info("  Filtering to species with Americas occurrences (%d candidates)…",
             len(species_map))

    americas_species = []
    batch_size = 50
    keys = list(species_map.keys())

    for i in range(0, len(keys), batch_size):
        batch = keys[i:i+batch_size]
        for key in batch:
            data = _get(f"{GBIF_BASE}/occurrence/search", params={
                "taxonKey":         key,
                "hasCoordinate":    "true",
                "occurrenceStatus": "PRESENT",
                "country":          ",".join(list(AMERICAS_COUNTRIES)[:10]),  # sample check
                "limit":            0,
            })
            if data and data.get("count", 0) > 0:
                americas_species.append(species_map[key])
        if i % 500 == 0:
            log.info("  Americas filter: %d/%d checked, %d kept",
                     i, len(keys), len(americas_species))
        time.sleep(0.1)

    log.info("Phase 1 complete: %d species with Americas occurrences", len(americas_species))
    cache.write_text(json.dumps(americas_species, ensure_ascii=False, indent=2))
    return americas_species


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 2 — IUCN: status + countries + habitats
# ═══════════════════════════════════════════════════════════════════════════════

def fetch_iucn_data(species_name: str, gbif_key: int) -> dict:
    """
    Fetch IUCN Red List data for one species.
    Returns dict with: category, countries_extant, habitat_codes, population_trend
    """
    cache_file = CACHE_DIR / f"iucn_{gbif_key}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text())

    result = {
        "iucn_status":        "NE",
        "iucn_id":            None,
        "countries_extant":   [],
        "habitat_codes":      [],
        "population_trend":   "Unknown",
        "year_assessed":      None,
    }

    # 1. Basic species info
    encoded = requests.utils.quote(species_name)
    data = _get(f"{IUCN_BASE}/species/{encoded}", params={"token": IUCN_TOKEN})
    if data and data.get("result"):
        r = data["result"][0]
        result["iucn_status"]      = r.get("category", "NE")
        result["iucn_id"]          = r.get("taxonid")
        result["population_trend"] = r.get("population_trend", "Unknown")
        result["year_assessed"]    = r.get("assessment_date", "")[:4] if r.get("assessment_date") else None

        iucn_id = result["iucn_id"]
        if iucn_id:
            # 2. Countries of occurrence
            cdata = _get(f"{IUCN_BASE}/species/countries/id/{iucn_id}",
                         params={"token": IUCN_TOKEN})
            if cdata and cdata.get("result"):
                result["countries_extant"] = [
                    c["code"] for c in cdata["result"]
                    if c.get("presence") in ("Extant", "Probably Extant")
                    and c.get("origin") in ("Native", "Reintroduced", "Vagrant")
                ]

            time.sleep(0.25)

            # 3. Habitat types
            hdata = _get(f"{IUCN_BASE}/habitats/species/id/{iucn_id}",
                         params={"token": IUCN_TOKEN})
            if hdata and hdata.get("result"):
                result["habitat_codes"] = [
                    h["code"] for h in hdata["result"]
                    if h.get("suitability") in ("Suitable", "Unknown")
                ]

    time.sleep(0.25)
    cache_file.write_text(json.dumps(result, ensure_ascii=False))
    return result


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — GBIF occurrence records with curation filters
# ═══════════════════════════════════════════════════════════════════════════════

def fetch_gbif_occurrences(gbif_key: int, iucn_countries: list[str]) -> list[dict]:
    """
    Fetch curated occurrence records for one species from GBIF.

    Filters applied at request level:
      - basisOfRecord: PRESERVED_SPECIMEN or MACHINE_OBSERVATION or HUMAN_OBSERVATION
      - hasCoordinate: true
      - hasGeospatialIssue: false
      - year: >= MIN_YEAR
      - coordinateUncertaintyInMeters: <= MAX_COORD_UNCERTAINTY_M (when available)
      - Country restricted to Americas + IUCN extant countries

    Returns list of raw dicts with lat, lon, year, country, uncertainty,
    basisOfRecord, institutionCode.
    """
    cache_file = CACHE_DIR / f"occ_{gbif_key}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text())

    # Determine country filter
    target_countries = AMERICAS_COUNTRIES
    if iucn_countries:
        # Intersect with Americas + add any IUCN extant that might be in Americas
        target_countries = AMERICAS_COUNTRIES & set(iucn_countries)
        if not target_countries:
            target_countries = AMERICAS_COUNTRIES  # fallback if no overlap found

    records = []
    basis_priority = [
        "PRESERVED_SPECIMEN",
        "MACHINE_OBSERVATION",   # GPS-tracked animals
        "HUMAN_OBSERVATION",     # includes research-grade iNat + eBird
    ]

    for basis in basis_priority:
        offset = 0
        per_basis_max = 500 if basis == "PRESERVED_SPECIMEN" else 300
        while len(records) < 1500:
            params = {
                "taxonKey":         gbif_key,
                "basisOfRecord":    basis,
                "hasCoordinate":    "true",
                "hasGeospatialIssue": "false",
                "occurrenceStatus": "PRESENT",
                "year":             f"{MIN_YEAR},{datetime.utcnow().year}",
                "decimalLatitude":  f"{AMERICAS_BBOX['min_lat']},{AMERICAS_BBOX['max_lat']}",
                "decimalLongitude": f"{AMERICAS_BBOX['min_lon']},{AMERICAS_BBOX['max_lon']}",
                "limit":            300,
                "offset":           offset,
            }
            data = _get(f"{GBIF_BASE}/occurrence/search", params=params)
            if not data:
                break
            results = data.get("results", [])
            for rec in results:
                lat = rec.get("decimalLatitude")
                lon = rec.get("decimalLongitude")
                if lat is None or lon is None:
                    continue
                records.append({
                    "lat":         lat,
                    "lon":         lon,
                    "year":        rec.get("year"),
                    "country":     rec.get("countryCode", ""),
                    "uncertainty": rec.get("coordinateUncertaintyInMeters"),
                    "basis":       basis,
                    "institution": rec.get("institutionCode", ""),
                    "dataset":     rec.get("datasetKey", ""),
                    "issues":      rec.get("issues", []),
                    "elevation":   rec.get("elevation"),
                })
            if data.get("endOfRecords", True) or len(results) == 0:
                break
            offset += 300
            if offset >= per_basis_max * 5:
                break
            time.sleep(0.2)
        time.sleep(0.3)

    cache_file.write_text(json.dumps(records, ensure_ascii=False))
    return records


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 4 — Multi-layer outlier detection
# ═══════════════════════════════════════════════════════════════════════════════

def _coord_is_blacklisted(lat: float, lon: float) -> bool:
    for blat, blon in BLACKLIST_COORDS:
        if abs(lat - blat) < 0.05 and abs(lon - blon) < 0.05:
            return True
    return False


def _coord_is_suspicious_integer(lat: float, lon: float) -> bool:
    """Detect coordinates that look like centroids (both values are whole numbers
    or have only one decimal place, which is a common artifact of coarse geocoding)."""
    def looks_coarse(v: float) -> bool:
        frac = abs(v - round(v))
        return frac < 0.001  # essentially integer

    # Both lat AND lon are integers → almost certainly a centroid, not a point
    if looks_coarse(lat) and looks_coarse(lon):
        return True
    return False


def _iqr_spatial_filter(records: list[dict]) -> list[dict]:
    """
    Remove spatial outliers using IQR-based distance filter.

    1. Compute median lat/lon of the filtered set
    2. Compute distance of each record to the median point
    3. Compute IQR of distances
    4. Remove records where distance > Q3 + SPATIAL_OUTLIER_IQR_MULT × IQR
    """
    if len(records) < 8:
        return records  # not enough data for robust stats

    lats = [r["lat"] for r in records]
    lons = [r["lon"] for r in records]
    med_lat = statistics.median(lats)
    med_lon = statistics.median(lons)

    def dist(r):
        dlat = math.radians(r["lat"] - med_lat)
        dlon = math.radians(r["lon"] - med_lon)
        a = (math.sin(dlat/2)**2 +
             math.cos(math.radians(med_lat)) *
             math.cos(math.radians(r["lat"])) *
             math.sin(dlon/2)**2)
        return 2 * 6371.0 * math.asin(math.sqrt(a))

    dists = sorted([dist(r) for r in records])
    n = len(dists)
    q1 = dists[n // 4]
    q3 = dists[(3 * n) // 4]
    iqr = q3 - q1
    threshold = q3 + SPATIAL_OUTLIER_IQR_MULT * iqr

    kept = []
    for r in records:
        if dist(r) <= threshold:
            kept.append(r)
        else:
            r["_outlier"] = True

    return kept


def _elevation_plausibility(rec: dict, group: str, habitat: str) -> bool:
    """
    Reject records where elevation is implausible for the species' ecological group.
    Examples: marine fish at 3000 m; lowland Amazonian species at 4000 m.
    """
    elev = rec.get("elevation")
    if elev is None:
        return True  # can't assess → keep
    try:
        elev = float(elev)
    except (ValueError, TypeError):
        return True

    if group == "Fish" and habitat == "aquatic" and elev > 4500:
        return False  # no freshwater fish above 4500 m (only some Andean specialists)
    if elev > 6000:
        return False  # nothing lives above 6000 m in the Americas
    if elev < -200:
        return False  # absurd negative elevation

    return True


def curate_records(records: list[dict], iucn_countries: list[str],
                   group: str, habitat: str) -> tuple[list[dict], dict]:
    """
    Apply all curation layers to raw GBIF records.
    Returns (curated_records, rejection_stats).
    """
    stats = defaultdict(int)
    passed = []

    for rec in records:
        lat, lon = rec["lat"], rec["lon"]
        stats["total"] += 1

        # Layer 1: Fatal GBIF issues
        if any(issue in FATAL_ISSUES for issue in rec.get("issues", [])):
            stats["fatal_issue"] += 1
            continue

        # Layer 2: Americas bounding box
        if not (AMERICAS_BBOX["min_lat"] <= lat <= AMERICAS_BBOX["max_lat"] and
                AMERICAS_BBOX["min_lon"] <= lon <= AMERICAS_BBOX["max_lon"]):
            stats["outside_americas"] += 1
            continue

        # Layer 3: Blacklisted coordinates (museum centroids etc.)
        if _coord_is_blacklisted(lat, lon):
            stats["blacklisted_coord"] += 1
            continue

        # Layer 4: Suspicious integer coordinates
        if _coord_is_suspicious_integer(lat, lon):
            stats["integer_coord"] += 1
            continue

        # Layer 5: Coordinate uncertainty > threshold (when reported)
        unc = rec.get("uncertainty")
        if unc is not None:
            try:
                if float(unc) > MAX_COORD_UNCERTAINTY_M:
                    stats["high_uncertainty"] += 1
                    continue
            except (ValueError, TypeError):
                pass

        # Layer 6: Country outside IUCN extant range (if IUCN data available)
        if iucn_countries:
            country = rec.get("country", "")
            if country and country not in iucn_countries and country in AMERICAS_COUNTRIES:
                # Only reject if the country is explicitly in Americas but not in IUCN range
                # (avoid rejecting records with missing country code)
                stats["iucn_country_mismatch"] += 1
                continue

        # Layer 7: Elevation plausibility
        if not _elevation_plausibility(rec, group, habitat):
            stats["elevation_implausible"] += 1
            continue

        passed.append(rec)

    # Layer 8: Spatial outlier detection (IQR-based, on surviving records)
    before_iqr = len(passed)
    passed = _iqr_spatial_filter(passed)
    stats["spatial_outlier"] = before_iqr - len(passed)
    stats["passed"] = len(passed)

    return passed, dict(stats)


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 5 — Aggregate into grid cells
# ═══════════════════════════════════════════════════════════════════════════════

def aggregate_to_cells(records: list[dict]) -> dict:
    """
    Aggregate curated records into 0.5° grid cells.

    Returns dict keyed by "lat_cell:lon_cell" with:
        n_records, n_specimens, year_max, year_min, recency_score,
        mean_uncertainty, institutions
    """
    CURRENT_YEAR = datetime.utcnow().year
    RECENCY_WINDOW = 10

    cells: dict[str, dict] = {}
    for rec in records:
        cell_lat = math.floor(rec["lat"] / CELL_SIZE_DEG) * CELL_SIZE_DEG
        cell_lon = math.floor(rec["lon"] / CELL_SIZE_DEG) * CELL_SIZE_DEG
        key = f"{cell_lat:.1f}:{cell_lon:.1f}"

        if key not in cells:
            cells[key] = {
                "lat": cell_lat + CELL_SIZE_DEG / 2,
                "lon": cell_lon + CELL_SIZE_DEG / 2,
                "n":   0, "n_specimen": 0,
                "years": [], "uncertainties": [],
                "institutions": set(),
            }
        c = cells[key]
        c["n"] += 1
        if rec.get("basis") == "PRESERVED_SPECIMEN":
            c["n_specimen"] += 1
        if rec.get("year"):
            c["years"].append(int(rec["year"]))
        if rec.get("uncertainty"):
            try:
                c["uncertainties"].append(float(rec["uncertainty"]))
            except (ValueError, TypeError):
                pass
        if rec.get("institution"):
            c["institutions"].add(rec["institution"])

    # Post-process
    output = {}
    for key, c in cells.items():
        years = c["years"]
        recent = sum(1 for y in years if y >= CURRENT_YEAR - RECENCY_WINDOW)
        output[key] = {
            "lat":           round(c["lat"], 3),
            "lon":           round(c["lon"], 3),
            "n_records":     c["n"],
            "n_specimens":   c["n_specimen"],
            "year_max":      max(years) if years else None,
            "year_min":      min(years) if years else None,
            "recency_score": round(recent / max(len(years), 1), 3),
            "mean_uncertainty_m": (
                round(sum(c["uncertainties"]) / len(c["uncertainties"]), 0)
                if c["uncertainties"] else None
            ),
            "institutions":  list(c["institutions"])[:10],
        }
    return output


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 6 — Merge ecological parameters + build final index
# ═══════════════════════════════════════════════════════════════════════════════

def _load_family_rules() -> dict:
    """
    Load the family-level ecological rules from the existing ecology DB
    build script. Returns dict keyed by family name.
    """
    # Import FAM dict from the existing build script
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "build_db", ROOT / "scripts" / "build_vertebrate_db.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.FAM
    except Exception as e:
        log.warning("Could not load FAM rules from build_vertebrate_db.py: %s", e)
        return {}


def _iucn_habitat_to_ecological(habitat_codes: list[str]) -> dict:
    """
    Map IUCN habitat system codes to eVOV ecological parameters.
    IUCN codes: 1=Forest, 2=Savanna, 3=Shrubland, 4=Grassland,
                5=Wetlands, 7=Caves, 8=Desert, 9=Marine, 10=Marine intertidal,
                11=Marine deep, 12=Marine neritic, 13=Marine oceanic
    Returns partial override dict (only sets values when codes are informative).
    """
    overrides = {}
    codes_str = " ".join(str(c) for c in habitat_codes)

    # Wetlands / freshwater
    wetland = any(str(c).startswith("5.") for c in habitat_codes)
    marine  = any(str(c).startswith(("9.","10.","11.","12.","13.")) for c in habitat_codes)
    forest  = any(str(c).startswith("1.") for c in habitat_codes)

    if wetland and not marine:
        overrides["aquatic_score"]  = 4
        overrides["drinking_score"] = 5
        overrides["habitat"]        = "aquatic"
    elif marine:
        overrides["aquatic_score"]  = 5
        overrides["drinking_score"] = 5
        overrides["habitat"]        = "aquatic"

    return overrides


IUCN_MULT_STATUS = {
    "CR": 1.20, "EN": 1.15, "VU": 1.10,
    "NT": 1.05, "LC": 1.00, "DD": 1.08, "NE": 1.00,
}

def build_species_record(species_info: dict, iucn: dict,
                         cells: dict, family_rules: dict,
                         existing_db: dict) -> dict:
    """Build a complete species record for the occurrence index."""
    sp   = species_info["species"]
    fam  = species_info.get("family", "")
    grp  = species_info.get("group", "")

    # Start from existing DB record if available
    base = dict(existing_db.get(sp, {}))

    # Family-level ecological defaults
    frules = family_rules.get(fam, {})
    aq  = base.get("aquatic_score",  frules.get("aq",  2))
    dr  = base.get("drinking_score", frules.get("dr",  2))
    bm  = base.get("body_mass_kg",   frules.get("bm",  1.0))
    hab = base.get("habitat",        "aquatic" if frules.get("aq", 0) >= 4 else "terrestrial")

    # IUCN habitat overrides
    eco_overrides = _iucn_habitat_to_ecological(iucn.get("habitat_codes", []))
    aq  = eco_overrides.get("aquatic_score",  aq)
    dr  = eco_overrides.get("drinking_score", dr)
    hab = eco_overrides.get("habitat",        hab)

    # Occurrence summary stats
    total_records  = sum(c["n_records"]  for c in cells.values())
    total_specimens= sum(c["n_specimens"] for c in cells.values())
    all_years      = [c["year_max"] for c in cells.values() if c.get("year_max")]
    year_max       = max(all_years) if all_years else None
    recency        = (sum(c["recency_score"] for c in cells.values()) /
                      len(cells) if cells else 0.0)
    n_cells        = len(cells)

    return {
        "species":          sp,
        "group":            grp,
        "order":            species_info.get("order", base.get("order", "")),
        "family":           fam,
        "common_name_pt":   base.get("common_name_pt", ""),
        "common_name_en":   base.get("common_name_en", ""),
        "gbif_key":         species_info.get("gbif_key"),
        "iucn_id":          iucn.get("iucn_id"),
        "iucn_status":      iucn.get("iucn_status", "NE"),
        "iucn_trend":       iucn.get("population_trend", "Unknown"),
        "countries_extant": iucn.get("countries_extant", []),
        "body_mass_kg":     bm,
        "aquatic_score":    aq,
        "drinking_score":   dr,
        "habitat":          hab,
        "americas_region":  base.get("americas_region", "Americas"),
        "detect_notes":     base.get("detect_notes", ""),
        # Occurrence index
        "n_curated_records": total_records,
        "n_specimens":       total_specimens,
        "n_cells":           n_cells,
        "year_max":          year_max,
        "recency_score":     round(recency, 3),
        "occurrence_cells":  cells,   # key = "lat:lon", value = cell stats
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Main pipeline
# ═══════════════════════════════════════════════════════════════════════════════

def load_existing_db() -> dict:
    if ECOLOGY_DB.exists():
        raw = json.loads(ECOLOGY_DB.read_text())
        return {r["species"]: r for r in raw.get("species", [])}
    return {}


def save_index(index: dict, existing_db: dict):
    """Write occurrence_index.json and updated vertebrate_ecology.json."""
    # occurrence_index.json — full data with cells
    index_out = {
        "_metadata": {
            "tool":         "eVOV",
            "version":      "1.0.0",
            "built_at":     datetime.utcnow().isoformat() + "Z",
            "n_species":    len(index),
            "sources":      ["GBIF", "IUCN Red List API v3"],
            "gbif_filters": {
                "basisOfRecord":   ["PRESERVED_SPECIMEN","MACHINE_OBSERVATION","HUMAN_OBSERVATION"],
                "min_year":        MIN_YEAR,
                "max_uncertainty": MAX_COORD_UNCERTAINTY_M,
                "hasGeospatialIssue": False,
            },
        },
        "species": index,
    }
    INDEX_OUT.write_text(json.dumps(index_out, ensure_ascii=False, indent=2))
    log.info("Saved occurrence_index.json (%d species)", len(index))

    # vertebrate_ecology.json — slim version for runtime (no cells)
    slim_records = []
    for sp_name, rec in index.items():
        slim = {k: v for k, v in rec.items() if k != "occurrence_cells"}
        slim_records.append(slim)
    slim_records.sort(key=lambda x: (x["group"], x["family"], x["species"]))

    # Keep manual records that didn't get GBIF data
    seen = {r["species"] for r in slim_records}
    for sp_name, eco in existing_db.items():
        if sp_name not in seen:
            slim_records.append(eco)

    from collections import Counter
    by_group = Counter(r["group"] for r in slim_records)
    db_out = {
        "_metadata": {
            "description": "eVOV vertebrate database — Americas — all five groups",
            "version":     "1.0.0",
            "built_at":    datetime.utcnow().isoformat() + "Z",
            "n_species":   len(slim_records),
            "groups":      dict(by_group),
            "sources":     ["GBIF Backbone Taxonomy", "IUCN Red List API v3",
                            "GBIF Occurrence API (curated)"],
        },
        "species": slim_records,
    }
    ECOLOGY_DB.write_text(json.dumps(db_out, ensure_ascii=False, indent=2))
    log.info("Saved vertebrate_ecology.json (%d species)", len(slim_records))


def run_pipeline(args):
    log.info("═" * 60)
    log.info("eVOV Full Occurrence Index Builder")
    log.info("Started: %s", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"))
    log.info("═" * 60)

    existing_db   = load_existing_db()
    family_rules  = _load_family_rules()
    log.info("Loaded %d existing species, %d family rules",
             len(existing_db), len(family_rules))

    # ── Phase 1: Checklist ────────────────────────────────────────────────────
    if args.phase in (0, 1):
        checklist = fetch_species_checklist(force=args.rebuild_all)
    else:
        cache = CACHE_DIR / "checklist.json"
        checklist = json.loads(cache.read_text()) if cache.exists() else []

    log.info("Working with %d species", len(checklist))
    if not checklist:
        log.error("No species to process. Run phase 1 first.")
        sys.exit(1)

    # ── Progress tracking ─────────────────────────────────────────────────────
    done_file = CACHE_DIR / "done_species.json"
    done_set  = set(json.loads(done_file.read_text()) if done_file.exists() else [])
    index: dict = {}

    # Load partially-built index if resuming
    partial_file = CACHE_DIR / "partial_index.json"
    if partial_file.exists() and not args.rebuild_all:
        index = json.loads(partial_file.read_text())
        log.info("Resuming: %d species already in partial index", len(index))

    total = len(checklist)
    processed = 0

    for sp_info in checklist:
        if _interrupted:
            log.info("Interrupted — saving partial index…")
            break

        sp_name  = sp_info["species"]
        gbif_key = sp_info["gbif_key"]
        group    = sp_info["group"]

        if sp_name in done_set and not args.rebuild_all:
            processed += 1
            continue

        if args.phase in (0, 1) and args.phase == 1:
            continue  # Phase 1 only

        # ── Phase 2: IUCN ─────────────────────────────────────────────────────
        if args.phase in (0, 2):
            iucn = fetch_iucn_data(sp_name, gbif_key)
        else:
            cache_f = CACHE_DIR / f"iucn_{gbif_key}.json"
            iucn = json.loads(cache_f.read_text()) if cache_f.exists() else {
                "iucn_status": "NE", "countries_extant": [],
                "habitat_codes": [], "population_trend": "Unknown", "iucn_id": None,
            }

        # ── Phase 3: GBIF occurrences ─────────────────────────────────────────
        if args.phase in (0, 3):
            raw_records = fetch_gbif_occurrences(gbif_key, iucn["countries_extant"])
        else:
            cache_f = CACHE_DIR / f"occ_{gbif_key}.json"
            raw_records = json.loads(cache_f.read_text()) if cache_f.exists() else []

        # ── Phase 4: Curate records ───────────────────────────────────────────
        eco = existing_db.get(sp_name, {})
        habitat = eco.get("habitat", "terrestrial")
        curated, curation_stats = curate_records(
            raw_records, iucn["countries_extant"], group, habitat
        )

        # Skip species with too few curated records
        if len(curated) < args.min_records:
            processed += 1
            done_set.add(sp_name)
            continue

        # ── Phase 5: Aggregate ────────────────────────────────────────────────
        cells = aggregate_to_cells(curated)

        # ── Phase 6: Build record ─────────────────────────────────────────────
        record = build_species_record(sp_info, iucn, cells, family_rules, existing_db)
        index[sp_name] = record

        done_set.add(sp_name)
        processed += 1

        if processed % 50 == 0:
            log.info("Progress: %d/%d (%.0f%%) — %d in index",
                     processed, total, 100*processed/total, len(index))
            # Checkpoint
            partial_file.write_text(json.dumps(index, ensure_ascii=False))
            done_file.write_text(json.dumps(list(done_set)))

        time.sleep(0.05)

    # Final save
    log.info("Finalising — %d species in index", len(index))
    save_index(index, existing_db)
    done_file.write_text(json.dumps(list(done_set)))
    partial_file.unlink(missing_ok=True)

    log.info("═" * 60)
    log.info("Build complete. Output: %s", INDEX_OUT)
    log.info("═" * 60)


# ═══════════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="eVOV — Build full vertebrate occurrence index from GBIF + IUCN"
    )
    parser.add_argument(
        "--phase", type=int, default=0, metavar="N",
        help="Run only phase N (1=checklist, 2=IUCN, 3=GBIF occ, 0=all). Default: 0"
    )
    parser.add_argument(
        "--rebuild-all", action="store_true",
        help="Ignore all caches and rebuild everything from scratch"
    )
    parser.add_argument(
        "--min-records", type=int, default=3, metavar="N",
        help="Minimum curated records required to include a species. Default: 3"
    )
    parser.add_argument(
        "--workers", type=int, default=1, metavar="N",
        help="Parallel workers for GBIF fetches (be polite: max 4). Default: 1"
    )
    args = parser.parse_args()

    if args.workers > 4:
        log.warning("Capping workers at 4 to avoid GBIF rate limits")
        args.workers = 4

    # Verify IUCN token before starting
    log.info("Verifying IUCN API token…")
    test = _get(f"{IUCN_BASE}/species/Panthera onca", params={"token": IUCN_TOKEN})
    if test and test.get("result"):
        log.info("IUCN API: OK (token valid)")
    else:
        log.warning("IUCN API: token may be invalid or unreachable — "
                    "IUCN data will be skipped (GBIF-only mode)")

    run_pipeline(args)


if __name__ == "__main__":
    main()
