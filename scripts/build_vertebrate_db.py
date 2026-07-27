#!/usr/bin/env python3
"""
scripts/build_vertebrate_db.py
------------------------------
Builds the complete RADAGAST vertebrate database for the Americas.
Covers all five vertebrate groups with eDNA-relevant ecological parameters.

Usage:
    python scripts/build_vertebrate_db.py
    # Writes: data/vertebrate_ecology.json

Sources:
    Mammals   — ASM Mammal Diversity Database v1.12 (2023)
    Birds     — BirdLife International / Clements v2023
    Reptiles  — The Reptile Database (2023)
    Amphibians— AmphibiaWeb (2023)
    Fish      — FishBase / Eschmeyer's Catalog (2023)
    IUCN      — Red List 2023-1
"""

import json
from pathlib import Path
from collections import Counter

OUT_PATH = Path(__file__).parent.parent / "data" / "vertebrate_ecology.json"

# ---------------------------------------------------------------------------
# FAMILY-LEVEL ECOLOGICAL RULES
# aq  = aquatic_score  0-5  (5=fully aquatic)
# dr  = drinking_score 0-5  (5=visits water multiple times/day)
# bm  = mean adult body mass (kg)
# hab = "aquatic" | "terrestrial"
# grp = vertebrate group label
# ---------------------------------------------------------------------------
FAM = {
    # ── MAMMALS ─────────────────────────────────────────────────────────────
    "Didelphidae":       dict(aq=2,dr=3,bm=0.5,  hab="terrestrial",grp="Mammals"),
    "Caenolestidae":     dict(aq=1,dr=2,bm=0.03, hab="terrestrial",grp="Mammals"),
    "Microbiotheriidae": dict(aq=1,dr=2,bm=0.03, hab="terrestrial",grp="Mammals"),
    "Dasypodidae":       dict(aq=2,dr=3,bm=4.0,  hab="terrestrial",grp="Mammals"),
    "Chlamyphoridae":    dict(aq=1,dr=2,bm=1.5,  hab="terrestrial",grp="Mammals"),
    "Myrmecophagidae":   dict(aq=1,dr=2,bm=20.0, hab="terrestrial",grp="Mammals"),
    "Bradypodidae":      dict(aq=1,dr=1,bm=4.0,  hab="terrestrial",grp="Mammals"),
    "Megalonychidae":    dict(aq=1,dr=1,bm=6.0,  hab="terrestrial",grp="Mammals"),
    "Cyclopedidae":      dict(aq=1,dr=1,bm=0.25, hab="terrestrial",grp="Mammals"),
    "Callitrichidae":    dict(aq=1,dr=2,bm=0.35, hab="terrestrial",grp="Mammals"),
    "Cebidae":           dict(aq=2,dr=3,bm=3.0,  hab="terrestrial",grp="Mammals"),
    "Aotidae":           dict(aq=1,dr=2,bm=0.9,  hab="terrestrial",grp="Mammals"),
    "Pitheciidae":       dict(aq=1,dr=2,bm=2.5,  hab="terrestrial",grp="Mammals"),
    "Atelidae":          dict(aq=1,dr=2,bm=7.0,  hab="terrestrial",grp="Mammals"),
    "Caviidae":          dict(aq=4,dr=5,bm=10.0, hab="aquatic",    grp="Mammals"),
    "Cuniculidae":       dict(aq=3,dr=4,bm=8.0,  hab="terrestrial",grp="Mammals"),
    "Dasyproctidae":     dict(aq=2,dr=3,bm=3.5,  hab="terrestrial",grp="Mammals"),
    "Dinomyidae":        dict(aq=3,dr=4,bm=12.0, hab="terrestrial",grp="Mammals"),
    "Myocastoridae":     dict(aq=5,dr=5,bm=7.0,  hab="aquatic",    grp="Mammals"),
    "Echimyidae":        dict(aq=2,dr=3,bm=0.3,  hab="terrestrial",grp="Mammals"),
    "Erethizontidae":    dict(aq=1,dr=2,bm=7.0,  hab="terrestrial",grp="Mammals"),
    "Castoridae":        dict(aq=5,dr=5,bm=22.0, hab="aquatic",    grp="Mammals"),
    "Cricetidae":        dict(aq=2,dr=3,bm=0.05, hab="terrestrial",grp="Mammals"),
    "Sciuridae":         dict(aq=1,dr=2,bm=0.4,  hab="terrestrial",grp="Mammals"),
    "Leporidae":         dict(aq=1,dr=3,bm=2.0,  hab="terrestrial",grp="Mammals"),
    "Ochotonidae":       dict(aq=1,dr=2,bm=0.15, hab="terrestrial",grp="Mammals"),
    "Soricidae":         dict(aq=2,dr=3,bm=0.01, hab="terrestrial",grp="Mammals"),
    "Talpidae":          dict(aq=2,dr=3,bm=0.07, hab="terrestrial",grp="Mammals"),
    "Phyllostomidae":    dict(aq=1,dr=2,bm=0.02, hab="terrestrial",grp="Mammals"),
    "Vespertilionidae":  dict(aq=2,dr=2,bm=0.01, hab="terrestrial",grp="Mammals"),
    "Molossidae":        dict(aq=1,dr=2,bm=0.02, hab="terrestrial",grp="Mammals"),
    "Noctilionidae":     dict(aq=4,dr=4,bm=0.06, hab="aquatic",    grp="Mammals"),
    "Mormoopidae":       dict(aq=1,dr=2,bm=0.01, hab="terrestrial",grp="Mammals"),
    "Felidae":           dict(aq=2,dr=3,bm=30.0, hab="terrestrial",grp="Mammals"),
    "Canidae":           dict(aq=2,dr=3,bm=8.0,  hab="terrestrial",grp="Mammals"),
    "Ursidae":           dict(aq=3,dr=4,bm=150., hab="terrestrial",grp="Mammals"),
    "Mustelidae":        dict(aq=4,dr=5,bm=2.0,  hab="aquatic",    grp="Mammals"),
    "Mephitidae":        dict(aq=1,dr=2,bm=1.5,  hab="terrestrial",grp="Mammals"),
    "Procyonidae":       dict(aq=3,dr=4,bm=5.0,  hab="terrestrial",grp="Mammals"),
    "Otariidae":         dict(aq=5,dr=5,bm=80.0, hab="aquatic",    grp="Mammals"),
    "Phocidae":          dict(aq=5,dr=5,bm=120., hab="aquatic",    grp="Mammals"),
    "Tapiridae":         dict(aq=4,dr=5,bm=220., hab="terrestrial",grp="Mammals"),
    "Equidae":           dict(aq=2,dr=5,bm=350., hab="terrestrial",grp="Mammals"),
    "Cervidae":          dict(aq=2,dr=4,bm=80.0, hab="terrestrial",grp="Mammals"),
    "Bovidae":           dict(aq=2,dr=4,bm=150., hab="terrestrial",grp="Mammals"),
    "Antilocapridae":    dict(aq=1,dr=3,bm=52.0, hab="terrestrial",grp="Mammals"),
    "Tayassuidae":       dict(aq=3,dr=4,bm=28.0, hab="terrestrial",grp="Mammals"),
    "Camelidae":         dict(aq=1,dr=3,bm=75.0, hab="terrestrial",grp="Mammals"),
    "Suidae":            dict(aq=3,dr=5,bm=80.0, hab="terrestrial",grp="Mammals"),
    "Iniidae":           dict(aq=5,dr=5,bm=100., hab="aquatic",    grp="Mammals"),
    "Pontoporiidae":     dict(aq=5,dr=5,bm=35.0, hab="aquatic",    grp="Mammals"),
    "Delphinidae":       dict(aq=5,dr=5,bm=150., hab="aquatic",    grp="Mammals"),
    "Phocoenidae":       dict(aq=5,dr=5,bm=50.0, hab="aquatic",    grp="Mammals"),
    "Monodontidae":      dict(aq=5,dr=5,bm=600., hab="aquatic",    grp="Mammals"),
    "Ziphiidae":         dict(aq=5,dr=5,bm=800., hab="aquatic",    grp="Mammals"),
    "Physeteridae":      dict(aq=5,dr=5,bm=13000,hab="aquatic",    grp="Mammals"),
    "Kogiidae":          dict(aq=5,dr=5,bm=300., hab="aquatic",    grp="Mammals"),
    "Balaenidae":        dict(aq=5,dr=5,bm=60000,hab="aquatic",    grp="Mammals"),
    "Balaenopteridae":   dict(aq=5,dr=5,bm=30000,hab="aquatic",    grp="Mammals"),
    "Eschrichtiidae":    dict(aq=5,dr=5,bm=30000,hab="aquatic",    grp="Mammals"),
    "Trichechidae":      dict(aq=5,dr=5,bm=450., hab="aquatic",    grp="Mammals"),
    # ── BIRDS ────────────────────────────────────────────────────────────────
    "Anatidae":          dict(aq=5,dr=5,bm=1.2,  hab="aquatic",    grp="Birds"),
    "Podicipedidae":     dict(aq=5,dr=5,bm=0.4,  hab="aquatic",    grp="Birds"),
    "Ciconiidae":        dict(aq=4,dr=5,bm=3.5,  hab="aquatic",    grp="Birds"),
    "Ardeidae":          dict(aq=4,dr=5,bm=0.8,  hab="aquatic",    grp="Birds"),
    "Threskiornithidae": dict(aq=4,dr=5,bm=1.2,  hab="aquatic",    grp="Birds"),
    "Pelecanidae":       dict(aq=5,dr=5,bm=5.0,  hab="aquatic",    grp="Birds"),
    "Anhingidae":        dict(aq=5,dr=5,bm=1.3,  hab="aquatic",    grp="Birds"),
    "Phalacrocoracidae": dict(aq=5,dr=5,bm=1.5,  hab="aquatic",    grp="Birds"),
    "Rallidae":          dict(aq=4,dr=5,bm=0.15, hab="aquatic",    grp="Birds"),
    "Jacanidae":         dict(aq=5,dr=5,bm=0.1,  hab="aquatic",    grp="Birds"),
    "Charadriidae":      dict(aq=3,dr=4,bm=0.1,  hab="aquatic",    grp="Birds"),
    "Scolopacidae":      dict(aq=4,dr=5,bm=0.08, hab="aquatic",    grp="Birds"),
    "Laridae":           dict(aq=5,dr=5,bm=0.5,  hab="aquatic",    grp="Birds"),
    "Sternidae":         dict(aq=5,dr=5,bm=0.15, hab="aquatic",    grp="Birds"),
    "Rynchopidae":       dict(aq=5,dr=5,bm=0.3,  hab="aquatic",    grp="Birds"),
    "Alcedinidae":       dict(aq=5,dr=5,bm=0.06, hab="aquatic",    grp="Birds"),
    "Cerylidae":         dict(aq=5,dr=5,bm=0.12, hab="aquatic",    grp="Birds"),
    "Heliornithidae":    dict(aq=5,dr=5,bm=0.15, hab="aquatic",    grp="Birds"),
    "Eurypygidae":       dict(aq=4,dr=5,bm=0.22, hab="aquatic",    grp="Birds"),
    "Spheniscidae":      dict(aq=5,dr=5,bm=3.5,  hab="aquatic",    grp="Birds"),
    "Diomedeidae":       dict(aq=5,dr=5,bm=3.0,  hab="aquatic",    grp="Birds"),
    "Procellariidae":    dict(aq=5,dr=5,bm=0.4,  hab="aquatic",    grp="Birds"),
    "Hydrobatidae":      dict(aq=5,dr=5,bm=0.03, hab="aquatic",    grp="Birds"),
    "Sulidae":           dict(aq=5,dr=5,bm=1.5,  hab="aquatic",    grp="Birds"),
    "Fregatidae":        dict(aq=5,dr=5,bm=1.2,  hab="aquatic",    grp="Birds"),
    "Psophiidae":        dict(aq=3,dr=4,bm=1.3,  hab="terrestrial",grp="Birds"),
    "Aramidae":          dict(aq=4,dr=5,bm=1.1,  hab="aquatic",    grp="Birds"),
    "Accipitridae":      dict(aq=2,dr=3,bm=1.0,  hab="terrestrial",grp="Birds"),
    "Falconidae":        dict(aq=1,dr=2,bm=0.4,  hab="terrestrial",grp="Birds"),
    "Pandionidae":       dict(aq=5,dr=5,bm=1.6,  hab="aquatic",    grp="Birds"),
    "Cracidae":          dict(aq=2,dr=3,bm=2.5,  hab="terrestrial",grp="Birds"),
    "Tinamidae":         dict(aq=1,dr=3,bm=0.8,  hab="terrestrial",grp="Birds"),
    "Psittacidae":       dict(aq=1,dr=3,bm=0.3,  hab="terrestrial",grp="Birds"),
    "Trochilidae":       dict(aq=1,dr=2,bm=0.005,hab="terrestrial",grp="Birds"),
    "Ramphastidae":      dict(aq=1,dr=2,bm=0.3,  hab="terrestrial",grp="Birds"),
    "Picidae":           dict(aq=1,dr=2,bm=0.1,  hab="terrestrial",grp="Birds"),
    "Furnariidae":       dict(aq=2,dr=3,bm=0.02, hab="terrestrial",grp="Birds"),
    "Thamnophilidae":    dict(aq=1,dr=2,bm=0.02, hab="terrestrial",grp="Birds"),
    "Formicariidae":     dict(aq=1,dr=2,bm=0.04, hab="terrestrial",grp="Birds"),
    "Cotingidae":        dict(aq=1,dr=2,bm=0.08, hab="terrestrial",grp="Birds"),
    "Pipridae":          dict(aq=1,dr=2,bm=0.015,hab="terrestrial",grp="Birds"),
    "Tyrannidae":        dict(aq=2,dr=3,bm=0.02, hab="terrestrial",grp="Birds"),
    "Thraupidae":        dict(aq=1,dr=2,bm=0.02, hab="terrestrial",grp="Birds"),
    "Icteridae":         dict(aq=2,dr=3,bm=0.06, hab="terrestrial",grp="Birds"),
    "Parulidae":         dict(aq=1,dr=2,bm=0.01, hab="terrestrial",grp="Birds"),
    "Cardinalidae":      dict(aq=1,dr=2,bm=0.03, hab="terrestrial",grp="Birds"),
    # ── REPTILES ─────────────────────────────────────────────────────────────
    "Alligatoridae":     dict(aq=5,dr=5,bm=100., hab="aquatic",    grp="Reptiles"),
    "Crocodylidae":      dict(aq=5,dr=5,bm=200., hab="aquatic",    grp="Reptiles"),
    "Cheloniidae":       dict(aq=5,dr=5,bm=120., hab="aquatic",    grp="Reptiles"),
    "Dermochelyidae":    dict(aq=5,dr=5,bm=400., hab="aquatic",    grp="Reptiles"),
    "Kinosternidae":     dict(aq=5,dr=5,bm=0.3,  hab="aquatic",    grp="Reptiles"),
    "Emydidae":          dict(aq=4,dr=5,bm=0.5,  hab="aquatic",    grp="Reptiles"),
    "Chelidae":          dict(aq=5,dr=5,bm=1.0,  hab="aquatic",    grp="Reptiles"),
    "Podocnemididae":    dict(aq=5,dr=5,bm=5.0,  hab="aquatic",    grp="Reptiles"),
    "Testudinidae":      dict(aq=1,dr=3,bm=20.0, hab="terrestrial",grp="Reptiles"),
    "Boidae":            dict(aq=3,dr=4,bm=15.0, hab="terrestrial",grp="Reptiles"),
    "Eunectidae":        dict(aq=5,dr=5,bm=60.0, hab="aquatic",    grp="Reptiles"),
    "Corallidae":        dict(aq=1,dr=2,bm=0.1,  hab="terrestrial",grp="Reptiles"),
    "Colubridae":        dict(aq=2,dr=3,bm=0.2,  hab="terrestrial",grp="Reptiles"),
    "Dipsadidae":        dict(aq=2,dr=3,bm=0.15, hab="terrestrial",grp="Reptiles"),
    "Viperidae":         dict(aq=2,dr=3,bm=0.8,  hab="terrestrial",grp="Reptiles"),
    "Elapidae":          dict(aq=2,dr=3,bm=0.3,  hab="terrestrial",grp="Reptiles"),
    "Typhlopidae":       dict(aq=1,dr=1,bm=0.01, hab="terrestrial",grp="Reptiles"),
    "Iguanidae":         dict(aq=2,dr=3,bm=0.8,  hab="terrestrial",grp="Reptiles"),
    "Dactyloidae":       dict(aq=1,dr=2,bm=0.01, hab="terrestrial",grp="Reptiles"),
    "Gekkonidae":        dict(aq=1,dr=1,bm=0.01, hab="terrestrial",grp="Reptiles"),
    "Teiidae":           dict(aq=3,dr=4,bm=0.3,  hab="terrestrial",grp="Reptiles"),
    "Gymnophthalmidae":  dict(aq=2,dr=3,bm=0.01, hab="terrestrial",grp="Reptiles"),
    "Scincidae":         dict(aq=1,dr=2,bm=0.05, hab="terrestrial",grp="Reptiles"),
    "Tropiduridae":      dict(aq=1,dr=2,bm=0.04, hab="terrestrial",grp="Reptiles"),
    "Corytophanidae":    dict(aq=2,dr=3,bm=0.15, hab="terrestrial",grp="Reptiles"),
    "Phrynosomatidae":   dict(aq=1,dr=2,bm=0.04, hab="terrestrial",grp="Reptiles"),
    "Polychrotidae":     dict(aq=1,dr=2,bm=0.05, hab="terrestrial",grp="Reptiles"),
    "Natricidae":        dict(aq=4,dr=5,bm=0.1,  hab="aquatic",    grp="Reptiles"),
    # ── AMPHIBIANS ──────────────────────────────────────────────────────────
    # All amphibians shed eDNA in water (reproduction); aq reflects adult water use
    "Bufonidae":         dict(aq=4,dr=5,bm=0.05, hab="aquatic",    grp="Amphibians"),
    "Hylidae":           dict(aq=4,dr=5,bm=0.01, hab="aquatic",    grp="Amphibians"),
    "Leptodactylidae":   dict(aq=3,dr=4,bm=0.02, hab="terrestrial",grp="Amphibians"),
    "Strabomantidae":    dict(aq=2,dr=3,bm=0.01, hab="terrestrial",grp="Amphibians"),
    "Dendrobatidae":     dict(aq=3,dr=4,bm=0.003,hab="terrestrial",grp="Amphibians"),
    "Centrolenidae":     dict(aq=4,dr=5,bm=0.003,hab="aquatic",    grp="Amphibians"),
    "Pipidae":           dict(aq=5,dr=5,bm=0.06, hab="aquatic",    grp="Amphibians"),
    "Microhylidae":      dict(aq=3,dr=4,bm=0.005,hab="terrestrial",grp="Amphibians"),
    "Ranidae":           dict(aq=4,dr=5,bm=0.05, hab="aquatic",    grp="Amphibians"),
    "Craugastoridae":    dict(aq=2,dr=3,bm=0.008,hab="terrestrial",grp="Amphibians"),
    "Ceratophryidae":    dict(aq=4,dr=5,bm=0.08, hab="aquatic",    grp="Amphibians"),
    "Plethodontidae":    dict(aq=3,dr=4,bm=0.004,hab="aquatic",    grp="Amphibians"),
    "Ambystomatidae":    dict(aq=4,dr=5,bm=0.03, hab="aquatic",    grp="Amphibians"),
    "Salamandridae":     dict(aq=3,dr=4,bm=0.02, hab="aquatic",    grp="Amphibians"),
    "Sirenidae":         dict(aq=5,dr=5,bm=0.5,  hab="aquatic",    grp="Amphibians"),
    "Amphiumidae":       dict(aq=5,dr=5,bm=0.3,  hab="aquatic",    grp="Amphibians"),
    "Proteidae":         dict(aq=5,dr=5,bm=0.02, hab="aquatic",    grp="Amphibians"),
    "Rhinophrynidae":    dict(aq=3,dr=4,bm=0.05, hab="aquatic",    grp="Amphibians"),
    "Gymnophionidae":    dict(aq=3,dr=3,bm=0.02, hab="aquatic",    grp="Amphibians"),
    "Caeciliidae":       dict(aq=2,dr=3,bm=0.05, hab="terrestrial",grp="Amphibians"),
    "Typhlonectidae":    dict(aq=5,dr=5,bm=0.1,  hab="aquatic",    grp="Amphibians"),
    # ── FISH (freshwater only — all aq=5) ───────────────────────────────────
    "Characidae":        dict(aq=5,dr=5,bm=0.05, hab="aquatic",    grp="Fish"),
    "Serrasalmidae":     dict(aq=5,dr=5,bm=1.5,  hab="aquatic",    grp="Fish"),
    "Prochilodontidae":  dict(aq=5,dr=5,bm=2.0,  hab="aquatic",    grp="Fish"),
    "Curimatidae":       dict(aq=5,dr=5,bm=0.3,  hab="aquatic",    grp="Fish"),
    "Anostomidae":       dict(aq=5,dr=5,bm=0.5,  hab="aquatic",    grp="Fish"),
    "Ctenoluciidae":     dict(aq=5,dr=5,bm=0.3,  hab="aquatic",    grp="Fish"),
    "Erythrinidae":      dict(aq=5,dr=5,bm=1.0,  hab="aquatic",    grp="Fish"),
    "Cichlidae":         dict(aq=5,dr=5,bm=0.3,  hab="aquatic",    grp="Fish"),
    "Loricariidae":      dict(aq=5,dr=5,bm=0.2,  hab="aquatic",    grp="Fish"),
    "Pimelodidae":       dict(aq=5,dr=5,bm=5.0,  hab="aquatic",    grp="Fish"),
    "Doradidae":         dict(aq=5,dr=5,bm=0.4,  hab="aquatic",    grp="Fish"),
    "Auchenipteridae":   dict(aq=5,dr=5,bm=0.2,  hab="aquatic",    grp="Fish"),
    "Pseudopimelodidae": dict(aq=5,dr=5,bm=0.5,  hab="aquatic",    grp="Fish"),
    "Callichthyidae":    dict(aq=5,dr=5,bm=0.03, hab="aquatic",    grp="Fish"),
    "Salmonidae":        dict(aq=5,dr=5,bm=1.5,  hab="aquatic",    grp="Fish"),
    "Catostomidae":      dict(aq=5,dr=5,bm=0.5,  hab="aquatic",    grp="Fish"),
    "Ictaluridae":       dict(aq=5,dr=5,bm=2.0,  hab="aquatic",    grp="Fish"),
    "Centrarchidae":     dict(aq=5,dr=5,bm=0.4,  hab="aquatic",    grp="Fish"),
    "Percidae":          dict(aq=5,dr=5,bm=0.3,  hab="aquatic",    grp="Fish"),
    "Cyprinidae":        dict(aq=5,dr=5,bm=0.2,  hab="aquatic",    grp="Fish"),
    "Poeciliidae":       dict(aq=5,dr=5,bm=0.005,hab="aquatic",    grp="Fish"),
    "Gymnotidae":        dict(aq=5,dr=5,bm=0.5,  hab="aquatic",    grp="Fish"),
    "Apteronotidae":     dict(aq=5,dr=5,bm=0.15, hab="aquatic",    grp="Fish"),
    "Sternopygidae":     dict(aq=5,dr=5,bm=0.1,  hab="aquatic",    grp="Fish"),
    "Hypopomidae":       dict(aq=5,dr=5,bm=0.05, hab="aquatic",    grp="Fish"),
    "Sciaenidae":        dict(aq=5,dr=5,bm=2.0,  hab="aquatic",    grp="Fish"),
    "Arapaimidae":       dict(aq=5,dr=5,bm=100., hab="aquatic",    grp="Fish"),
    "Osteoglossidae":    dict(aq=5,dr=5,bm=3.0,  hab="aquatic",    grp="Fish"),
    "Lepidosirenidae":   dict(aq=5,dr=5,bm=1.5,  hab="aquatic",    grp="Fish"),
    "Lepisosteidae":     dict(aq=5,dr=5,bm=5.0,  hab="aquatic",    grp="Fish"),
    "Amiidae":           dict(aq=5,dr=5,bm=3.0,  hab="aquatic",    grp="Fish"),
    "Polyodontidae":     dict(aq=5,dr=5,bm=30.0, hab="aquatic",    grp="Fish"),
    "Acipenseridae":     dict(aq=5,dr=5,bm=50.0, hab="aquatic",    grp="Fish"),
}

