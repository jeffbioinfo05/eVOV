# 🧬 eVOV
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21625512.svg)](https://doi.org/10.5281/zenodo.21625512)


**eDNA Vertebrate Occurrence Validator**

eVOV predicts which vertebrate species are likely detectable via environmental DNA (eDNA) sampling at a given location in the Americas. It combines GBIF occurrence data with species-level ecological parameters (aquatic association, body mass, water visit frequency) to produce ranked detection probability scores.

---

## Features

- **All five vertebrate groups** — Mammals, Birds, Reptiles, Amphibians, Fish
- **Geographic filtering** — biogeographically impossible species are automatically excluded
- **Group filter tabs** — view all groups together or isolate any single taxonomic group
- **Habitat filter** — aquatic, terrestrial, or both
- **Flexible top-N** — return 10 to 500+ species; slider goes to "All"
- **GBIF-backed** — live occurrence query with DB fallback when offline
- **Species list validator** — upload a `.txt` list and get GBIF-based occurrence probability for each entry near your location
- **Dark map UI** — click-to-set coordinates, radius circle visualization
- **CSV export** — one-click download of the current filtered ranking

---

## Installation

```bash
# Clone / unzip the project
cd eVOV

# Install Python dependencies
pip install -r requirements.txt

# (Optional) Rebuild the vertebrate database
python run.py --rebuild-db

# Start the server
python run.py
```

Open **http://localhost:8000** in a browser.

### Options

```
python run.py --host 0.0.0.0 --port 8080   # accessible on local network
python run.py --reload                      # hot-reload for development
python run.py --rebuild-db                  # regenerate vertebrate_ecology.json
```

---

## Detection Score Model

Each species receives a score from **0 to 100** based on:

| Component | Weight | Description |
|-----------|--------|-------------|
| Occurrence frequency | 30% | GBIF records within the search radius |
| Aquatic association | 25% | How closely tied the species is to water bodies |
| Water visit frequency | 20% | Drinking / bathing / foraging near water |
| Body mass | 15% | Larger animals shed more DNA (log-scaled) |
| Threat correction | 10% | Threatened species get a boost to offset underreporting in GBIF |

---

## Geographic Validation

eVOV applies strict biogeographic rules to prevent impossible species from appearing in results. For example:

- *Trichechus inunguis* (Amazonian manatee) is excluded from southern Brazil, Patagonia, and anywhere outside the Amazon/Orinoco drainages
- *Lycalopex fulvipes* (Darwin's fox) is restricted to Chile
- *Melanosuchus niger* (black caiman) is excluded from the Pampa and Patagonia

The validation uses coordinate-to-region detection combined with species-specific hard exclusion rules and keyword matching on the `americas_region` field in the database.

---

## Species List Validator

Upload a plain-text file (one binomial name per line) to check how likely each species is to occur near your selected location:

```
Hydrochoerus hydrochaeris
Pteronura brasiliensis
Caiman yacare
Salminus brasiliensis
```

Results include: nearest GBIF record distance, occurrence probability label, IUCN status, geographic range compatibility, and a 0–1 probability score.

---

## Database

The vertebrate ecology database (`data/vertebrate_ecology.json`) covers **504 species** across the Americas:

| Group | Species |
|-------|---------|
| Mammals | 245 |
| Birds | 80 |
| Fish | 72 |
| Reptiles | 60 |
| Amphibians | 47 |

Sources: ASM Mammal Diversity Database v1.12, BirdLife International / Clements v2023, The Reptile Database 2023, AmphibiaWeb 2023, FishBase / Eschmeyer's Catalog 2023, IUCN Red List 2023-1.

To rebuild:
```bash
python run.py --rebuild-db
```

---

## API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Browser UI |
| `/api/predict` | GET | Run prediction (`lat`, `lon`, `radius`, `group`, `habitat`, `top`) |
| `/api/validate-list` | POST | Validate species list file (`lat`, `lon` + file upload) |
| `/api/groups` | GET | List groups and species counts |
| `/api/health` | GET | Status and database size |
| `/api/docs` | GET | Swagger / OpenAPI documentation |

---

## Version

**1.0.0** — All future updates maintain version 1.0.0 per project convention.

---

## License

See `LICENSE`.
