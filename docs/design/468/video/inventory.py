"""Print a compact catalogue index or the full instructions for selected exercise IDs."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MEDIA = ROOT / "docs/design/468"
MANIFEST = json.loads((MEDIA / "manifest.json").read_text(encoding="utf-8"))
CATALOGUE = json.loads((ROOT / MANIFEST["catalog"]).read_text(encoding="utf-8"))

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("exercise_ids", nargs="*", help="Show detailed entries for these stable IDs")
args = parser.parse_args()
entries = {entry["raw"]["id"]: entry for entry in CATALOGUE["exercises"]}
if len(entries) != len(CATALOGUE["exercises"]) or entries.keys() != MANIFEST["exercises"].keys():
    parser.error("The catalogue and photo manifest do not have matching unique IDs")
unknown = set(args.exercise_ids) - entries.keys()
if unknown:
    parser.error("Unknown IDs: " + ", ".join(sorted(unknown)))

if args.exercise_ids:
    for exercise_id in args.exercise_ids:
        entry = entries[exercise_id]
        raw = entry["raw"]
        print(json.dumps({
            "id": exercise_id,
            "hu": raw["hu"],
            "en": raw["en"],
            "equipment": raw["equipment"],
            "notes": entry["notes"]["hu"],
            "measurement": entry.get("measurementType"),
            "stills": str((MEDIA / MANIFEST["exercises"][exercise_id]["file"]).relative_to(ROOT)),
        }, ensure_ascii=False))
else:
    for exercise_id, entry in entries.items():
        raw = entry["raw"]
        print("\t".join((exercise_id, raw["equipment"], raw.get("movementPattern") or "-")))