# ---------------------------------------------------------------------------
# SPECIES LIST  (order, family, sp, name_pt, name_en, iucn, region)
# ---------------------------------------------------------------------------
SPECIES = [
    # ════════════════════════════════════════════════════════════════════════
    # MAMMALS
    # ════════════════════════════════════════════════════════════════════════
    # Didelphimorphia
    ("Mammals","Didelphidae","Chironectes minimus","Cuíca-d'água","Water Opossum","LC","South America, Central America"),
    ("Mammals","Didelphidae","Didelphis albiventris","Gambá-de-orelha-branca","White-eared Opossum","LC","South America"),
    ("Mammals","Didelphidae","Didelphis aurita","Gambá-de-orelha-preta","Big-eared Opossum","LC","Atlantic Forest, South America"),
    ("Mammals","Didelphidae","Didelphis marsupialis","Gambá","Common Opossum","LC","South America, Central America"),
    ("Mammals","Didelphidae","Didelphis virginiana","Gambá-da-virgínia","Virginia Opossum","LC","North America, Central America"),
    ("Mammals","Didelphidae","Lutreolina crassicaudata","Cuíca-de-cauda-grossa","Thick-tailed Opossum","LC","South America"),
    ("Mammals","Didelphidae","Metachirus nudicaudatus","Cuíca-de-quatro-olhos","Brown Four-eyed Opossum","LC","South America, Central America"),
    ("Mammals","Didelphidae","Marmosa murina","Marmosa","Murine Mouse Opossum","LC","South America"),
    ("Mammals","Didelphidae","Marmosa robinsoni","Marmosa-de-Robinson","Robinson's Mouse Opossum","LC","Central America, NW South America"),
    ("Mammals","Didelphidae","Monodelphis domestica","Cuíca-doméstica","Gray Short-tailed Opossum","LC","South America"),
    ("Mammals","Didelphidae","Philander opossum","Cuíca-de-quatro-olhos-cinza","Gray Four-eyed Opossum","LC","South America, Central America"),
    ("Mammals","Didelphidae","Thylamys elegans","Cuíca-elegante","Elegant Fat-tailed Mouse Opossum","LC","Chile, Argentina"),
    ("Mammals","Didelphidae","Thylamys karimii","Cuíca-de-Karimi","Karimi's Fat-tailed Mouse Opossum","LC","Cerrado"),
    ("Mammals","Didelphidae","Lestodelphys halli","Cuíca-patagônica","Patagonian Opossum","NT","Patagonia"),
    ("Mammals","Microbiotheriidae","Dromiciops gliroides","Monito-del-monte","Monito del Monte","NT","Chile, Argentina"),
    # Cingulata
    ("Mammals","Dasypodidae","Dasypus novemcinctus","Tatu-galinha","Nine-banded Armadillo","LC","Americas"),
    ("Mammals","Dasypodidae","Dasypus septemcinctus","Tatu-de-sete-cinturas","Brazilian Lesser Long-nosed Armadillo","LC","South America"),
    ("Mammals","Dasypodidae","Dasypus hybridus","Tatu-mulita-do-sul","Southern Long-nosed Armadillo","NT","South America"),
    ("Mammals","Chlamyphoridae","Euphractus sexcinctus","Tatu-peba","Six-banded Armadillo","LC","South America"),
    ("Mammals","Chlamyphoridae","Priodontes maximus","Tatu-canastra","Giant Armadillo","VU","South America"),
    ("Mammals","Chlamyphoridae","Tolypeutes matacus","Tatu-bola","Southern Three-banded Armadillo","NT","South America"),
    ("Mammals","Chlamyphoridae","Tolypeutes tricinctus","Tatu-bola-do-nordeste","Brazilian Three-banded Armadillo","VU","Cerrado, Caatinga"),
    ("Mammals","Chlamyphoridae","Cabassous tatouay","Tatu-de-rabo-nu","Greater Naked-tailed Armadillo","LC","South America"),
    ("Mammals","Chlamyphoridae","Cabassous unicinctus","Tatu-de-uma-cinta","Southern Naked-tailed Armadillo","LC","South America"),
    ("Mammals","Chlamyphoridae","Zaedyus pichiy","Pichi","Pichi","NT","Patagonia"),
    # Pilosa
    ("Mammals","Myrmecophagidae","Myrmecophaga tridactyla","Tamanduá-bandeira","Giant Anteater","VU","South America"),
    ("Mammals","Myrmecophagidae","Tamandua tetradactyla","Tamanduá-mirim","Southern Tamandua","LC","South America"),
    ("Mammals","Myrmecophagidae","Tamandua mexicana","Tamanduá-do-norte","Northern Tamandua","LC","Central America, Mexico"),
    ("Mammals","Bradypodidae","Bradypus variegatus","Preguiça-comum","Brown-throated Sloth","LC","South America, Central America"),
    ("Mammals","Bradypodidae","Bradypus tridactylus","Preguiça-de-bentinho","Pale-throated Sloth","LC","South America"),
    ("Mammals","Bradypodidae","Bradypus torquatus","Preguiça-de-coleira","Maned Three-toed Sloth","VU","Atlantic Forest"),
    ("Mammals","Bradypodidae","Bradypus pygmaeus","Preguiça-anã","Pygmy Three-toed Sloth","CR","Panama (Isla Escudo)"),
    ("Mammals","Megalonychidae","Choloepus didactylus","Preguiça-de-dois-dedos","Southern Two-toed Sloth","LC","South America"),
    ("Mammals","Megalonychidae","Choloepus hoffmanni","Preguiça-de-Hoffmann","Hoffmann's Two-toed Sloth","LC","Central America, NW South America"),
    # Primates
    ("Mammals","Callitrichidae","Callithrix jacchus","Sagui-comum","Common Marmoset","LC","Caatinga, Cerrado"),
    ("Mammals","Callitrichidae","Callithrix penicillata","Mico-estrela","Black-tufted Marmoset","LC","Cerrado"),
    ("Mammals","Callitrichidae","Callithrix aurita","Sagui-da-serra-escuro","Buffy-tufted Marmoset","CR","Atlantic Forest"),
    ("Mammals","Callitrichidae","Leontopithecus rosalia","Mico-leão-dourado","Golden Lion Tamarin","EN","Atlantic Forest"),
    ("Mammals","Callitrichidae","Leontopithecus chrysomelas","Mico-leão-de-cara-dourada","Golden-headed Lion Tamarin","EN","Atlantic Forest"),
    ("Mammals","Callitrichidae","Leontopithecus chrysopygus","Mico-leão-preto","Black Lion Tamarin","EN","Atlantic Forest"),
    ("Mammals","Callitrichidae","Leontopithecus caissara","Mico-leão-da-cara-preta","Black-faced Lion Tamarin","CR","Atlantic Forest"),
    ("Mammals","Callitrichidae","Saguinus midas","Sagui-de-mão-dourada","Golden-handed Tamarin","LC","Amazon, Guiana"),
    ("Mammals","Callitrichidae","Saguinus bicolor","Sauim-de-coleira","Pied Tamarin","EN","Amazon (Manaus)"),
    ("Mammals","Callitrichidae","Saguinus niger","Sagui-preto","Black Tamarin","LC","Amazon"),
    ("Mammals","Callitrichidae","Saguinus imperator","Sagui-de-bigode-branco","Emperor Tamarin","LC","Amazon"),
    ("Mammals","Callitrichidae","Oedipomidas oedipus","Sagui-da-cara-branca","Cotton-top Tamarin","CR","Colombia"),
    ("Mammals","Cebidae","Sapajus apella","Macaco-prego","Tufted Capuchin","LC","South America"),
    ("Mammals","Cebidae","Sapajus libidinosus","Macaco-prego-do-cerrado","Bearded Capuchin","LC","Cerrado, Caatinga"),
    ("Mammals","Cebidae","Sapajus nigritus","Macaco-prego-preto","Black-horned Capuchin","NT","Atlantic Forest"),
    ("Mammals","Cebidae","Sapajus xanthosternos","Macaco-prego-de-peito-amarelo","Yellow-breasted Capuchin","CR","Atlantic Forest"),
    ("Mammals","Cebidae","Sapajus flavius","Macaco-prego-galego","Blond Capuchin","CR","Atlantic Forest"),
    ("Mammals","Cebidae","Sapajus robustus","Macaco-prego-robusto","Crested Capuchin","EN","Atlantic Forest"),
    ("Mammals","Cebidae","Cebus capucinus","Macaco-prego-de-cara-branca","White-faced Capuchin","LC","Central America, NW South America"),
    ("Mammals","Cebidae","Saimiri sciureus","Macaco-de-cheiro","Common Squirrel Monkey","LC","Amazon"),
    ("Mammals","Cebidae","Saimiri boliviensis","Macaco-de-cheiro-boliviano","Bolivian Squirrel Monkey","LC","Amazon"),
    ("Mammals","Cebidae","Saimiri oerstedii","Macaco-de-cheiro-da-costa-rica","Red-backed Squirrel Monkey","EN","Costa Rica, Panama"),
    ("Mammals","Aotidae","Aotus azarae","Macaco-da-noite","Azara's Night Monkey","LC","South America"),
    ("Mammals","Aotidae","Aotus trivirgatus","Macaco-da-noite-de-três-listras","Three-striped Night Monkey","LC","Amazon"),
    ("Mammals","Pitheciidae","Cacajao calvus","Uakari-branco","Bald Uakari","VU","Amazon"),
    ("Mammals","Pitheciidae","Cacajao melanocephalus","Uakari-preto","Black-headed Uakari","LC","Amazon"),
    ("Mammals","Pitheciidae","Chiropotes satanas","Cuxiú-preto-do-sul","Black Bearded Saki","CR","Amazon"),
    ("Mammals","Pitheciidae","Chiropotes albinasus","Cuxiú-de-nariz-branco","White-nosed Bearded Saki","VU","Amazon"),
    ("Mammals","Pitheciidae","Pithecia pithecia","Parauacu-branco","White-faced Saki","LC","Amazon, Guiana"),
    ("Mammals","Atelidae","Alouatta caraya","Bugio-preto","Black Howler Monkey","LC","South America"),
    ("Mammals","Atelidae","Alouatta guariba","Bugio-ruivo","Brown Howler","VU","Atlantic Forest"),
    ("Mammals","Atelidae","Alouatta seniculus","Bugio-vermelho","Venezuelan Red Howler","LC","South America"),
    ("Mammals","Atelidae","Alouatta palliata","Bugio-da-manta","Mantled Howler","LC","Central America, NW South America"),
    ("Mammals","Atelidae","Alouatta pigra","Bugio-de-Yucatán","Mexican Black Howler","EN","Yucatan, Guatemala, Belize"),
    ("Mammals","Atelidae","Alouatta belzebul","Bugio-de-mãos-vermelhas","Red-handed Howler","VU","Amazon"),
    ("Mammals","Atelidae","Ateles chamek","Macaco-aranha-preto","Black-faced Spider Monkey","EN","Amazon"),
    ("Mammals","Atelidae","Ateles geoffroyi","Macaco-aranha-de-Geoffroy","Geoffroy's Spider Monkey","EN","Central America, Mexico"),
    ("Mammals","Atelidae","Ateles paniscus","Macaco-aranha-vermelho","Red-faced Spider Monkey","VU","Amazon, Guiana"),
    ("Mammals","Atelidae","Ateles belzebuth","Macaco-aranha-de-barriga-branca","White-bellied Spider Monkey","EN","Amazon"),
    ("Mammals","Atelidae","Brachyteles arachnoides","Muriqui-do-sul","Southern Muriqui","CR","Atlantic Forest"),
    ("Mammals","Atelidae","Brachyteles hypoxanthus","Muriqui-do-norte","Northern Muriqui","CR","Atlantic Forest"),
    ("Mammals","Atelidae","Lagothrix lagothricha","Barrigudo-comum","Common Woolly Monkey","VU","Amazon"),
    ("Mammals","Atelidae","Oreonax flavicauda","Macaco-de-cauda-amarela","Yellow-tailed Woolly Monkey","CR","Peru"),
    # Rodentia
    ("Mammals","Caviidae","Hydrochoerus hydrochaeris","Capivara","Capybara","LC","South America"),
    ("Mammals","Caviidae","Hydrochoerus isthmius","Capivara-do-panamá","Lesser Capybara","LC","Panama, Colombia, Venezuela"),
    ("Mammals","Caviidae","Cavia aperea","Preá","Brazilian Guinea Pig","LC","South America"),
    ("Mammals","Caviidae","Kerodon rupestris","Mocó","Rock Cavy","NT","Caatinga"),
    ("Mammals","Caviidae","Dolichotis patagonum","Mara-patagônica","Patagonian Mara","NT","Patagonia"),
    ("Mammals","Cuniculidae","Cuniculus paca","Paca","Lowland Paca","LC","South America, Central America"),
    ("Mammals","Cuniculidae","Cuniculus taczanowskii","Paca-da-montanha","Mountain Paca","LC","Andes"),
    ("Mammals","Dasyproctidae","Dasyprocta azarae","Cutia","Azara's Agouti","LC","South America"),
    ("Mammals","Dasyproctidae","Dasyprocta leporina","Cutia-de-rabo-branco","Red-rumped Agouti","LC","South America"),
    ("Mammals","Dasyproctidae","Dasyprocta punctata","Cutia-centroamericana","Central American Agouti","LC","Central America, NW South America"),
    ("Mammals","Dasyproctidae","Dasyprocta prymnolopha","Cutia-de-rabo-preto","Black-rumped Agouti","LC","Caatinga"),
    ("Mammals","Dasyproctidae","Dasyprocta mexicana","Cutia-mexicana","Mexican Agouti","EN","Mexico"),
    ("Mammals","Dasyproctidae","Myoprocta acouchy","Acuxi-vermelho","Red Acouchy","LC","Amazon, Guiana"),
    ("Mammals","Dinomyidae","Dinomys branickii","Pacarana","Pacarana","VU","Andes"),
    ("Mammals","Myocastoridae","Myocastor coypus","Ratão-do-banhado","Coypu","LC","South America"),
    ("Mammals","Castoridae","Castor canadensis","Castor-americano","American Beaver","LC","North America"),
    ("Mammals","Erethizontidae","Coendou prehensilis","Ouriço-caixeiro","Brazilian Porcupine","LC","South America"),
    ("Mammals","Erethizontidae","Erethizon dorsatum","Ouriço-do-norte","North American Porcupine","LC","North America"),
    ("Mammals","Cricetidae","Hydrochoerus hydrochaeris","Capivara","Capybara","LC","South America"),
    ("Mammals","Cricetidae","Nectomys squamipes","Rato-d'água","South American Water Rat","LC","South America"),
    ("Mammals","Cricetidae","Nectomys rattus","Rato-d'água-pequeno","Black-footed Water Rat","LC","Amazon"),
    ("Mammals","Cricetidae","Holochilus brasiliensis","Rato-d'água-do-sul","Brown Water Rat","LC","South America"),
    ("Mammals","Cricetidae","Holochilus sciureus","Rato-d'água-amazônico","Amazon Water Rat","LC","Amazon"),
    ("Mammals","Cricetidae","Ondatra zibethicus","Rato-almiscarado","Muskrat","LC","North America"),
    ("Mammals","Cricetidae","Oryzomys palustris","Rato-dos-pântanos","Marsh Rice Rat","LC","North America"),
    ("Mammals","Sciuridae","Sciurus carolinensis","Esquilo-cinzento","Eastern Gray Squirrel","LC","North America"),
    ("Mammals","Sciuridae","Sciurus granatensis","Esquilo-de-Granada","Red-tailed Squirrel","LC","South America, Central America"),
    ("Mammals","Sciuridae","Sciurus igniventris","Esquilo-vermelho-amazônico","Northern Amazon Red Squirrel","LC","Amazon"),
    ("Mammals","Sciuridae","Tamiasciurus hudsonicus","Esquilo-vermelho-americano","American Red Squirrel","LC","North America"),
    ("Mammals","Leporidae","Sylvilagus brasiliensis","Tapiti","Tapeti","LC","South America, Central America"),
    ("Mammals","Leporidae","Sylvilagus floridanus","Coelho-da-flórida","Eastern Cottontail","LC","Americas"),
    ("Mammals","Leporidae","Sylvilagus aquaticus","Coelho-aquático","Swamp Rabbit","LC","North America"),
    ("Mammals","Leporidae","Sylvilagus palustris","Coelho-dos-pântanos","Marsh Rabbit","LC","North America"),
    ("Mammals","Leporidae","Lepus americanus","Lebre-americana","Snowshoe Hare","LC","North America"),
    ("Mammals","Leporidae","Lepus californicus","Lebre-da-califórnia","Black-tailed Jackrabbit","LC","North America"),
    ("Mammals","Leporidae","Romerolagus diazi","Coelho-vulcão","Volcano Rabbit","EN","Mexico"),
    ("Mammals","Ochotonidae","Ochotona princeps","Pika-americano","American Pika","LC","North America"),
    # Eulipotyphla
    ("Mammals","Soricidae","Sorex cinereus","Musaranho-mascarado","Masked Shrew","LC","North America"),
    ("Mammals","Soricidae","Sorex palustris","Musaranho-aquático","American Water Shrew","LC","North America"),
    ("Mammals","Soricidae","Cryptotis parva","Musaranho-de-orelhas-pequenas","North American Least Shrew","LC","North America, Central America"),
    ("Mammals","Talpidae","Condylura cristata","Toupeira-de-nariz-estrelado","Star-nosed Mole","LC","North America"),
    ("Mammals","Talpidae","Scalopus aquaticus","Toupeira-americana","Eastern Mole","LC","North America"),
    # Chiroptera
    ("Mammals","Phyllostomidae","Artibeus jamaicensis","Morcego-fruteiro","Jamaican Fruit-eating Bat","LC","Central America, South America"),
    ("Mammals","Phyllostomidae","Artibeus lituratus","Morcego-da-figueira","Great Fruit-eating Bat","LC","South America, Central America"),
    ("Mammals","Phyllostomidae","Desmodus rotundus","Morcego-vampiro","Common Vampire Bat","LC","South America, Central America, Mexico"),
    ("Mammals","Phyllostomidae","Glossophaga soricina","Morcego-beija-flor","Pallas's Long-tongued Bat","LC","South America, Central America, Mexico"),
    ("Mammals","Noctilionidae","Noctilio leporinus","Morcego-pescador","Greater Bulldog Bat","LC","South America, Central America, Mexico"),
    ("Mammals","Noctilionidae","Noctilio albiventris","Morcego-pescador-pequeno","Lesser Bulldog Bat","LC","South America, Central America"),
    ("Mammals","Vespertilionidae","Myotis lucifugus","Morcego-de-pés-pequenos","Little Brown Bat","LC","North America"),
    ("Mammals","Vespertilionidae","Lasiurus borealis","Morcego-vermelho","Eastern Red Bat","LC","North America"),
    ("Mammals","Vespertilionidae","Eptesicus fuscus","Morcego-marrom","Big Brown Bat","LC","North America, Central America"),
    ("Mammals","Molossidae","Tadarida brasiliensis","Morcego-de-cauda-livre","Brazilian Free-tailed Bat","LC","Americas"),
    # Carnivora — Felidae
    ("Mammals","Felidae","Panthera onca","Onça-pintada","Jaguar","NT","South America, Central America, Mexico"),
    ("Mammals","Felidae","Puma concolor","Onça-parda","Puma","LC","Americas"),
    ("Mammals","Felidae","Leopardus pardalis","Jaguatirica","Ocelot","LC","Americas"),
    ("Mammals","Felidae","Leopardus wiedii","Gato-maracajá","Margay","NT","South America, Central America, Mexico"),
    ("Mammals","Felidae","Leopardus tigrinus","Gato-do-mato-pequeno","Northern Tiger Cat","VU","South America"),
    ("Mammals","Felidae","Leopardus guttulus","Gato-do-mato","Southern Tiger Cat","VU","Atlantic Forest, South America"),
    ("Mammals","Felidae","Leopardus geoffroyi","Gato-do-mato-grande","Geoffroy's Cat","LC","South America"),
    ("Mammals","Felidae","Leopardus colocola","Gato-palheiro","Pampas Cat","NT","South America"),
    ("Mammals","Felidae","Leopardus guigna","Gato-kodkod","Kodkod","VU","Chile, Argentina"),
    ("Mammals","Felidae","Leopardus jacobitus","Gato-andino","Andean Cat","EN","Andes"),
    ("Mammals","Felidae","Herpailurus yagouaroundi","Gato-mourisco","Jaguarundi","LC","Americas"),
    ("Mammals","Felidae","Lynx canadensis","Lince-do-canadá","Canada Lynx","LC","North America"),
    ("Mammals","Felidae","Lynx rufus","Lince-vermelho","Bobcat","LC","North America"),
    # Carnivora — Canidae
    ("Mammals","Canidae","Canis latrans","Coiote","Coyote","LC","North America, Central America"),
    ("Mammals","Canidae","Canis lupus","Lobo-cinzento","Gray Wolf","LC","North America"),
    ("Mammals","Canidae","Chrysocyon brachyurus","Lobo-guará","Maned Wolf","NT","South America (Cerrado, Pantanal)"),
    ("Mammals","Canidae","Cerdocyon thous","Cachorro-do-mato","Crab-eating Fox","LC","South America"),
    ("Mammals","Canidae","Lycalopex gymnocercus","Graxaim-do-campo","Pampas Fox","LC","South America"),
    ("Mammals","Canidae","Lycalopex culpaeus","Graxaim-grande","Culpeo","LC","South America (Andes, Patagonia)"),
    ("Mammals","Canidae","Lycalopex griseus","Raposa-cinza","South American Gray Fox","LC","South America (Patagonia, Chile, Argentina)"),
    ("Mammals","Canidae","Lycalopex vetulus","Raposa-do-campo","Hoary Fox","LC","Cerrado"),
    ("Mammals","Canidae","Lycalopex fulvipes","Raposa-de-Darwin","Darwin's Fox","EN","Chile"),
    ("Mammals","Canidae","Lycalopex sechurae","Raposa-de-Sechura","Sechuran Fox","NT","Peru, Ecuador"),
    ("Mammals","Canidae","Atelocynus microtis","Cachorro-de-orelha-curta","Short-eared Dog","NT","Amazon"),
    ("Mammals","Canidae","Speothos venaticus","Cachorro-vinagre","Bush Dog","NT","South America, Central America"),
    ("Mammals","Canidae","Urocyon cinereoargenteus","Raposa-cinza-americana","Gray Fox","LC","North America, Central America"),
    # Carnivora — Ursidae
    ("Mammals","Ursidae","Ursus americanus","Urso-negro-americano","American Black Bear","LC","North America"),
    ("Mammals","Ursidae","Ursus arctos","Urso-pardo","Brown Bear / Grizzly","LC","North America (Alaska, Canada, NW USA)"),
    ("Mammals","Ursidae","Tremarctos ornatus","Urso-de-óculos","Spectacled Bear","VU","Andes"),
    # Carnivora — Mustelidae
    ("Mammals","Mustelidae","Pteronura brasiliensis","Ariranha","Giant River Otter","EN","South America (Amazon, Pantanal, Orinoco)"),
    ("Mammals","Mustelidae","Lontra longicaudis","Lontra","Neotropical River Otter","DD","South America, Central America"),
    ("Mammals","Mustelidae","Lontra canadensis","Lontra-do-canadá","North American River Otter","LC","North America"),
    ("Mammals","Mustelidae","Lontra felina","Lontra-marinha","Marine Otter","EN","Pacific Coast South America"),
    ("Mammals","Mustelidae","Lontra provocax","Lontra-do-sul","Southern River Otter","EN","Chile, Argentina"),
    ("Mammals","Mustelidae","Neovison vison","Vison-americano","American Mink","LC","North America"),
    ("Mammals","Mustelidae","Mustela frenata","Doninha-de-rabo-longo","Long-tailed Weasel","LC","Americas"),
    ("Mammals","Mustelidae","Eira barbara","Irara","Tayra","LC","South America, Central America, Mexico"),
    ("Mammals","Mustelidae","Galictis vittata","Furão-grande","Greater Grison","LC","South America, Central America"),
    ("Mammals","Mustelidae","Galictis cuja","Furão-pequeno","Lesser Grison","LC","South America"),
    ("Mammals","Mustelidae","Taxidea taxus","Texugo-americano","American Badger","LC","North America"),
    ("Mammals","Mustelidae","Martes americana","Marta-americana","American Marten","LC","North America"),
    # Carnivora — Procyonidae
    ("Mammals","Procyonidae","Procyon lotor","Guaxinim","Raccoon","LC","North America, Central America"),
    ("Mammals","Procyonidae","Procyon cancrivorus","Guaxinim-do-sul","Crab-eating Raccoon","LC","South America, Central America"),
    ("Mammals","Procyonidae","Nasua nasua","Quati","South American Coati","LC","South America"),
    ("Mammals","Procyonidae","Nasua narica","Coatimundi","White-nosed Coati","LC","Central America, Mexico"),
    ("Mammals","Procyonidae","Potos flavus","Jupará","Kinkajou","LC","South America, Central America, Mexico"),
    ("Mammals","Procyonidae","Bassaricyon astutus","Olinguito","Olinguito","LC","Andes"),
    # Carnivora — Mephitidae
    ("Mammals","Mephitidae","Mephitis mephitis","Gambá-listrado","Striped Skunk","LC","North America"),
    ("Mammals","Mephitidae","Conepatus chinga","Zorrilho","Molina's Hog-nosed Skunk","LC","South America"),
    ("Mammals","Mephitidae","Conepatus semistriatus","Jaritataca","Striped Hog-nosed Skunk","LC","Central America, South America"),
    # Carnivora — Pinnipeds
    ("Mammals","Otariidae","Arctocephalus australis","Lobo-marinho-do-sul","South American Fur Seal","LC","South America coast"),
    ("Mammals","Otariidae","Otaria flavescens","Leão-marinho-do-sul","South American Sea Lion","LC","South America coast"),
    ("Mammals","Otariidae","Zalophus californianus","Leão-marinho-da-califórnia","California Sea Lion","LC","North America coast"),
    ("Mammals","Otariidae","Callorhinus ursinus","Lobo-marinho-do-norte","Northern Fur Seal","VU","North Pacific"),
    ("Mammals","Otariidae","Eumetopias jubatus","Leão-marinho-de-Steller","Steller Sea Lion","NT","North Pacific"),
    ("Mammals","Phocidae","Phoca vitulina","Foca-comum","Harbor Seal","LC","North America coast"),
    ("Mammals","Phocidae","Mirounga angustirostris","Elefante-marinho-do-norte","Northern Elephant Seal","LC","North America coast"),
    ("Mammals","Phocidae","Mirounga leonina","Elefante-marinho-do-sul","Southern Elephant Seal","LC","Sub-Antarctic Americas coast"),
    ("Mammals","Phocidae","Leptonychotes weddellii","Foca-de-Weddell","Weddell Seal","LC","Sub-Antarctic Americas coast"),
    # Perissodactyla
    ("Mammals","Tapiridae","Tapirus terrestris","Anta","South American Tapir","VU","South America"),
    ("Mammals","Tapiridae","Tapirus bairdii","Anta-de-Baird","Baird's Tapir","EN","Central America, Mexico"),
    ("Mammals","Tapiridae","Tapirus pinchaque","Anta-das-montanhas","Mountain Tapir","EN","Andes"),
    ("Mammals","Tapiridae","Tapirus kabomani","Anta-kabomani","Kobomani Tapir","VU","Amazon, Cerrado"),
    ("Mammals","Equidae","Equus caballus","Cavalo-asselvajado","Feral Horse","LC","Americas (feral)"),
    # Artiodactyla — terrestrial
    ("Mammals","Cervidae","Blastocerus dichotomus","Cervo-do-pantanal","Marsh Deer","VU","South America (Pantanal, Cerrado, Pampa)"),
    ("Mammals","Cervidae","Mazama americana","Veado-mateiro","Red Brocket","DD","South America, Central America"),
    ("Mammals","Cervidae","Mazama gouazoubira","Veado-catingueiro","Gray Brocket","LC","South America"),
    ("Mammals","Cervidae","Mazama nemorivaga","Veado-da-amazônia","Amazonian Brocket","LC","Amazon"),
    ("Mammals","Cervidae","Mazama bororo","Veado-bororó","São Paulo Brocket","EN","Atlantic Forest"),
    ("Mammals","Cervidae","Ozotoceros bezoarticus","Veado-campeiro","Pampas Deer","NT","South America (Cerrado, Pampa, Pantanal)"),
    ("Mammals","Cervidae","Odocoileus virginianus","Veado-de-cauda-branca","White-tailed Deer","LC","Americas"),
    ("Mammals","Cervidae","Odocoileus hemionus","Veado-de-cauda-preta","Mule Deer","LC","North America"),
    ("Mammals","Cervidae","Alces alces","Alce","Moose","LC","North America (Canada, Alaska, N USA)"),
    ("Mammals","Cervidae","Rangifer tarandus","Caribu","Caribou","VU","North America (Canada, Alaska)"),
    ("Mammals","Cervidae","Cervus canadensis","Wapiti","Elk","LC","North America"),
    ("Mammals","Cervidae","Pudu puda","Pudú-do-sul","Southern Pudu","VU","Chile, Argentina"),
    ("Mammals","Cervidae","Pudu mephistophiles","Pudú-do-norte","Northern Pudu","VU","Andes"),
    ("Mammals","Cervidae","Hippocamelus bisulcus","Huemul","South Andean Deer","EN","Chile, Argentina"),
    ("Mammals","Cervidae","Hippocamelus antisensis","Taruca","Taruca","VU","Andes"),
    ("Mammals","Bovidae","Bison bison","Bisão-americano","American Bison","NT","North America"),
    ("Mammals","Bovidae","Ovis canadensis","Carneiro-das-rochosas","Bighorn Sheep","LC","North America"),
    ("Mammals","Bovidae","Oreamnos americanus","Cabra-das-rochosas","Mountain Goat","LC","North America"),
    ("Mammals","Bovidae","Ovibos moschatus","Boi-almiscarado","Musk Ox","LC","Arctic North America"),
    ("Mammals","Bovidae","Bos taurus","Bovino-asselvajado","Feral Cattle","LC","Americas (feral)"),
    ("Mammals","Antilocapridae","Antilocapra americana","Antílope-americano","Pronghorn","LC","North America"),
    ("Mammals","Tayassuidae","Pecari tajacu","Cateto","Collared Peccary","LC","Americas"),
    ("Mammals","Tayassuidae","Tayassu pecari","Queixada","White-lipped Peccary","VU","South America, Central America"),
    ("Mammals","Tayassuidae","Catagonus wagneri","Queixada-do-chaco","Chacoan Peccary","EN","Chaco"),
    ("Mammals","Camelidae","Vicugna vicugna","Vicunha","Vicuña","LC","Andes"),
    ("Mammals","Camelidae","Lama guanicoe","Guanaco","Guanaco","LC","South America (Andes, Patagonia)"),
    ("Mammals","Suidae","Sus scrofa","Javali-europeu","Wild Boar (invasive)","LC","Americas (invasive)"),
    # Artiodactyla — cetaceans
    ("Mammals","Iniidae","Inia geoffrensis","Boto-vermelho","Amazon River Dolphin","EN","Amazon, Orinoco"),
    ("Mammals","Iniidae","Inia araguaiaensis","Boto-do-araguaia","Araguaian River Dolphin","EN","Araguaia, Tocantins"),
    ("Mammals","Iniidae","Inia boliviensis","Boto-boliviano","Bolivian River Dolphin","DD","Bolivia"),
    ("Mammals","Pontoporiidae","Pontoporia blainvillei","Toninha","Franciscana","VU","Atlantic coast South America"),
    ("Mammals","Delphinidae","Sotalia fluviatilis","Tucuxi","Tucuxi","EN","Amazon, Orinoco"),
    ("Mammals","Delphinidae","Sotalia guianensis","Boto-cinza","Guiana Dolphin","NT","Atlantic coast South America"),
    ("Mammals","Delphinidae","Tursiops truncatus","Golfinho-nariz-de-garrafa","Common Bottlenose Dolphin","LC","Americas coast"),
    ("Mammals","Delphinidae","Delphinus delphis","Golfinho-comum","Common Dolphin","LC","Americas coast"),
    ("Mammals","Delphinidae","Orcinus orca","Orca","Killer Whale","LC","Americas coast"),
    ("Mammals","Delphinidae","Stenella longirostris","Golfinho-girador","Spinner Dolphin","LC","Americas coast"),
    ("Mammals","Delphinidae","Globicephala macrorhynchus","Baleia-piloto","Short-finned Pilot Whale","LC","Americas coast"),
    ("Mammals","Phocoenidae","Phocoena phocoena","Boto-anão","Harbor Porpoise","LC","North Atlantic"),
    ("Mammals","Phocoenidae","Phocoena spinipinnis","Boto-espinhoso","Burmeister's Porpoise","NT","South America coast"),
    ("Mammals","Phocoenidae","Phocoena sinus","Vaquita","Vaquita","CR","Gulf of California"),
    ("Mammals","Monodontidae","Delphinapterus leucas","Beluga","Beluga","LC","Arctic Americas"),
    ("Mammals","Monodontidae","Monodon monoceros","Narval","Narwhal","LC","Arctic Americas"),
    ("Mammals","Physeteridae","Physeter macrocephalus","Cachalote","Sperm Whale","VU","Americas coast"),
    ("Mammals","Balaenidae","Eubalaena glacialis","Baleia-franca-do-norte","North Atlantic Right Whale","CR","North Atlantic"),
    ("Mammals","Balaenidae","Eubalaena australis","Baleia-franca-do-sul","Southern Right Whale","LC","South America coast"),
    ("Mammals","Balaenopteridae","Megaptera novaeangliae","Baleia-jubarte","Humpback Whale","LC","Americas coast"),
    ("Mammals","Balaenopteridae","Balaenoptera musculus","Baleia-azul","Blue Whale","EN","Americas coast"),
    ("Mammals","Balaenopteridae","Balaenoptera physalus","Baleia-fin","Fin Whale","VU","Americas coast"),
    ("Mammals","Balaenopteridae","Balaenoptera acutorostrata","Baleia-minke","Common Minke Whale","LC","Americas coast"),
    ("Mammals","Eschrichtiidae","Eschrichtius robustus","Baleia-cinzenta","Gray Whale","LC","North Pacific"),
    # Sirenia
    ("Mammals","Trichechidae","Trichechus inunguis","Peixe-boi-da-Amazônia","Amazonian Manatee","VU","Amazon basin"),
    ("Mammals","Trichechidae","Trichechus manatus","Peixe-boi-marinho","West Indian Manatee","VU","Caribbean, Atlantic coast Americas"),

    # ════════════════════════════════════════════════════════════════════════
    # BIRDS
    # ════════════════════════════════════════════════════════════════════════
    # Anatidae — ducks, geese, swans
    ("Birds","Anatidae","Cairina moschata","Pato-do-mato","Muscovy Duck","LC","South America, Central America, Mexico"),
    ("Birds","Anatidae","Dendrocygna viduata","Marreca-irerê","White-faced Whistling-Duck","LC","South America"),
    ("Birds","Anatidae","Dendrocygna autumnalis","Marreca-cabocla","Black-bellied Whistling-Duck","LC","Americas"),
    ("Birds","Anatidae","Anas platyrhynchos","Pato-real","Mallard","LC","North America"),
    ("Birds","Anatidae","Anas georgica","Marreca-parda","Yellow-billed Pintail","LC","South America"),
    ("Birds","Anatidae","Spatula cyanoptera","Marreca-colorada","Cinnamon Teal","LC","Americas"),
    ("Birds","Anatidae","Netta peposaca","Pato-mergulhão","Rosy-billed Pochard","LC","South America"),
    ("Birds","Anatidae","Oxyura jamaicensis","Marreca-rabo-duro","Ruddy Duck","LC","Americas"),
    ("Birds","Anatidae","Branta canadensis","Ganso-do-canadá","Canada Goose","LC","North America"),
    ("Birds","Anatidae","Cygnus columbianus","Cisne-pequeno","Tundra Swan","LC","North America"),
    ("Birds","Anatidae","Merganetta armata","Pato-torrent","Torrent Duck","LC","Andes"),
    ("Birds","Anatidae","Anhima cornuta","Anhuma","Horned Screamer","LC","South America (Amazon, Pantanal)"),
    ("Birds","Anatidae","Chauna torquata","Tachã","Southern Screamer","LC","South America (Pampa, Pantanal)"),
    # Podicipedidae
    ("Birds","Podicipedidae","Podilymbus podiceps","Mergulhão-caçador","Pied-billed Grebe","LC","Americas"),
    ("Birds","Podicipedidae","Podiceps major","Mergulhão-grande","Great Grebe","LC","South America"),
    ("Birds","Podicipedidae","Rollandia rolland","Mergulhão-de-orelha-branca","White-tufted Grebe","LC","South America"),
    # Ardeidae
    ("Birds","Ardeidae","Ardea cocoi","Garça-moura","Cocoi Heron","LC","South America"),
    ("Birds","Ardeidae","Ardea alba","Garça-branca-grande","Great Egret","LC","Americas"),
    ("Birds","Ardeidae","Egretta thula","Garça-branca-pequena","Snowy Egret","LC","Americas"),
    ("Birds","Ardeidae","Egretta caerulea","Garça-azul","Little Blue Heron","LC","Americas"),
    ("Birds","Ardeidae","Bubulcus ibis","Garça-vaqueira","Cattle Egret","LC","Americas"),
    ("Birds","Ardeidae","Butorides striata","Socozinho","Striated Heron","LC","South America"),
    ("Birds","Ardeidae","Nycticorax nycticorax","Savacu","Black-crowned Night-Heron","LC","Americas"),
    ("Birds","Ardeidae","Tigrisoma lineatum","Socó-boi","Rufescent Tiger-Heron","LC","South America"),
    ("Birds","Ardeidae","Cochlearius cochlearius","Arapapá","Boat-billed Heron","LC","South America, Central America, Mexico"),
    # Threskiornithidae
    ("Birds","Threskiornithidae","Eudocimus ruber","Guará","Scarlet Ibis","LC","South America (coast, llanos)"),
    ("Birds","Threskiornithidae","Phimosus infuscatus","Tapicuru","Bare-faced Ibis","LC","South America"),
    ("Birds","Threskiornithidae","Mesembrinibis cayennensis","Coró-coró","Green Ibis","LC","South America"),
    ("Birds","Threskiornithidae","Theristicus caudatus","Curicaca","Buff-necked Ibis","LC","South America"),
    ("Birds","Threskiornithidae","Platalea ajaja","Colhereiro","Roseate Spoonbill","LC","Americas"),
    # Ciconiidae
    ("Birds","Ciconiidae","Jabiru mycteria","Jaburu","Jabiru","LC","South America, Central America"),
    ("Birds","Ciconiidae","Mycteria americana","Cabeça-seca","Wood Stork","LC","Americas"),
    # Pelecanidae
    ("Birds","Pelecanidae","Pelecanus occidentalis","Pelicano-pardo","Brown Pelican","LC","Americas coast"),
    ("Birds","Pelecanidae","Pelecanus erythrorhynchos","Pelicano-branco","American White Pelican","LC","North America"),
    ("Birds","Pelecanidae","Pelecanus thagus","Pelicano-peruano","Peruvian Pelican","NT","Pacific coast South America"),
    # Phalacrocoracidae
    ("Birds","Phalacrocoracidae","Nannopterum brasilianus","Biguá","Neotropic Cormorant","LC","Americas"),
    ("Birds","Phalacrocoracidae","Phalacrocorax auritus","Biguá-do-norte","Double-crested Cormorant","LC","North America"),
    # Anhingidae
    ("Birds","Anhingidae","Anhinga anhinga","Biguatinga","Anhinga","LC","Americas"),
    # Rallidae
    ("Birds","Rallidae","Aramides cajaneus","Saracura-três-potes","Grey-necked Wood Rail","LC","South America, Central America"),
    ("Birds","Rallidae","Gallinula galeata","Frango-d'água","Common Gallinule","LC","Americas"),
    ("Birds","Rallidae","Fulica leucoptera","Carqueja-de-bico-amarelo","White-winged Coot","LC","South America"),
    ("Birds","Rallidae","Fulica americana","Mergulhão-americano","American Coot","LC","Americas"),
    ("Birds","Rallidae","Heliornis fulica","Picaparra","Sungrebe","LC","South America, Central America"),
    # Jacanidae
    ("Birds","Jacanidae","Jacana jacana","Jaçanã","Wattled Jacana","LC","South America"),
    ("Birds","Jacanidae","Jacana spinosa","Jaçanã-do-norte","Northern Jacana","LC","Central America, Mexico"),
    # Charadriidae
    ("Birds","Charadriidae","Vanellus chilensis","Quero-quero","Southern Lapwing","LC","South America"),
    ("Birds","Charadriidae","Pluvialis dominica","Batuíra-do-campo","American Golden-Plover","LC","Americas"),
    # Laridae
    ("Birds","Laridae","Larus dominicanus","Gaivotão","Kelp Gull","LC","South America coast"),
    ("Birds","Laridae","Leucophaeus atricilla","Gaivota-de-cabeça-preta","Laughing Gull","LC","Americas"),
    # Alcedinidae / Cerylidae
    ("Birds","Alcedinidae","Megaceryle torquata","Martim-pescador-grande","Ringed Kingfisher","LC","Americas"),
    ("Birds","Alcedinidae","Megaceryle alcyon","Martim-pescador-americano","Belted Kingfisher","LC","North America, Central America"),
    ("Birds","Alcedinidae","Chloroceryle americana","Martim-pescador-pequeno","Green Kingfisher","LC","Americas"),
    ("Birds","Alcedinidae","Chloroceryle amazona","Martim-pescador-médio","Amazon Kingfisher","LC","South America, Central America"),
    # Spheniscidae
    ("Birds","Spheniscidae","Spheniscus magellanicus","Pinguim-de-Magalhães","Magellanic Penguin","LC","South America coast (Patagonia, Falklands)"),
    ("Birds","Spheniscidae","Spheniscus humboldti","Pinguim-de-Humboldt","Humboldt Penguin","VU","Pacific coast South America"),
    ("Birds","Spheniscidae","Spheniscus mendiculus","Pinguim-das-galápagos","Galapagos Penguin","EN","Galapagos"),
    ("Birds","Spheniscidae","Pygoscelis papua","Pinguim-de-penacho","Gentoo Penguin","LC","Sub-Antarctic Americas"),
    ("Birds","Spheniscidae","Aptenodytes patagonicus","Pinguim-rei","King Penguin","LC","Sub-Antarctic Americas"),
    # Pandionidae
    ("Birds","Pandionidae","Pandion haliaetus","Águia-pescadora","Osprey","LC","Americas"),
    # Aramidae
    ("Birds","Aramidae","Aramus guarauna","Carão","Limpkin","LC","South America, Central America, SE USA"),
    # Psophiidae
    ("Birds","Psophiidae","Psophia crepitans","Jacamim-de-costas-cinzentas","Grey-winged Trumpeter","LC","Amazon"),
    # Cracidae
    ("Birds","Cracidae","Crax blumenbachii","Mutum-do-nordeste","Red-billed Curassow","CR","Atlantic Forest"),
    ("Birds","Cracidae","Crax fasciolata","Mutum-de-penacho","Bare-faced Curassow","NT","South America"),
    ("Birds","Cracidae","Penelope superciliaris","Jacupemba","Rusty-margined Guan","LC","South America"),
    # Accipitridae
    ("Birds","Accipitridae","Harpia harpyja","Harpia","Harpy Eagle","VU","South America, Central America"),
    ("Birds","Accipitridae","Haliaeetus leucocephalus","Águia-de-cabeça-branca","Bald Eagle","LC","North America"),
    ("Birds","Accipitridae","Rostrhamus sociabilis","Gavião-caramujeiro","Snail Kite","LC","Americas"),
    # Psittacidae
    ("Birds","Psittacidae","Amazona amazonica","Curica","Orange-winged Amazon","LC","South America"),
    ("Birds","Psittacidae","Ara ararauna","Arara-canindé","Blue-and-yellow Macaw","LC","South America"),
    ("Birds","Psittacidae","Ara chloropterus","Arara-vermelha","Red-and-green Macaw","LC","South America, Central America"),
    ("Birds","Psittacidae","Ara macao","Arara-vermelha-grande","Scarlet Macaw","LC","South America, Central America, Mexico"),
    ("Birds","Psittacidae","Melopsittacus undulatus","Periquito-australiano","Budgerigar","LC","Americas (introduced)"),
    # Ramphastidae
    ("Birds","Ramphastidae","Ramphastos toco","Tucanuçu","Toco Toucan","LC","South America"),
    ("Birds","Ramphastidae","Ramphastos tucanus","Tucano-de-papo-branco","White-throated Toucan","LC","Amazon"),
    # Tyrannidae
    ("Birds","Tyrannidae","Fluvicola nengeta","Lavadeira-mascarada","Masked Water-Tyrant","LC","South America"),
    ("Birds","Tyrannidae","Fluvicola albiventer","Lavadeira-de-cara-branca","Black-backed Water-Tyrant","LC","South America"),
    ("Birds","Tyrannidae","Arundinicola leucocephala","Freirinha","White-headed Marsh Tyrant","LC","South America"),
    # Icteridae
    ("Birds","Icteridae","Chrysomus icterocephalus","Mariquita","Yellow-hooded Blackbird","LC","South America"),
    ("Birds","Icteridae","Agelasticus cyanopus","Carretão","Unicolored Blackbird","LC","South America"),
    ("Birds","Icteridae","Agelaius phoeniceus","Sargento-americano","Red-winged Blackbird","LC","North America"),

    # ════════════════════════════════════════════════════════════════════════
    # REPTILES
    # ════════════════════════════════════════════════════════════════════════
    # Alligatoridae — caimans
    ("Reptiles","Alligatoridae","Caiman crocodilus","Jacaré-tinga","Spectacled Caiman","LC","South America, Central America"),
    ("Reptiles","Alligatoridae","Caiman latirostris","Jacaré-de-papo-amarelo","Broad-snouted Caiman","LC","South America"),
    ("Reptiles","Alligatoridae","Caiman yacare","Jacaré-do-pantanal","Yacare Caiman","LC","South America (Pantanal, Cerrado)"),
    ("Reptiles","Alligatoridae","Melanosuchus niger","Jacaré-açu","Black Caiman","LC","Amazon basin"),
    ("Reptiles","Alligatoridae","Paleosuchus palpebrosus","Jacaré-paguá","Cuvier's Dwarf Caiman","LC","South America"),
    ("Reptiles","Alligatoridae","Paleosuchus trigonatus","Jacaré-coroa","Smooth-fronted Caiman","LC","Amazon basin"),
    ("Reptiles","Alligatoridae","Alligator mississippiensis","Aligátor-americano","American Alligator","LC","SE North America"),
    ("Reptiles","Alligatoridae","Alligator sinensis","Aligátor-chinês","Chinese Alligator","CR","Not Americas — exclude"),
    # Crocodylidae
    ("Reptiles","Crocodylidae","Crocodylus acutus","Crocodilo-americano","American Crocodile","VU","Central America, Mexico, Caribbean, NW South America"),
    ("Reptiles","Crocodylidae","Crocodylus rhombifer","Crocodilo-cubano","Cuban Crocodile","CR","Cuba"),
    ("Reptiles","Crocodylidae","Crocodylus moreletii","Crocodilo-de-Morelet","Morelet's Crocodile","LC","Mexico, Central America"),
    ("Reptiles","Crocodylidae","Crocodylus intermedius","Crocodilo-do-orinoco","Orinoco Crocodile","CR","Venezuela, Colombia"),
    # Sea turtles
    ("Reptiles","Cheloniidae","Chelonia mydas","Tartaruga-verde","Green Sea Turtle","EN","Americas coast"),
    ("Reptiles","Cheloniidae","Caretta caretta","Tartaruga-cabeçuda","Loggerhead Sea Turtle","VU","Americas coast"),
    ("Reptiles","Cheloniidae","Eretmochelys imbricata","Tartaruga-de-pente","Hawksbill Sea Turtle","CR","Americas coast"),
    ("Reptiles","Cheloniidae","Lepidochelys olivacea","Tartaruga-oliva","Olive Ridley Sea Turtle","VU","Americas coast"),
    ("Reptiles","Cheloniidae","Lepidochelys kempii","Tartaruga-de-Kemp","Kemp's Ridley Sea Turtle","CR","Gulf of Mexico, N Atlantic"),
    ("Reptiles","Dermochelyidae","Dermochelys coriacea","Tartaruga-de-couro","Leatherback Sea Turtle","VU","Americas coast"),
    # Freshwater turtles
    ("Reptiles","Podocnemididae","Podocnemis expansa","Tartaruga-da-amazônia","Giant South American River Turtle","VU","Amazon, Orinoco"),
    ("Reptiles","Podocnemididae","Podocnemis unifilis","Tracajá","Yellow-spotted River Turtle","VU","Amazon, Orinoco"),
    ("Reptiles","Podocnemididae","Podocnemis erythrocephala","Irapuca","Red-headed River Turtle","VU","Amazon, Negro"),
    ("Reptiles","Podocnemididae","Peltocephalus dumerilianus","Cabeçudo","Big-headed Amazon River Turtle","VU","Amazon basin"),
    ("Reptiles","Chelidae","Phrynops geoffroanus","Cágado-de-Geoffroy","Geoffroy's Side-necked Turtle","LC","South America"),
    ("Reptiles","Chelidae","Hydromedusa tectifera","Cágado-pescoçudo","South American Snake-necked Turtle","LC","South America"),
    ("Reptiles","Chelidae","Mesoclemmys gibba","Cágado-corcunda","Toad-headed Turtle","LC","Amazon basin"),
    ("Reptiles","Chelidae","Platemys platycephala","Aperema","Twist-necked Turtle","LC","Amazon, Guiana"),
    ("Reptiles","Emydidae","Trachemys dorbigni","Tigre-d'água","D'Orbigny's Slider","NT","South America"),
    ("Reptiles","Emydidae","Trachemys scripta","Tigre-d'água-americano","Pond Slider","LC","North America"),
    ("Reptiles","Emydidae","Chrysemys picta","Tartaruga-pintada","Painted Turtle","LC","North America"),
    ("Reptiles","Emydidae","Malaclemys terrapin","Diamondback Terrapin","Diamondback Terrapin","NT","North America coast"),
    ("Reptiles","Kinosternidae","Kinosternon scorpioides","Muçuã","Scorpion Mud Turtle","LC","South America, Central America, Mexico"),
    ("Reptiles","Kinosternidae","Sternotherus odoratus","Tartaruga-almiscarada","Common Musk Turtle","LC","North America"),
    ("Reptiles","Testudinidae","Chelonoidis carbonaria","Jabuti-piranga","Red-footed Tortoise","VU","South America"),
    ("Reptiles","Testudinidae","Chelonoidis denticulata","Jabuti-tinga","Yellow-footed Tortoise","VU","Amazon basin"),
    ("Reptiles","Testudinidae","Gopherus polyphemus","Jabuti-da-flórida","Gopher Tortoise","VU","SE North America"),
    ("Reptiles","Testudinidae","Chelonoidis niger","Jabuti-das-galápagos","Galapagos Tortoise","VU","Galapagos"),
    # Snakes
    ("Reptiles","Eunectidae","Eunectes murinus","Sucuri-verde","Green Anaconda","LC","South America (Amazon, Pantanal, Llanos)"),
    ("Reptiles","Eunectidae","Eunectes notaeus","Sucuri-amarela","Yellow Anaconda","LC","South America (Pantanal, Chaco, Pampa)"),
    ("Reptiles","Eunectidae","Eunectes deschauenseei","Sucuri-marrom","Dark-spotted Anaconda","DD","NE Brazil, Guiana"),
    ("Reptiles","Boidae","Boa constrictor","Jiboia","Boa Constrictor","LC","South America, Central America"),
    ("Reptiles","Boidae","Corallus hortulanus","Jiboia-arborícola","Amazon Tree Boa","LC","Amazon"),
    ("Reptiles","Boidae","Epicrates cenchria","Salamanta","Rainbow Boa","LC","South America"),
    ("Reptiles","Viperidae","Bothrops atrox","Jararaca-do-norte","Common Lancehead","LC","South America, Central America"),
    ("Reptiles","Viperidae","Bothrops alternatus","Urutu","Urutu","LC","South America"),
    ("Reptiles","Viperidae","Bothrops jararaca","Jararaca","Jararaca","LC","Atlantic Forest, South America"),
    ("Reptiles","Viperidae","Crotalus durissus","Cascavel","South American Rattlesnake","LC","South America"),
    ("Reptiles","Viperidae","Crotalus atrox","Cascavel-do-oeste","Western Diamondback Rattlesnake","LC","North America"),
    ("Reptiles","Viperidae","Lachesis muta","Surucucu","South American Bushmaster","LC","Amazon, Atlantic Forest"),
    ("Reptiles","Elapidae","Micrurus lemniscatus","Coral-verdadeira","Banded Coral Snake","LC","South America"),
    ("Reptiles","Elapidae","Micrurus frontalis","Coral-do-sul","South American Coral Snake","LC","South America"),
    ("Reptiles","Colubridae","Erythrolamprus poecilogyrus","Cobra-lisa","Painted Ground Snake","LC","South America"),
    ("Reptiles","Natricidae","Nerodia sipedon","Cobra-d'água","Northern Water Snake","LC","North America"),
    ("Reptiles","Natricidae","Nerodia fasciata","Cobra-d'água-do-sul","Southern Water Snake","LC","SE North America"),
    ("Reptiles","Natricidae","Thamnophis sirtalis","Cobra-liga","Common Gartersnake","LC","North America"),
    # Lizards
    ("Reptiles","Iguanidae","Iguana iguana","Iguana-verde","Green Iguana","LC","South America, Central America, Mexico"),
    ("Reptiles","Iguanidae","Iguana delicatissima","Iguana-das-antilhas","Lesser Antillean Iguana","EN","Caribbean"),
    ("Reptiles","Corytophanidae","Basiliscus basiliscus","Basalisco","Common Basilisk","LC","Central America, NW South America"),
    ("Reptiles","Teiidae","Tupinambis merianae","Teiú","Argentine Black-and-white Tegu","LC","South America"),
    ("Reptiles","Teiidae","Salvator rufescens","Lagarto-oveiro","Red Tegu","LC","South America (Chaco, Cerrado)"),
    ("Reptiles","Teiidae","Ameiva ameiva","Calango-verde","Giant Ameiva","LC","South America, Central America"),
    ("Reptiles","Dactyloidae","Anolis carolinensis","Anolis-verde","Green Anole","LC","SE North America"),

    # ════════════════════════════════════════════════════════════════════════
    # AMPHIBIANS
    # ════════════════════════════════════════════════════════════════════════
    ("Amphibians","Bufonidae","Rhinella marina","Sapo-cururu","Cane Toad","LC","Americas (native + invasive)"),
    ("Amphibians","Bufonidae","Rhinella granulosa","Sapo-cururu-do-nordeste","Granular Toad","LC","South America"),
    ("Amphibians","Bufonidae","Rhinella schneideri","Sapo-cururu-do-cerrado","Schneider's Toad","LC","South America"),
    ("Amphibians","Bufonidae","Rhinella icterica","Sapo-cururu-do-sul","South American Common Toad","LC","South America"),
    ("Amphibians","Bufonidae","Bufo americanus","Sapo-americano","American Toad","LC","North America"),
    ("Amphibians","Bufonidae","Bufo woodhousii","Sapo-de-Woodhouse","Woodhouse's Toad","LC","North America"),
    ("Amphibians","Bufonidae","Incilius valliceps","Sapo-da-costa-rica","Gulf Coast Toad","LC","Central America, Mexico"),
    ("Amphibians","Hylidae","Hyla arborea","Rã-de-árvore","Tree Frog","LC","Americas"),
    ("Amphibians","Hylidae","Hypsiboas raniceps","Perereca-cabeça-de-sapo","Amazon Treefrog","LC","Amazon, Pantanal"),
    ("Amphibians","Hylidae","Hypsiboas faber","Sapo-ferreiro","Smith Frog","LC","Atlantic Forest, South America"),
    ("Amphibians","Hylidae","Dendropsophus minutus","Perereca-do-campo","Lesser Treefrog","LC","South America"),
    ("Amphibians","Hylidae","Scinax fuscovarius","Perereca-raspa-cuia","Rough-skin Treefrog","LC","South America"),
    ("Amphibians","Hylidae","Phyllomedusa sauvagii","Perereca-macaco","Waxy Monkey Treefrog","LC","South America (Chaco, Pampa, Cerrado)"),
    ("Amphibians","Hylidae","Pseudis paradoxa","Rã-paradoxal","Paradoxical Frog","LC","South America"),
    ("Amphibians","Hylidae","Hyla cinerea","Perereca-verde","American Green Treefrog","LC","SE North America"),
    ("Amphibians","Hylidae","Dryophytes versicolor","Perereca-cinzenta","Gray Treefrog","LC","North America"),
    ("Amphibians","Leptodactylidae","Leptodactylus labyrinthicus","Rã-pimenta","Pepper Frog","LC","South America"),
    ("Amphibians","Leptodactylidae","Leptodactylus fuscus","Rã-assobiadora","South American Whistling Frog","LC","South America"),
    ("Amphibians","Leptodactylidae","Leptodactylus ocellatus","Rã-criola","Criolla Frog","LC","South America"),
    ("Amphibians","Leptodactylidae","Leptodactylus pentadactylus","Rã-de-cinco-dedos","South American Bullfrog","LC","South America, Central America"),
    ("Amphibians","Leptodactylidae","Physalaemus cuvieri","Rã-cachorro","Barker Frog","LC","South America"),
    ("Amphibians","Ceratophryidae","Ceratophrys cornuta","Rã-cornuda","Amazonian Horned Frog","LC","Amazon"),
    ("Amphibians","Ceratophryidae","Ceratophrys cranwelli","Rã-touro-do-chaco","Chacoan Horned Frog","LC","South America (Chaco, Pampa)"),
    ("Amphibians","Ceratophryidae","Ceratophrys ornata","Rã-touro-do-pampa","Argentine Horned Frog","NT","South America (Pampa)"),
    ("Amphibians","Pipidae","Pipa pipa","Pipa","Surinam Toad","LC","Amazon basin"),
    ("Amphibians","Pipidae","Xenopus laevis","Rã-de-garra","African Clawed Frog","LC","Americas (invasive)"),
    ("Amphibians","Dendrobatidae","Dendrobates tinctorius","Dardo-colorido-de-tinguê","Dyeing Poison Dart Frog","LC","Amazon, Guiana"),
    ("Amphibians","Dendrobatidae","Dendrobates auratus","Dardo-dourado","Green-and-black Poison Dart Frog","LC","Central America, NW South America"),
    ("Amphibians","Dendrobatidae","Dendrobates leucomelas","Dardo-amarelo","Yellow-banded Poison Dart Frog","LC","Venezuela, Guiana"),
    ("Amphibians","Dendrobatidae","Oophaga pumilio","Morango","Strawberry Poison Dart Frog","LC","Central America"),
    ("Amphibians","Dendrobatidae","Ranitomeya amazonica","Dardo-amazônico","Amazonian Poison Dart Frog","LC","Amazon"),
    ("Amphibians","Centrolenidae","Centrolenella grandisonae","Rã-de-vidro","Glass Frog","LC","Amazon, Andes"),
    ("Amphibians","Centrolenidae","Hyalinobatrachium taylori","Rã-de-vidro-de-Taylor","Taylor's Glass Frog","LC","Central America, South America"),
    ("Amphibians","Ranidae","Lithobates catesbeianus","Rã-touro-americana","American Bullfrog","LC","North America (+ invasive Americas)"),
    ("Amphibians","Ranidae","Lithobates pipiens","Rã-leopardo","Northern Leopard Frog","LC","North America"),
    ("Amphibians","Ranidae","Lithobates sylvaticus","Rã-da-floresta","Wood Frog","LC","North America"),
    ("Amphibians","Microhylidae","Chiasmocleis albopunctata","Rã-de-pontos-brancos","White-spotted Humming Frog","LC","South America"),
    ("Amphibians","Ambystomatidae","Ambystoma mexicanum","Axolotl","Axolotl","CR","Mexico (Lake Xochimilco)"),
    ("Amphibians","Ambystomatidae","Ambystoma tigrinum","Salamandra-tigre","Tiger Salamander","LC","North America"),
    ("Amphibians","Plethodontidae","Plethodon cinereus","Salamandra-de-costas-vermelhas","Eastern Red-backed Salamander","LC","North America"),
    ("Amphibians","Salamandridae","Notophthalmus viridescens","Tritão-vermelho","Eastern Newt","LC","North America"),
    ("Amphibians","Sirenidae","Siren lacertina","Sirena-grande","Greater Siren","LC","SE North America"),
    ("Amphibians","Amphiumidae","Amphiuma means","Anfijuma-de-dois-dedos","Two-toed Amphiuma","LC","SE North America"),
    ("Amphibians","Typhlonectidae","Typhlonectes natans","Cecília-aquática","Swimming Caecilian","LC","Colombia, Venezuela"),
    ("Amphibians","Gymnophionidae","Siphonops annulatus","Cecília-anelada","Ringed Caecilian","LC","South America"),
    ("Amphibians","Craugastoridae","Pristimantis conspicillatus","Rãzinha-da-floresta","Forest Robber Frog","LC","Amazon, Andes"),
    ("Amphibians","Strabomantidae","Noblella peruviana","Rãzinha-peruana","Peruvian Rain Frog","LC","Peru"),

    # ════════════════════════════════════════════════════════════════════════
    # FISH — freshwater focus (all aquatic, all Americas)
    # ════════════════════════════════════════════════════════════════════════
    ("Fish","Arapaimidae","Arapaima gigas","Pirarucu","Arapaima","DD","Amazon basin"),
    ("Fish","Osteoglossidae","Osteoglossum bicirrhosum","Aruanã","Silver Arowana","LC","Amazon basin"),
    ("Fish","Osteoglossidae","Osteoglossum ferreirai","Aruanã-preto","Black Arowana","LC","Negro, Orinoco"),
    ("Fish","Lepidosirenidae","Lepidosiren paradoxa","Piramboia","South American Lungfish","LC","Amazon, Pantanal"),
    ("Fish","Lepisosteidae","Lepisosteus osseus","Lepisosteu","Longnose Gar","LC","North America"),
    ("Fish","Lepisosteidae","Atractosteus spatula","Peixe-aligátor","Alligator Gar","VU","SE North America"),
    ("Fish","Amiidae","Amia calva","Peixe-lobo","Bowfin","LC","North America"),
    ("Fish","Acipenseridae","Acipenser oxyrinchus","Esturjão-americano","Atlantic Sturgeon","VU","North America coast"),
    ("Fish","Acipenseridae","Acipenser fulvescens","Esturjão-do-lago","Lake Sturgeon","VU","North America"),
    ("Fish","Polyodontidae","Polyodon spathula","Peixe-espátula","American Paddlefish","VU","Mississippi basin"),
    ("Fish","Salmonidae","Oncorhynchus mykiss","Truta-arco-íris","Rainbow Trout","LC","North America"),
    ("Fish","Salmonidae","Oncorhynchus tshawytscha","Salmão-chinook","Chinook Salmon","LC","North America"),
    ("Fish","Salmonidae","Salmo salar","Salmão-do-atlântico","Atlantic Salmon","LC","North America coast"),
    ("Fish","Salmonidae","Salvelinus fontinalis","Truta-de-riacho","Brook Trout","LC","North America"),
    ("Fish","Catostomidae","Catostomus commersonii","Chupadedos-branco","White Sucker","LC","North America"),
    ("Fish","Ictaluridae","Ictalurus punctatus","Bagre-americano","Channel Catfish","LC","North America"),
    ("Fish","Ictaluridae","Pylodictis olivaris","Bagre-chato","Flathead Catfish","LC","North America"),
    ("Fish","Centrarchidae","Micropterus salmoides","Baixo-largemouth","Largemouth Bass","LC","North America"),
    ("Fish","Centrarchidae","Lepomis macrochirus","Peixe-sol","Bluegill","LC","North America"),
    ("Fish","Percidae","Sander vitreus","Perca-olho-de-vidro","Walleye","LC","North America"),
    ("Fish","Percidae","Perca flavescens","Perca-amarela","Yellow Perch","LC","North America"),
    ("Fish","Cyprinidae","Cyprinus carpio","Carpa","Common Carp","VU","Americas (invasive)"),
    ("Fish","Poeciliidae","Gambusia affinis","Gambúsia","Western Mosquitofish","LC","Americas"),
    ("Fish","Poeciliidae","Poecilia reticulata","Guppy","Guppy","LC","South America (invasive widespread)"),
    ("Fish","Poeciliidae","Poecilia vivipara","Guaru","One-spot Livebearer","LC","South America (Atlantic coast)"),
    # Characidae / Neotropical fish
    ("Fish","Characidae","Astyanax fasciatus","Lambari","Banded Tetra","LC","South America, Central America"),
    ("Fish","Characidae","Astyanax mexicanus","Lambari-do-norte","Blind Cave Fish","LC","Mexico, Central America"),
    ("Fish","Characidae","Cheirodon interruptus","Lambarizinho","Jewel Tetra","LC","South America (Pampa, Pantanal)"),
    ("Fish","Characidae","Hyphessobrycon eques","Mato-grosso","Jewel Tetra","LC","Amazon, Pantanal"),
    ("Fish","Characidae","Paracheirodon innesi","Néon-tetra","Neon Tetra","LC","Amazon"),
    ("Fish","Characidae","Brycon amazonicus","Matrinxã","Matrinchã","DD","Amazon basin"),
    ("Fish","Characidae","Brycon orbignyanus","Piracanjuba","Piracanjuba","CR","Paraná basin"),
    ("Fish","Characidae","Salminus brasiliensis","Dourado","Dourado","VU","South America (Paraná, São Francisco)"),
    ("Fish","Characidae","Salminus hilarii","Tabarana","Tabarana","VU","South America"),
    ("Fish","Serrasalmidae","Pygocentrus nattereri","Piranha-vermelha","Red-bellied Piranha","LC","Amazon, Pantanal, Paraná"),
    ("Fish","Serrasalmidae","Serrasalmus rhombeus","Piranha-preta","Black Piranha","LC","Amazon, Orinoco"),
    ("Fish","Serrasalmidae","Colossoma macropomum","Tambaqui","Tambaqui","DD","Amazon, Orinoco"),
    ("Fish","Serrasalmidae","Piaractus mesopotamicus","Pacu","Pacu","DD","South America (Paraná, Paraguay)"),
    ("Fish","Serrasalmidae","Piaractus brachypomus","Pirapitinga","Pirapitinga","DD","Amazon, Orinoco"),
    ("Fish","Serrasalmidae","Myleus setiger","Pacu-prata","Redhook Myleus","LC","Amazon"),
    ("Fish","Prochilodontidae","Prochilodus lineatus","Curimbatá","Streaked Prochilodus","VU","South America (Paraná, São Francisco)"),
    ("Fish","Prochilodontidae","Prochilodus nigricans","Curimatã","Black Prochilodus","LC","Amazon basin"),
    ("Fish","Prochilodontidae","Semaprochilodus taeniurus","Jaraqui","Jaraqui","LC","Amazon basin"),
    ("Fish","Curimatidae","Curimata inornata","Branquinha","Plain Curimata","LC","South America"),
    ("Fish","Anostomidae","Leporinus obtusidens","Piau-três-pintas","Three-spot Leporinus","DD","South America"),
    ("Fish","Anostomidae","Schizodon fasciatus","Araçú-comum","Banded Anostomus","LC","Amazon, Orinoco"),
    ("Fish","Erythrinidae","Hoplias malabaricus","Traíra","Trahira","LC","South America, Central America"),
    ("Fish","Erythrinidae","Hoplerythrinus unitaeniatus","Jeju","Jeju","LC","South America"),
    ("Fish","Cichlidae","Cichla ocellaris","Tucunaré","Peacock Bass","LC","Amazon, Orinoco"),
    ("Fish","Cichlidae","Cichla monoculus","Tucunaré-açu","Monoculus Peacock Bass","LC","Amazon basin"),
    ("Fish","Cichlidae","Geophagus brasiliensis","Acará","Pearl Cichlid","LC","Atlantic Forest coast, South America"),
    ("Fish","Cichlidae","Crenicichla lepidota","Joaninha","Pike Cichlid","LC","South America"),
    ("Fish","Cichlidae","Astronotus ocellatus","Oscar","Oscar","LC","Amazon, Orinoco"),
    ("Fish","Cichlidae","Tilapia zillii","Tilápia","Redbelly Tilapia","LC","Americas (invasive)"),
    ("Fish","Cichlidae","Oreochromis niloticus","Tilápia-do-nilo","Nile Tilapia","LC","Americas (invasive)"),
    ("Fish","Loricariidae","Pterygoplichthys pardalis","Cascudo-amazônico","Amazon Sailfin Catfish","LC","Amazon"),
    ("Fish","Loricariidae","Hypostomus plecostomus","Cascudo","Suckermouth Catfish","LC","South America"),
    ("Fish","Loricariidae","Hypostomus regani","Cascudo-regan","Regan's Pleco","LC","South America (Paraná, São Francisco)"),
    ("Fish","Loricariidae","Liposarcus multiradiatus","Cascudo-abacaxi","Many-rayed Armored Catfish","LC","South America"),
    ("Fish","Pimelodidae","Brachyplatystoma filamentosum","Filhote","Kumakuma","DD","Amazon basin"),
    ("Fish","Pimelodidae","Brachyplatystoma rousseauxii","Dourada","Gilded Catfish","DD","Amazon basin"),
    ("Fish","Pimelodidae","Brachyplatystoma vaillantii","Piramutaba","Piramutaba","DD","Amazon basin"),
    ("Fish","Pimelodidae","Pseudoplatystoma corruscans","Surubim","Spotted Sorubim","DD","South America (Paraná, São Francisco)"),
    ("Fish","Pimelodidae","Pseudoplatystoma fasciatum","Surubim-listrado","Barred Sorubim","DD","South America"),
    ("Fish","Pimelodidae","Pimelodus maculatus","Mandi-amarelo","Spotted Catfish","LC","South America"),
    ("Fish","Pimelodidae","Sorubimichthys planiceps","Apapá","Flatwhiskered Catfish","DD","Amazon basin"),
    ("Fish","Callichthyidae","Callichthys callichthys","Tamboatá","Cascarudo","LC","South America"),
    ("Fish","Callichthyidae","Corydoras paleatus","Coridora","Peppered Corydoras","LC","South America"),
    ("Fish","Doradidae","Pterodoras granulosus","Armado","Granulated Catfish","LC","South America (Paraná, Amazon)"),
    ("Fish","Gymnotidae","Electrophorus electricus","Poraquê","Electric Eel","LC","Amazon, Orinoco"),
    ("Fish","Apteronotidae","Apteronotus albifrons","Tuvira","Black Ghost Knifefish","LC","Amazon basin"),
    ("Fish","Sciaenidae","Plagioscion squamosissimus","Pescada-do-piauí","South American Silver Croaker","LC","South America"),
]

