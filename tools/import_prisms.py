"""Builds r2save/data/prisms.json: every bonus a prism can have, with its names.

    python tools/import_prisms.py <analyzer db.json> <folder with GameStrings*.resx>

Sources (both by Andrew Savinykh, MIT): db.json of https://github.com/AndrewSav/lib.remnant2.analyzer and
src/Resources/GameStrings*.resx of https://github.com/AndrewSav/remnant-two-prism-planner
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "r2save", "data", "prisms.json")
CULTURES = {"": "en", ".de": "de", ".es": "es", ".fr": "fr", ".it": "it", ".ja": "ja", ".ko": "ko", ".pt-BR": "pt",
            ".ru": "ru", ".zh-Hans": "zh"}
KINDS = {"prismslot": "single", "fusion": "fusion", "legendary": "legendary"}


def strings(path):
    return {d.get("name"): (d.findtext("value") or "").strip() for d in ET.parse(path).getroot().findall("data")}


def main(db_path, folder):
    with open(db_path, encoding="utf-8-sig") as f:
        found = [e for e in json.load(f) if e.get("Type") in KINDS]
    order = {k: n for n, k in enumerate(KINDS)}
    found.sort(key=lambda e: (order[e["Type"]], int(e["Order"])))
    by_fragment = {e["Fragment"]: e["Id"].split("_", 1)[1] for e in found if e["Type"] == "prismslot"}
    rows = []
    for e in found:
        row = {"id": e["Id"].split("_", 1)[1], "kind": KINDS[e["Type"]]}
        if e["Type"] == "fusion":
            row["parts"] = [by_fragment[e["Fragment1"]], by_fragment[e["Fragment2"]]]
        elif e["Type"] == "prismslot":
            row["color"] = e["Color"]
        rows.append(row)
    names, notes = {}, {}
    for culture, lang in CULTURES.items():
        s = strings(os.path.join(folder, "GameStrings%s.resx" % culture))
        names[lang] = {r["id"]: s[("Leg_" if r["kind"] == "legendary" else "Seg_") + r["id"]] for r in rows}
        notes[lang] = {r["id"]: s["LegDesc_" + r["id"]] for r in rows if r["kind"] == "legendary"}
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"rows": rows, "names": names, "notes": notes}, f, ensure_ascii=False, indent=0, sort_keys=False)
    print({k: sum(r["kind"] == k for r in rows) for k in KINDS.values()}, sorted(names), os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
