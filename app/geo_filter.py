"""
geo_filter.py — eVOV
Geographic validation: prevents biogeographically implausible species
from appearing in results for any region in the Americas.

Design rules
------------
- marine_south is added to every query with lat < 0 (unavoidable side-effect
  of the region-detection approach). Therefore it MUST NOT appear in the
  exclusion lists of terrestrial or freshwater species.  Only restrict
  marine_south for species that are genuinely confined to the North Atlantic
  or North Pacific (e.g. North Atlantic right whale, Gray whale).

- marine_north is added to every query. Same logic applies in reverse.
  Only restrict it for species genuinely confined to the Southern Hemisphere
  marine zone (e.g. Southern right whale, Magellanic penguin).

- "South America" in americas_region matches via keyword; compound strings
  like "Amazon, Orinoco" or "South America (Pantanal, Cerrado)" are handled
  because the keyword check is a substring search on the lowercased string.

Region labels
-------------
  na_arctic  na_boreal  na_temperate  na_subtropical
  mexico_ca  central_america  caribbean
  north_america  south_america
  sa_amazon  sa_cerrado  sa_caatinga  sa_atlantic  sa_pantanal
  sa_llanos  sa_andes  sa_patagonia  sa_pampa  sa_chaco
  sa_coast_pacific  sa_coast_atlantic
  marine_north  marine_south
"""
from __future__ import annotations


# ── Region detection ─────────────────────────────────────────────────────────

def detect_regions(lat: float, lon: float) -> list[str]:
    """Return all region labels that apply to the given coordinates."""
    regions: list[str] = []

    # ── North America ─────────────────────────────────────────────────────
    if lat >= 60:
        regions += ["na_arctic", "north_america"]
    elif lat >= 50:
        regions += ["na_boreal", "north_america"]
    elif lat >= 30 and lon <= -60:
        regions += ["na_temperate", "north_america"]
    elif 23 <= lat < 30 and lon <= -60:
        regions += ["na_subtropical", "north_america"]

    # ── Mexico / Central America ──────────────────────────────────────────
    if 7 <= lat < 23 and lon <= -77:
        regions += ["mexico_ca", "central_america"]

    # ── Caribbean ─────────────────────────────────────────────────────────
    # Caribbean: islands between Central America and Atlantic
    # Cuba: ~-85 to -74; Hispaniola: -74 to -71; Puerto Rico: -67
    if 10 <= lat <= 26 and -85 <= lon <= -59:
        # Exclude continental landmasses: Central America (lon < -77, lat < 18)
        # and South America (lon > -62, lat < 12) already handled above
        is_continental = (lon < -77 and lat < 18)
        if not is_continental:
            regions.append("caribbean")

    # ── South America ─────────────────────────────────────────────────────
    if lat < 13 and lon >= -82:
        regions.append("south_america")

        if -12 <= lat <= 5  and -75 <= lon <= -44:
            regions.append("sa_amazon")
        if -22 <= lat <= -14 and -61 <= lon <= -53:
            regions.append("sa_pantanal")
        if -24 <= lat <= -3  and -62 <= lon <= -40:
            regions.append("sa_cerrado")
        if -15 <= lat <= -2  and -45 <= lon <= -34:
            regions.append("sa_caatinga")
        if -32 <= lat <= -6  and -52 <= lon <= -34:
            regions.append("sa_atlantic")
        if -36 <= lat <= -26 and -60 <= lon <= -47:
            regions.append("sa_pampa")
        if lat <= -38 and -77 <= lon <= -55:
            regions.append("sa_patagonia")
        if -28 <= lat <= -15 and -66 <= lon <= -54:
            regions.append("sa_chaco")
        if -55 <= lat <= 12  and -82 <= lon <= -62:
            regions.append("sa_andes")
        if 1 <= lat <= 10 and -74 <= lon <= -60:
            regions.append("sa_llanos")
        if lon <= -70:
            regions.append("sa_coast_pacific")
        if lon >= -50 and lat <= 5:
            regions.append("sa_coast_atlantic")

    # ── Marine (always appended — used only for truly marine species) ──────
    regions.append("marine_north" if lat >= 0 else "marine_south")

    return list(dict.fromkeys(regions))


# ── Keyword allow-list per region ─────────────────────────────────────────────
# A species is compatible if, for ANY detected query region, at least one
# keyword in that region's list is found (substring) in the species'
# lowercased americas_region string.