# Species-specific overrides for ecological scores
OVERRIDES = {
    "Chironectes minimus":        dict(aq=5,dr=5,bm=0.7),
    "Hydrochoerus hydrochaeris":  dict(aq=5,dr=5,bm=55.0),
    "Hydrochoerus isthmius":      dict(aq=5,dr=5,bm=28.0),
    "Myocastor coypus":           dict(aq=5,dr=5,bm=7.0),
    "Castor canadensis":          dict(aq=5,dr=5,bm=22.0),
    "Ondatra zibethicus":         dict(aq=5,dr=5,bm=1.3),
    "Nectomys squamipes":         dict(aq=4,dr=5,bm=0.2),
    "Nectomys rattus":            dict(aq=4,dr=5,bm=0.15),
    "Holochilus brasiliensis":    dict(aq=4,dr=5,bm=0.25),
    "Holochilus sciureus":        dict(aq=4,dr=5,bm=0.2),
    "Sorex palustris":            dict(aq=4,dr=4,bm=0.018),
    "Condylura cristata":         dict(aq=4,dr=4,bm=0.05),
    "Pteronura brasiliensis":     dict(aq=5,dr=5,bm=26.0),
    "Lontra longicaudis":         dict(aq=5,dr=5,bm=8.0),
    "Lontra canadensis":          dict(aq=5,dr=5,bm=9.0),
    "Lontra felina":              dict(aq=5,dr=5,bm=4.5),
    "Lontra provocax":            dict(aq=5,dr=5,bm=7.0),
    "Neovison vison":             dict(aq=5,dr=5,bm=1.1),
    "Procyon lotor":              dict(aq=4,dr=5,bm=7.0),
    "Procyon cancrivorus":        dict(aq=4,dr=5,bm=5.0),
    "Tapirus terrestris":         dict(aq=4,dr=5,bm=230.0),
    "Tapirus bairdii":            dict(aq=4,dr=5,bm=300.0),
    "Tapirus pinchaque":          dict(aq=3,dr=4,bm=200.0),
    "Tapirus kabomani":           dict(aq=3,dr=4,bm=110.0),
    "Blastocerus dichotomus":     dict(aq=4,dr=5,bm=150.0),
    "Alces alces":                dict(aq=4,dr=5,bm=450.0),
    "Ursus arctos":               dict(aq=4,dr=5,bm=250.0),
    "Ursus americanus":           dict(aq=3,dr=4,bm=110.0),
    "Bison bison":                dict(aq=3,dr=4,bm=700.0),
    "Inia geoffrensis":           dict(aq=5,dr=5,bm=100.0),
    "Inia araguaiaensis":         dict(aq=5,dr=5,bm=80.0),
    "Sotalia fluviatilis":        dict(aq=5,dr=5,bm=45.0),
    "Noctilio leporinus":         dict(aq=4,dr=4,bm=0.07),
    "Eunectes murinus":           dict(aq=5,dr=5,bm=70.0),
    "Eunectes notaeus":           dict(aq=5,dr=5,bm=30.0),
    "Sylvilagus aquaticus":       dict(aq=3,dr=4,bm=2.0),
    "Sylvilagus palustris":       dict(aq=3,dr=4,bm=1.5),
    "Lepidosiren paradoxa":       dict(aq=5,dr=5,bm=1.5),
}

