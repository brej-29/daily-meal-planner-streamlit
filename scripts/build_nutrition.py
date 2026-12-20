"""Turn raw USDA FoodData Central API replies (SR Legacy, public domain) into dabba/data/nutrition.json.

    python scripts/build_nutrition.py FOLDER_OF_JSON_REPLIES

Each catalogue row names the USDA food it uses, so every number in the app can be traced to one FDC id.
"""
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEEP = {"Protein": "protein", "Total lipid (fat)": "fat", "Carbohydrate, by difference": "carbs", "Fiber, total dietary": "fibre",
        "Fatty acids, total saturated": "satfat", "Sodium, Na": "sodium"}
FIXED = {"water": {"usda": "Water", "fdc": None, "kcal": 0, **dict.fromkeys(KEEP.values(), 0)}}

foods: dict = {}
for f in glob.glob(sys.argv[1] + "/s_*.json"):
    for x in json.load(open(f, encoding="utf-8")).get("foods", []):
        row = {"usda": x["description"], "fdc": x["fdcId"], **dict.fromkeys(KEEP.values(), 0)}
        for n in x.get("foodNutrients", []):
            name, unit = n.get("nutrientName"), (n.get("unitName") or "").upper()
            if name == "Energy" and unit == "KCAL":
                row["kcal"] = n["value"]
            elif name in KEEP:
                row[KEEP[name]] = n["value"]
        if "kcal" in row:
            foods[x["description"]] = row

out, missing = {}, []
for line in (ROOT / "dabba/data/ingredients.psv").read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    c = line.split("|")
    hits = sorted((k for k in foods if k.startswith(c[4])), key=len)
    if c[0] in FIXED:
        out[c[0]] = FIXED[c[0]]
    elif hits:
        out[c[0]] = foods[hits[0]]
    else:
        missing.append((c[0], c[4]))
(ROOT / "dabba/data/nutrition.json").write_text(json.dumps(out, indent=0, ensure_ascii=False), encoding="utf-8")
print(len(out), "matched; missing:", missing)
