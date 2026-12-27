"""Turns a translation into r2save/data/lang/<code>.json.

    python tools/import_lang.py <code> <goals.txt> <texts.txt> [more texts.txt]

texts: one "key=text" per line with \\n for a line break; goals: the translated challenge texts, one per line, in the
order of challenges.english_texts(). tests/i18n_test.py checks that nothing is missing."""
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
    code, goals, texts = sys.argv[1], sys.argv[2], sys.argv[3:]
    ui = dict(x.split("=", 1) for p in texts for x in lines(p))
    ui = {k: ui[k].replace("\\n", "\n").replace('\\"', '"') for k in i18n.S if k in ui}
    english, own = challenges.english_texts(), lines(goals)
    if len(english) != len(own):
        raise SystemExit("goals: %d lines, %d expected" % (len(own), len(english)))
    with open(os.path.join(i18n.LANG_DIR, code + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"ui": ui, "goals": dict(zip(english, own))}, f, ensure_ascii=False, indent=0)
        f.write("\n")
    print(code, len(ui), "of", len(i18n.S), "texts")


if __name__ == "__main__":
    main()