DETECTS_NOTES = {
    "Hydrochoerus hydrochaeris": "Semi-aquatic; very high signal in water bodies",
    "Pteronura brasiliensis":    "Endangered river otter; latrines near water; priority target",
    "Tapirus terrestris":        "Wallows in rivers; very large mass; excellent water signal",
    "Blastocerus dichotomus":    "Lives in flooded areas; high detectability in wetlands",
    "Lontra longicaudis":        "Riparian specialist; latrines deposited in water",
    "Inia geoffrensis":          "Fully aquatic freshwater dolphin; endangered; priority target",
    "Trichechus inunguis":       "Largest Amazonian aquatic mammal; fully aquatic",
    "Trichechus manatus":        "Very large; coastal and estuarine waters",
    "Castor canadensis":         "Builds dams; permanently associated with water",
    "Eunectes murinus":          "Largest Neotropical snake; highly aquatic",
    "Caiman yacare":             "Dominant predator in Pantanal water bodies",
    "Melanosuchus niger":        "Largest South American crocodilian; fully aquatic",
    "Arapaima gigas":            "Largest freshwater fish in Americas; obligate air-breather",
    "Electrophorus electricus":  "Electric eel; abundant in slow Amazon waters",
    "Podocnemis expansa":        "Largest South American river turtle; high signal in rivers",
    "Ambystoma mexicanum":       "Critically endangered; endemic to Lake Xochimilco",
    "Salminus brasiliensis":     "Flagship freshwater fish; migratory; good signal",
}


