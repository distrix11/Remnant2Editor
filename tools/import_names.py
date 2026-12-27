"""Turns the item names of RemnantOverseer (GameStrings.<language>.resx, MIT) into r2save/data/lang/<code>.names.json.

    python tools/import_names.py <folder with the .resx files named en.resx, de.resx, ...>

Only keys that the English table of names.json has are kept, and only where the name differs from the English one."""
import json
import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "r2save", "data")
CODES = {"de": "de", "es": "es", "fr": "fr", "it": "it", "ja": "ja", "ko": "ko", "pt": "pt-BR", "zh": "zh-Hans"}


def main():
    with open(os.path.join(DATA, "names.json"), encoding="utf-8") as f:
        english = json.load(f)["en"]
    os.makedirs(os.path.join(DATA, "lang"), exist_ok=True)
    for code, name in CODES.items():
        root = ET.parse(os.path.join(sys.argv[1], name + ".resx")).getroot()
        got = {d.get("name"): (d.findtext("value") or "").strip() for d in root.iter("data")}
        out = {k: got[k] for k in sorted(english) if got.get(k) and got[k] != english[k]}
        with open(os.path.join(DATA, "lang", code + ".names.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(out, f, ensure_ascii=False, indent=0, sort_keys=True)
            f.write("\n")
        print(code, len(out), "of", len(english), "names")


if __name__ == "__main__":
    main()
