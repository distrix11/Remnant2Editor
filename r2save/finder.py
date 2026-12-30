"""Search across the whole editor: items, traits, challenges and places by name, in the current language or English."""
import re

ITEM, GOAL, PLACE = "item", "goal", "place"


class Found:
    """One thing that can be found. `ref` is what it stands for: a CItem, a db entry, a Goal or (world, zone)."""
    __slots__ = ("kind", "name", "words", "ref", "type", "path")

    def __init__(self, kind, name, words, ref, type_="", path=""):
        self.kind, self.name, self.ref, self.type, self.path = kind, name, ref, type_, path
        self.words = [plain(w) for w in [name] + list(words) if w]


def plain(text):
    """Lower case, one kind of apostrophe and dash, "ё" as "е": what people type."""
    text = str(text or "").lower().replace("\u2019", "'").replace("\u2018", "'").replace("ё", "е")
    return " ".join(re.sub(r"[\u2010-\u2015]", "-", text).split())


def _rank(found, query, parts):
    """The smaller the better; None when it does not fit."""
    best = None
    for n, w in enumerate(found.words):
        if not all(p in w for p in parts):
            continue
        r = 0 if w == query else 1 if w.startswith(query) else 2 if re.search(r"(^|\W)" + re.escape(query), w) else \
            3 if query in w else 4
        r += 0 if n < 2 else 5                      # words[0] and [1] are its names, the rest only mentions it
        best = r if best is None else min(best, r)
    return best


def search(things, text):
    """The things that fit, best first. Every word typed has to be there."""
    query = plain(text)
    if not query:
        return []
    parts = query.split()
    hits = [(_rank(f, query, parts), (ITEM, GOAL, PLACE).index(f.kind), f.name.lower(), n, f)
            for n, f in enumerate(things)]
    return [h[-1] for h in sorted(h for h in hits if h[0] is not None)]