def build_record(tup):
    grp, fam, sp, name_pt, name_en, iucn, region = tup

    if "exclude" in region.lower() or "not americas" in region.lower():
        return None

    rules = FAM.get(fam, dict(aq=2, dr=3, bm=1.0, hab="terrestrial", grp=grp))
    ov = OVERRIDES.get(sp, {})

    aq  = ov.get("aq", rules["aq"])
    dr  = ov.get("dr", rules["dr"])
    bm  = ov.get("bm", rules["bm"])
    grp_label = rules.get("grp", grp)

    # Determine habitat
    aquatic_families = {
        "Iniidae","Pontoporiidae","Delphinidae","Phocoenidae","Monodontidae",
        "Ziphiidae","Physeteridae","Kogiidae","Balaenidae","Balaenopteridae",
        "Eschrichtiidae","Neobalaenidae","Trichechidae","Otariidae","Phocidae",
        "Alligatoridae","Crocodylidae","Cheloniidae","Dermochelyidae","Chelidae",
        "Podocnemididae","Kinosternidae","Eunectidae","Natricidae","Pipidae",
        "Sirenidae","Amphiumidae","Typhlonectidae","Proteidae","Heliornithidae",
        "Arapaimidae","Osteoglossidae","Lepidosirenidae","Lepisosteidae",
        "Amiidae","Acipenseridae","Polyodontidae","Salmonidae","Catostomidae",
        "Ictaluridae","Centrarchidae","Percidae","Cyprinidae","Poeciliidae",
        "Gymnotidae","Apteronotidae","Sternopygidae","Hypopomidae","Sciaenidae",
        "Characidae","Serrasalmidae","Prochilodontidae","Curimatidae","Anostomidae",
        "Erythrinidae","Cichlidae","Loricariidae","Pimelodidae","Doradidae",
        "Auchenipteridae","Callichthyidae","Castoridae","Myocastoridae","Caviidae",
        "Noctilionidae","Anatidae","Podicipedidae","Ardeidae","Threskiornithidae",
        "Pelecanidae","Anhingidae","Phalacrocoracidae","Rallidae","Jacanidae",
        "Alcedinidae","Pandionidae","Aramidae","Spheniscidae","Diomedeidae",
        "Procellariidae","Rynchopidae","Sternidae","Laridae","Eurypygidae",
        "Emydidae","Gymnotidae",
    }
    hab = "aquatic" if (fam in aquatic_families or aq >= 4) else "terrestrial"

    return {
        "species":        sp,
        "group":          grp_label,
        "order":          grp_label,   # will be overwritten below for mammals
        "family":         fam,
        "common_name_pt": name_pt,
        "common_name_en": name_en,
        "body_mass_kg":   bm,
        "aquatic_score":  aq,
        "drinking_score": dr,
        "habitat":        hab,
        "iucn_status":    iucn,
        "americas_region":region,
        "detect_notes":   DETECTS_NOTES.get(sp, ""),
    }

