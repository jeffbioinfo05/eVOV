#!/usr/bin/env python3
"""
scripts/validate_results.py
----------------------------
Validates a prediction JSON output from the eDNA Mammal Predictor.
Checks structure, score ranges, and prints a summary.

Usage:
  python scripts/validate_results.py results/prediction.json
  python scripts/validate_results.py results/prediction.json --verbose
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


REQUIRED_SPECIES_FIELDS = [
    "species", "edna_score", "order", "family",
    "iucn_status", "habitat", "occurrence_count",
]


def validate_prediction(path: Path, verbose: bool = False) -> bool:
    if not path.exists():
        print(f"❌  File not found: {path}")
        return False

    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)

    errors = []
    warnings = []

    # Top-level structure
    for field in ["metadata", "n_species", "species"]:
        if field not in data:
            errors.append(f"Missing top-level field: '{field}'")

    if errors:
        for e in errors:
            print(f"❌  {e}")
        return False

    species = data["species"]
    n = len(species)

    if n != data.get("n_species", n):
        warnings.append(f"n_species mismatch: header says {data['n_species']}, actual {n}")

    # Per-species validation
    score_issues = 0
    for i, sp in enumerate(species):
        for field in REQUIRED_SPECIES_FIELDS:
            if field not in sp:
                errors.append(f"Species[{i}] missing field '{field}'")

        score = sp.get("edna_score", -1)
        if not (0 <= score <= 100):
            score_issues += 1
            errors.append(f"Species[{i}] ({sp.get('species','?')}): edna_score={score} out of range")

        if "score_components" in sp:
            for comp, val in sp["score_components"].items():
                if not (0 <= val <= 100):
                    warnings.append(f"Species[{i}] component '{comp}' = {val} unusual")

    if errors:
        print(f"❌  {len(errors)} validation error(s):")
        for e in errors:
            print(f"    • {e}")
        return False

    if warnings:
        print(f"⚠️  {len(warnings)} warning(s):")
        for w in warnings:
            print(f"    • {w}")

    # Summary
    scores = [sp["edna_score"] for sp in species]
    high   = sum(1 for s in scores if s >= 70)
    mid    = sum(1 for s in scores if 40 <= s < 70)
    low    = sum(1 for s in scores if s < 40)

    print(f"\n✅  Validation passed")
    print(f"   Species     : {n}")
    print(f"   Score range : {min(scores):.1f} – {max(scores):.1f}")
    print(f"   High (≥70)  : {high}")
    print(f"   Mid  (40–69): {mid}")
    print(f"   Low  (<40)  : {low}")

    if verbose:
        print(f"\n   Top 10 species:")
        for i, sp in enumerate(sorted(species, key=lambda x: -x["edna_score"])[:10], 1):
            print(f"   {i:>2}. {sp['species']:<35} {sp['edna_score']:>5.1f}")

    meta = data.get("metadata", {})
    print(f"\n   Generated   : {meta.get('generated_at', '?')}")
    print(f"   Tool version: {meta.get('version', '?')}")
    print()
    return True


def main():
    parser = argparse.ArgumentParser(description="Validate eDNA prediction output")
    parser.add_argument("file", help="Path to prediction.json")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    ok = validate_prediction(Path(args.file), verbose=args.verbose)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
