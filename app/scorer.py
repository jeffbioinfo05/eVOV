"""
scorer.py — eVOV
Ecological plausibility scoring model for vertebrate eDNA detections.

Score (0-100) evaluates how plausible it is to detect a species via eDNA
at a given location, based on:

  occurrence_density  30%  GBIF record density within search radius (multi-scale)
  aquatic_assoc       25%  water body association (0-5)
  water_visits        20%  drinking/bathing/foraging near water frequency (0-5)
  body_mass           15%  log-scaled mass (larger animals shed more DNA)
  iucn_correction     10%  threatened spp corrected for GBIF underreporting bias

Extended metrics (used in list validator):
  nearest_distance    — distance to closest GBIF record (km)
  density_50km        — records within 50 km
  density_100km       — records within 100 km
  density_250km       — records within 250 km
  recency_score       — proportion of records from last 10 years
  spatial_spread      — std dev of occurrence coordinates (°) — low = clustered far away
"""
from __future__ import annotations
import json, math, logging
from pathlib import Path

logger = logging.getLogger(__name__)

WEIGHTS = dict(occurrence=0.30, aquatic=0.25, drinking=0.20, body_mass=0.15, iucn=0.10)

IUCN_MULT = {
    "EX":0.0,"EW":0.0,
    "CR":1.20,"EN":1.15,"VU":1.10,"NT":1.05,
    "LC":1.00,"DD":1.08,"NE":1.00,"":1.00,
}

# Map GBIF class names → our group labels
GBIF_CLASS_TO_GROUP = {
    "mammalia":    "Mammals",
    "aves":        "Birds",
    "reptilia":    "Reptiles",
    "amphibia":    "Amphibians",
    "actinopterygii": "Fish",
    "actinopteri": "Fish",
    "chondrichthyes": "Fish",
    "cephalaspidomorphi": "Fish",
    "myxini":      "Fish",
    "petromyzontida": "Fish",
    "sarcopterygii": "Fish",
}


def _normalise_group(raw: str) -> str:
    """Convert GBIF class names or any variant to our 5 canonical group labels."""
    if not raw:
        return ""
    clean = raw.strip().lower()
    if clean in GBIF_CLASS_TO_GROUP:
        return GBIF_CLASS_TO_GROUP[clean]
    # Already a canonical label
    for g in ("Mammals","Birds","Reptiles","Amphibians","Fish"):
        if clean == g.lower():
            return g
    return raw  # keep as-is if truly unknown


def _mass_score(kg: float) -> float:
    if kg <= 0:
        return 0.0
    return min(math.log10(kg + 1) / math.log10(50001), 1.0) * 5.0


def _density_score(counts: dict) -> float:
    """
    Multi-scale density score (0-5).
    counts = {'n50': int, 'n100': int, 'n250': int}
    """
    n50  = counts.get('n50', 0)
    n100 = counts.get('n100', 0)
    n250 = counts.get('n250', 0)

    # Weighted: close records count more
    weighted = n50 * 3.0 + n100 * 1.5 + n250 * 0.5
    saturation = 600.0  # weighted sum that yields score = 5
    return min((weighted / saturation) ** 0.5 * 5.0, 5.0)


def load_db(path=None):
    if path is None:
        path = Path(__file__).parent.parent / "data" / "vertebrate_ecology.json"
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    db = {}
    for rec in raw.get("species", []):
        sp = rec.get("species", "")
        if sp:
            db[sp] = rec
    logger.debug("Loaded %d species from vertebrate DB", len(db))
    return db