REGION_KW: dict[str, list[str]] = {
    "na_arctic":          ["arctic","alaska","canada","north america","americas"],
    "na_boreal":          ["boreal","canada","north america","americas"],
    "na_temperate":       ["north america","usa","united states","americas"],
    "na_subtropical":     ["north america","florida","gulf","mexico","americas",
                           "central america"],
    "mexico_ca":          ["mexico","central america","americas","south america"],
    "central_america":    ["central america","mexico","americas","south america"],
    "caribbean":          ["caribbean","cuba","hispaniola","puerto rico","americas"],
    "north_america":      ["north america","americas","canada","usa","mexico"],
    "south_america":      ["south america","americas"],
    # Compound DB strings like "Amazon, Orinoco" or "South America (Amazon, Pantanal)"
    # all match because keyword check is a substring search.
    "sa_amazon":          ["amazon","orinoco","south america","americas","guiana",
                           "guyana","central america"],
    "sa_cerrado":         ["cerrado","brazil","south america","americas","pantanal",
                           "caatinga","chaco"],
    "sa_caatinga":        ["caatinga","northeast brazil","brazil","south america","americas"],
    "sa_atlantic":        ["atlantic forest","mata atl","brazil","south america","americas"],
    "sa_pantanal":        ["pantanal","south america","americas","cerrado","chaco","pampa"],
    "sa_llanos":          ["llanos","orinoco","venezuela","colombia","south america",
                           "americas","amazon"],
    "sa_andes":           ["andes","andean","south america","americas","chile","peru",
                           "bolivia","ecuador","colombia","venezuela","argentina"],
    "sa_patagonia":       ["patagonia","chile","argentina","southern cone","south america",
                           "americas"],
    "sa_pampa":           ["pampa","pampas","uruguay","argentina","brazil",
                           "south america","americas","la plata","rio de la plata"],
    "sa_chaco":           ["chaco","argentina","bolivia","paraguay","south america","americas"],
    "sa_coast_pacific":   ["pacific","chile","ecuador","peru","colombia","south america",
                           "americas","coast"],
    "sa_coast_atlantic":  ["atlantic coast","estuar","brazil","argentina","south america",
                           "americas","coast"],
    # marine_north / marine_south: only used for truly pelagic/coastal marine species
    "marine_north":       ["north atlantic","north pacific","arctic ocean","gulf of mexico",
                           "caribbean sea","americas coast","coast"],
    "marine_south":       ["south atlantic","south pacific","sub-antarctic","galapagos",
                           "falkland","south georgia","americas coast","coast"],
}

# ── Hard exclusions ────────────────────────────────────────────────────────────
# Maps species name → list of region labels where it CANNOT appear.
#
# KEY RULE: Do NOT put marine_south in exclusions for freshwater/terrestrial
# species — that label is automatically assigned to all Southern Hemisphere
# coordinates and would block them everywhere south of the equator.
# Use it ONLY for species truly restricted to the Northern Hemisphere ocean.