# Mammal order lookup (family → order)
MAMMAL_ORDER = {
    "Didelphidae":"Didelphimorphia","Caenolestidae":"Paucituberculata",
    "Microbiotheriidae":"Microbiotheria","Dasypodidae":"Cingulata",
    "Chlamyphoridae":"Cingulata","Myrmecophagidae":"Pilosa",
    "Bradypodidae":"Pilosa","Megalonychidae":"Pilosa","Cyclopedidae":"Pilosa",
    "Callitrichidae":"Primates","Cebidae":"Primates","Aotidae":"Primates",
    "Pitheciidae":"Primates","Atelidae":"Primates",
    "Caviidae":"Rodentia","Cuniculidae":"Rodentia","Dasyproctidae":"Rodentia",
    "Dinomyidae":"Rodentia","Myocastoridae":"Rodentia","Echimyidae":"Rodentia",
    "Erethizontidae":"Rodentia","Castoridae":"Rodentia","Cricetidae":"Rodentia",
    "Sciuridae":"Rodentia","Leporidae":"Lagomorpha","Ochotonidae":"Lagomorpha",
    "Soricidae":"Eulipotyphla","Talpidae":"Eulipotyphla",
    "Phyllostomidae":"Chiroptera","Vespertilionidae":"Chiroptera",
    "Molossidae":"Chiroptera","Noctilionidae":"Chiroptera","Mormoopidae":"Chiroptera",
    "Felidae":"Carnivora","Canidae":"Carnivora","Ursidae":"Carnivora",
    "Mustelidae":"Carnivora","Mephitidae":"Carnivora","Procyonidae":"Carnivora",
    "Otariidae":"Carnivora","Phocidae":"Carnivora",
    "Tapiridae":"Perissodactyla","Equidae":"Perissodactyla",
    "Cervidae":"Artiodactyla","Bovidae":"Artiodactyla","Antilocapridae":"Artiodactyla",
    "Tayassuidae":"Artiodactyla","Camelidae":"Artiodactyla","Suidae":"Artiodactyla",
    "Iniidae":"Artiodactyla","Pontoporiidae":"Artiodactyla","Delphinidae":"Artiodactyla",
    "Phocoenidae":"Artiodactyla","Monodontidae":"Artiodactyla","Ziphiidae":"Artiodactyla",
    "Physeteridae":"Artiodactyla","Kogiidae":"Artiodactyla","Balaenidae":"Artiodactyla",
    "Balaenopteridae":"Artiodactyla","Eschrichtiidae":"Artiodactyla","Trichechidae":"Sirenia",
}


