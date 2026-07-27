"""
api.py — eVOV
FastAPI application: browser UI and REST JSON API.
"""
from __future__ import annotations
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Query, Request, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.gbif_client    import fetch_occurrences, aggregate_by_species
from app.scorer         import load_db, rank_species, fallback_from_db, _normalise_group
from app.geo_filter     import filter_by_geography
from app.geo_utils      import is_in_americas, get_americas_region, coord_to_dms
from app.list_validator import validate_list, parse_list

logger   = logging.getLogger(__name__)
BASE_DIR = Path(__file__).parent.parent

app = FastAPI(
    title="eVOV",
    description="eDNA Vertebrate Occurrence Validator — evaluates ecological plausibility of vertebrate eDNA detections",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=BASE_DIR/"static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR/"templates")

db = load_db()
GROUPS = ["all", "Mammals", "Birds", "Reptiles", "Amphibians", "Fish"]


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/api/predict")
async def predict(
    lat:     float = Query(..., ge=-56, le=83),
    lon:     float = Query(..., ge=-168, le=-34),
    radius:  float = Query(100, ge=5, le=500),
    group:   str   = Query("all"),
    habitat: str   = Query("all", pattern="^(all|aquatic|terrestrial)$"),
    top:     Optional[int] = Query(None, ge=1),
):
    if not is_in_americas(lat, lon):
        return JSONResponse(status_code=400, content={"error": "Coordinates outside the Americas."})

    group_val = group if group in GROUPS else "all"
    region    = get_americas_region(lat, lon)

    # Fetch with outer radius fixed at max(radius, 250) for density bands
    fetch_radius = max(radius, 250)
    try:
        raw         = fetch_occurrences(lat, lon, radius_km=fetch_radius,
                                        groups=None if group_val == "all" else [group_val],
                                        quiet=True)
        gbif_summary = aggregate_by_species(raw, lat, lon, user_radius_km=radius)
    except Exception as e:
        logger.error("GBIF error: %s", e)
        gbif_summary = {}

    if gbif_summary:
        scored = rank_species(gbif_summary, db,
                              group_filter=group_val, habitat_filter=habitat)
        source = "gbif"
    else:
        scored = fallback_from_db(db, lat, lon,
                                  group_filter=group_val, habitat_filter=habitat)
        source = "db_fallback"

    # Geographic filter (applied server-side; client also respects it)
    scored = filter_by_geography(scored, lat, lon)

    # Ensure all group labels are canonical before sending to client
    for sp in scored:
        sp["group"] = _normalise_group(sp.get("group", ""))

    if top is not None:
        scored = scored[:top]

    return {
        "query": {
            "lat": lat, "lon": lon,
            "radius_km": radius, "fetch_radius_km": fetch_radius,
            "group_filter": group_val, "habitat_filter": habitat,
            "top_n": top, "region": region,
            "lat_dms": coord_to_dms(lat, True),
            "lon_dms": coord_to_dms(lon, False),
        },
        "data_source":        source,
        "n_gbif_species":     len(gbif_summary),
        "n_species_returned": len(scored),
        "species":            scored,
    }


@app.post("/api/validate-list")
async def validate_species_list(
    lat:  float = Query(...),
    lon:  float = Query(...),
    file: UploadFile = File(...),
    iucn_token: Optional[str] = Query(None, description="Optional IUCN Red List API token"),
):
    if not is_in_americas(lat, lon):
        return JSONResponse(status_code=400, content={"error": "Coordinates outside the Americas."})

    text = (await file.read()).decode("utf-8", errors="replace")
    species_names = parse_list(text)
    if not species_names:
        return JSONResponse(status_code=422, content={"error": "No valid species names found in file."})
    if len(species_names) > 200:
        return JSONResponse(status_code=422, content={"error": "List exceeds 200 species. Please split the file."})

    results = validate_list(species_names, lat, lon, db,
                            iucn_token=iucn_token, quiet=True)
    return {
        "query":       {"lat": lat, "lon": lon},
        "n_submitted": len(species_names),
        "n_processed": len(results),
        "results":     results,
    }


@app.get("/api/groups")
async def list_groups():
    from collections import Counter
    c = Counter(r.get("group", "") for r in db.values())
    return {"groups": [{"name": k, "count": v} for k, v in c.most_common()]}


@app.get("/api/health")
async def health():
    return {"status": "ok", "db_size": len(db), "version": "1.0.0", "tool": "eVOV"}