HARD_EXCL: dict[str, list[str]] = {

    # ── Amazonian river dolphins (freshwater; no marine) ─────────────────────
    # marine_north NOT excluded: Guiana Francesa (lat>0) gets marine_north
    # sa_andes NOT excluded: Orinoco/upper-Amazon Peru overlap sa_andes bbox
    "Inia geoffrensis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_caatinga","sa_atlantic","sa_coast_atlantic"],
    "Inia araguaiaensis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_andes","sa_caatinga","marine_north",
        # Araguaia drainage only — not main Amazon
        "sa_amazon","sa_llanos"],
    "Inia boliviensis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_caatinga","sa_atlantic","sa_coast_atlantic"],
    "Sotalia fluviatilis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia"],

    # ── Manatees ─────────────────────────────────────────────────────────────
    "Trichechus inunguis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_chaco","sa_caatinga","sa_atlantic",
        "sa_cerrado","sa_andes","marine_north"],
    "Trichechus manatus": [
        # West Indian manatee: coastal tropical — exclude inland SA and high NA
        "na_arctic","na_boreal",
        "sa_pampa","sa_patagonia","sa_chaco","sa_andes","sa_cerrado","sa_amazon"],

    # ── Franciscana ──────────────────────────────────────────────────────────
    "Pontoporia blainvillei": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_pantanal","sa_andes","sa_caatinga","sa_chaco"],

    # ── Giant river otter ────────────────────────────────────────────────────
    "Pteronura brasiliensis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_caatinga"],

    # ── Jaguar ────────────────────────────────────────────────────────────────
    "Panthera onca": [
        "na_arctic","na_boreal","na_temperate","sa_patagonia"],

    # ── Bears ─────────────────────────────────────────────────────────────────
    "Ursus arctos":     ["south_america","mexico_ca","caribbean"],
    "Ursus americanus": ["south_america"],
    # Spectacled bear — Andes only
    "Tremarctos ornatus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_caatinga","sa_cerrado","sa_pantanal","sa_atlantic",
        "sa_chaco"],

    # ── NA-only large mammals ─────────────────────────────────────────────────
    # Use "n usa" as a blocker so "North America (Canada, Alaska, N USA)"
    # is caught via the exclusion keyword logic below.
    "Alces alces": [
        "south_america","mexico_ca","caribbean",
        "na_subtropical"],   # moose absent from Florida / Gulf states
    "Rangifer tarandus": ["south_america","mexico_ca","caribbean","na_subtropical"],
    "Castor canadensis": ["south_america","mexico_ca","caribbean"],
    "Ondatra zibethicus":["south_america","mexico_ca","caribbean"],
    "Canis lupus":       ["south_america","mexico_ca","caribbean"],
    "Antilocapra americana": ["south_america","caribbean"],
    "Bison bison":       ["south_america","mexico_ca","caribbean"],

    # ── SA-restricted canids ──────────────────────────────────────────────────
    "Chrysocyon brachyurus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_andes","sa_patagonia","sa_amazon","sa_caatinga"],
    "Lycalopex fulvipes": [
        # Darwin's fox — Chiloé + mainland Chile only
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_atlantic","sa_pantanal",
        "sa_llanos","sa_chaco","sa_pampa"],
    "Lycalopex culpaeus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_llanos","sa_caatinga"],
    "Atelocynus microtis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_andes","sa_chaco","sa_cerrado",
        "sa_caatinga","sa_atlantic"],
    "Speothos venaticus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical",
        "sa_patagonia","sa_pampa","sa_andes"],

    # ── Deer ─────────────────────────────────────────────────────────────────
    "Blastocerus dichotomus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_andes","sa_patagonia","sa_caatinga"],
    "Pudu puda": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_llanos","sa_pampa",
        "sa_chaco","sa_pantanal"],
    "Hippocamelus bisulcus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_llanos","sa_pampa",
        "sa_chaco","sa_pantanal","sa_atlantic"],

    # ── Cats (range-restricted) ───────────────────────────────────────────────
    "Leopardus jacobitus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_atlantic","sa_pantanal",
        "sa_llanos","sa_chaco","sa_pampa","sa_patagonia"],
    "Leopardus guigna": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_atlantic","sa_pantanal",
        "sa_llanos","sa_chaco"],
    "Lynx canadensis": [
        "south_america","mexico_ca","na_subtropical","caribbean"],
    "Lynx rufus": ["south_america","caribbean"],

    # ── Primates (range-restricted) ───────────────────────────────────────────
    "Oedipomidas oedipus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_atlantic","sa_pantanal",
        "sa_pampa","sa_patagonia","sa_andes","sa_chaco"],
    "Brachyteles arachnoides": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_pantanal","sa_pampa",
        "sa_patagonia","sa_andes","sa_chaco","sa_llanos"],
    "Brachyteles hypoxanthus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_pantanal","sa_pampa",
        "sa_patagonia","sa_andes","sa_chaco","sa_llanos"],
    "Bradypus pygmaeus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","south_america"],
    "Dinomys branickii": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_cerrado","sa_caatinga","sa_atlantic","sa_pantanal",
        "sa_pampa","sa_patagonia","sa_chaco","sa_llanos"],

    # ── Whales — genuine hemisphere-restricted marine ─────────────────────────
    # These are the FEW cases where marine_south or marine_north is valid.
    "Eubalaena glacialis":  ["south_america","marine_south"],
    "Eubalaena australis":  ["north_america","marine_north"],
    "Eschrichtius robustus":["south_america","marine_south"],
    "Phocoena sinus":       ["south_america","na_temperate","na_boreal","na_arctic",
                             "marine_south"],
    "Delphinapterus leucas":["south_america","mexico_ca","marine_south"],
    "Monodon monoceros":    ["south_america","mexico_ca","marine_south"],

    # ── Caimans / crocs ───────────────────────────────────────────────────────
    "Melanosuchus niger": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_andes","sa_chaco"],
    "Caiman yacare": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_patagonia","sa_andes","sa_caatinga"],
    "Caiman latirostris": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_patagonia","sa_andes"],
    "Alligator mississippiensis": [
        "south_america","mexico_ca","na_boreal","na_arctic"],
    "Crocodylus acutus": [
        "na_arctic","na_boreal","na_temperate","sa_pampa","sa_patagonia",
        "sa_andes","sa_cerrado","sa_caatinga","sa_amazon"],
    "Crocodylus intermedius": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_andes","sa_chaco"],

    # ── Freshwater turtles ───────────────────────────────────────────────────
    "Podocnemis expansa": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_andes","sa_chaco"],
    "Podocnemis unifilis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_andes","sa_chaco"],

    # ── Anacondas ─────────────────────────────────────────────────────────────
    "Eunectes murinus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_chaco"],
    "Eunectes notaeus": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_caatinga","sa_andes","sa_patagonia"],

    # ── Amphibians ────────────────────────────────────────────────────────────
    "Ambystoma mexicanum": [
        "na_arctic","na_boreal","na_temperate","na_subtropical",
        "south_america","caribbean"],
    "Lithobates catesbeianus": [],  # invasive everywhere

    # ── Fish ──────────────────────────────────────────────────────────────────
    "Arapaima gigas": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_pampa","sa_patagonia","sa_andes","sa_chaco"],
    "Salminus brasiliensis": [
        "na_arctic","na_boreal","na_temperate","na_subtropical","mexico_ca",
        "sa_amazon","sa_caatinga"],
    "Polyodon spathula": ["south_america","mexico_ca"],
    "Atractosteus spatula":["south_america","na_arctic","na_boreal"],
    "Lepisosteus osseus":  ["south_america","caribbean"],

    # ── Pinnipeds (hemisphere-restricted) ─────────────────────────────────────
    "Zalophus californianus": ["south_america","marine_south"],
    "Callorhinus ursinus":    ["south_america","marine_south"],
    "Eumetopias jubatus":     ["south_america","marine_south"],
    "Phoca vitulina":         ["south_america","mexico_ca","marine_south"],
    "Mirounga angustirostris":["south_america","marine_south"],
    "Arctocephalus australis":["north_america","marine_north"],
    "Otaria flavescens":      ["north_america","marine_north"],

    # ── Penguins ──────────────────────────────────────────────────────────────
    "Spheniscus magellanicus":["north_america","mexico_ca","sa_amazon","marine_north"],
    "Spheniscus humboldti":   ["north_america","mexico_ca","sa_amazon","sa_pampa",
                               "sa_patagonia","marine_north"],
    "Spheniscus mendiculus":  ["north_america","mexico_ca","south_america","marine_north"],
    "Pygoscelis papua":       ["north_america","mexico_ca","sa_amazon","marine_north"],
    "Aptenodytes patagonicus":["north_america","mexico_ca","sa_amazon","marine_north"],
}