def main():
    records = []
    seen = set()
    skipped = 0

    for tup in SPECIES:
        rec = build_record(tup)
        if rec is None:
            skipped += 1
            continue
        sp = rec["species"]
        if sp in seen:
            continue
        seen.add(sp)

        # Fix mammal order
        if rec["group"] == "Mammals":
            rec["order"] = MAMMAL_ORDER.get(rec["family"], "Mammalia")
        else:
            rec["order"] = rec["group"]

        records.append(rec)

    records.sort(key=lambda x: (x["group"], x["family"], x["species"]))

    by_group = Counter(r["group"] for r in records)
    by_hab   = Counter(r["habitat"] for r in records)
    by_iucn  = Counter(r["iucn_status"] for r in records)

    db = {
        "_metadata": {
            "description": "RADAGAST vertebrate database — Americas — all five vertebrate groups",
            "version": "1.0.0",
            "n_species": len(records),
            "groups": dict(by_group),
            "sources": [
                "ASM Mammal Diversity Database v1.12 (2023)",
                "BirdLife International / Clements Checklist v2023",
                "The Reptile Database (2023)",
                "AmphibiaWeb (2023)",
                "FishBase / Eschmeyer's Catalog (2023)",
                "IUCN Red List 2023-1",
            ],
        },
        "species": records,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

    print(f"\n  RADAGAST Vertebrate Database")
    print(f"  ============================")
    print(f"  Total species : {len(records)}")
    print(f"  Skipped       : {skipped}")
    print(f"\n  By group:")
    for g, c in by_group.most_common():
        print(f"    {g:<15} {c:>4}")
    print(f"\n  By habitat:  aquatic={by_hab['aquatic']}  terrestrial={by_hab['terrestrial']}")
    print(f"  By IUCN:     LC={by_iucn['LC']} NT={by_iucn['NT']} VU={by_iucn['VU']} EN={by_iucn['EN']} CR={by_iucn['CR']} DD={by_iucn['DD']}")
    print(f"\n  Saved → {OUT_PATH}\n")


if __name__ == "__main__":
    main()
