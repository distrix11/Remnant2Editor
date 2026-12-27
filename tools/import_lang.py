"""Turns a translation into r2save/data/lang/<code>.json.

    python tools/import_lang.py <code> <texts.txt> [more texts.txt]

One "key=text" per line with \\n for a line break, then the challenge texts as "@text" lines in the order of
challenges.english_texts(). tests/i18n_test.py checks that nothing is missing."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from r2save import challenges, i18n  # noqa: E402


def lines(path):
    with open(path, encoding="utf-8") as f:
        return [x for x in f.read().split("\n") if x.strip()]


def main():
    code, every = sys.argv[1], [x for p in sys.argv[2:] for x in lines(p)]
    ui = dict(x.split("=", 1) for x in every if x[0] != "@")
    ui = {k: ui[k].replace("\\n", "\n").replace('\\"', '"') for k in i18n.S if k in ui}
    english, own = challenges.english_texts(), [x[1:] for x in every if x[0] == "@"]
    if len(english) != len(own):
        raise SystemExit("goals: %d lines, %d expected" % (len(own), len(english)))
    with open(os.path.join(i18n.LANG_DIR, code + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"ui": ui, "goals": dict(zip(english, own))}, f, ensure_ascii=False, indent=0)
        f.write("\n")
    print(code, len(ui), "of", len(i18n.S), "texts")


if __name__ == "__main__":
    main()