_INVASIVE_KW = frozenset([
    "invasive","feral","domestic","introduced",
    "americas (feral)","americas (invasive)",
])


def is_compatible(species: str, americas_region: str,
                  query_regions: list[str]) -> bool:
    """
    Return True if the species is biogeographically plausible at the location.

    Logic:
      1. Hard exclusion check (species-specific).
      2. Universally distributed / invasive species → always True.
      3. Keyword match: at least one query region must match a keyword in
         the species' americas_region string.
    """
    region_lower = americas_region.lower()

    # 1. Hard exclusions
    excl = HARD_EXCL.get(species, [])
    for qr in query_regions:
        if qr in excl:
            return False

    # 2. Universal / invasive
    if not region_lower or region_lower in ("americas", "new world"):
        return True
    if any(k in region_lower for k in _INVASIVE_KW):
        return True

    # 3. Keyword match — substring search
    for qr in query_regions:
        for kw in REGION_KW.get(qr, []):
            if kw in region_lower:
                return True

    return False


def filter_by_geography(species_list: list[dict],
                        lat: float, lon: float) -> list[dict]:
    """Filter a ranked list to biogeographically plausible species only."""
    query_regions = detect_regions(lat, lon)
    out = []
    for sp in species_list:
        if is_compatible(
            sp["species"],
            sp.get("americas_region", "Americas"),
            query_regions,
        ):
            sp["query_regions"] = query_regions
            out.append(sp)
    return out