def score_species(species_name: str, density_counts: dict, db: dict,
                  override_iucn: str = None) -> dict:
    """
    Score a single species.

    density_counts: dict with keys n50, n100, n250 (occurrence counts per radius band)
    """
    eco = db.get(species_name, {})
    occ_raw   = _density_score(density_counts)
    aquatic   = float(eco.get("aquatic_score",  2.0))
    drinking  = float(eco.get("drinking_score", 2.0))
    mass      = float(eco.get("body_mass_kg",   5.0))
    mass_raw  = _mass_score(mass)
    iucn      = override_iucn or eco.get("iucn_status", "")
    iucn_mult = IUCN_MULT.get(iucn, 1.0)

    comps = {
        "occurrence": occ_raw  / 5.0,
        "aquatic":    aquatic  / 5.0,
        "drinking":   drinking / 5.0,
        "body_mass":  mass_raw / 5.0,
        "iucn":       min((iucn_mult - 1.0) / 0.20 + 0.5, 1.0),
    }
    wsum  = sum(comps[k] * WEIGHTS[k] for k in WEIGHTS)
    final = min(wsum * iucn_mult * 100.0, 100.0)

    group = eco.get("group", "")

    return {
        "species":          species_name,
        "group":            group,
        "order":            eco.get("order", ""),
        "family":           eco.get("family", ""),
        "common_name_pt":   eco.get("common_name_pt", ""),
        "common_name_en":   eco.get("common_name_en", ""),
        "body_mass_kg":     mass,
        "aquatic_score":    aquatic,
        "drinking_score":   drinking,
        "occurrence_count": density_counts.get("n250", 0),
        "iucn_status":      iucn or "NE",
        "habitat":          eco.get("habitat", "terrestrial"),
        "americas_region":  eco.get("americas_region", ""),
        "detect_notes":     eco.get("detect_notes", ""),
        "detection_score":  round(final, 2),
        "score_components": {k: round(v * 100, 1) for k, v in comps.items()},
        "in_radagast_db":   bool(eco),
    }


def rank_species(gbif_summary: dict, db: dict,
                 group_filter: str = "all", habitat_filter: str = "all",
                 top_n: int = None) -> list:
    """
    Score and rank species from GBIF summary dict.

    gbif_summary values must contain:
        n50, n100, n250 — occurrence counts per radius band
    """
    scored = []
    for sp_name, gbif_rec in gbif_summary.items():
        density_counts = {
            "n50":  gbif_rec.get("n50",  0),
            "n100": gbif_rec.get("n100", 0),
            "n250": gbif_rec.get("n250", gbif_rec.get("occurrence_count", 0)),
        }
        result = score_species(sp_name, density_counts, db,
                               override_iucn=gbif_rec.get("iucn_status"))
        result["gbif_taxon_key"]  = gbif_rec.get("gbif_taxon_key")
        result["vernacular_name"] = gbif_rec.get("vernacular_name", "")
        result["years_observed"]  = gbif_rec.get("years", [])

        # Fill gaps from GBIF — but ALWAYS normalise group label
        if not result["order"] and gbif_rec.get("order"):
            result["order"] = gbif_rec["order"]
        if not result["family"] and gbif_rec.get("family"):
            result["family"] = gbif_rec["family"]
        if not result["group"]:
            raw_class = gbif_rec.get("class", "")
            result["group"] = _normalise_group(raw_class)

        scored.append(result)

    if group_filter != "all":
        scored = [s for s in scored
                  if _normalise_group(s.get("group", "")).lower() == group_filter.lower()]
    if habitat_filter == "aquatic":
        scored = [s for s in scored
                  if s.get("habitat") == "aquatic" or s.get("aquatic_score", 0) >= 3]
    elif habitat_filter == "terrestrial":
        scored = [s for s in scored if s.get("habitat") != "aquatic"]

    scored.sort(key=lambda x: x["detection_score"], reverse=True)
    return scored if top_n is None else scored[:top_n]


def fallback_from_db(db: dict, lat: float, lon: float,
                     group_filter: str = "all", habitat_filter: str = "all",
                     top_n: int = None) -> list:
    """Return DB-only scores when GBIF is unavailable."""
    from app.geo_filter import detect_regions, is_compatible
    query_regions = detect_regions(lat, lon)
    scored = []
    for sp_name, eco in db.items():
        region = eco.get("americas_region", "Americas")
        if not is_compatible(sp_name, region, query_regions):
            continue
        result = score_species(sp_name, {"n50": 0, "n100": 0, "n250": 0}, db)
        result["fallback"] = True
        scored.append(result)

    if group_filter != "all":
        scored = [s for s in scored
                  if s.get("group", "").lower() == group_filter.lower()]
    if habitat_filter == "aquatic":
        scored = [s for s in scored if s.get("aquatic_score", 0) >= 3]
    elif habitat_filter == "terrestrial":
        scored = [s for s in scored if s.get("habitat") != "aquatic"]

    scored.sort(key=lambda x: x["detection_score"], reverse=True)
    return scored if top_n is None else scored[:top_n]
