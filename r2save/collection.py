"""Collection: everything collectable in Remnant 2 (from the item database) against what the character owns,
plus where each missing item can be found in the worlds rolled right now (via the world analysis)."""
from collections import OrderedDict

from .itemdb import db, ADD_RULES, world_label
from .analyzer import analyze

# Kinds tracked, in display order.
TYPES = ("weapon", "mod", "mutator", "ring", "amulet", "relic", "fragment", "armor", "trait", "engram")


class Hit:
    """One place in a rolled world where an item can be obtained."""
    __slots__ = ("world_slot", "world", "entry")

    def __init__(self, world_slot, world, entry):
        self.world_slot, self.world, self.entry = world_slot, world, entry


class CItem:
    __slots__ = ("e", "name", "type", "world_key", "note", "owned", "hits")

    def __init__(self, e, name, owned):
        self.e = e
        self.name = name
        self.type = e["Type"]
        self.world_key = e.get("World") or ""
        self.note = e.get("Note") or ""
        self.owned = owned
        self.hits = []

    @property
    def path(self):
        return self.e["ProfileId"]

    @property
    def world(self):
        return world_label(self.world_key)

    @property
    def addable(self):
        """The editor can add it: catalog kinds and traits."""
        if self.type == "trait":
            from .profile import trait_kind
            return trait_kind(self.path) in ("trait", "archetype_trait")
        return self.type in ADD_RULES and not self.e["Id"].startswith("Item_HiddenContainer_")


def owned_paths(char):
    return ({(i.path or "").lower() for i in char.items() if i.path}
            | {(t.path or "").lower() for t in char.traits() if t.path})


_collectable_keys = None


def progress(char):
    """Fast (owned, total) count for the Character tab without building/sorting full CItems."""
    global _collectable_keys
    if _collectable_keys is None:
        from .profile import trait_kind
        keys = set()
        for e in db().entries:
            p = e.get("ProfileId")
            if not p or e.get("Type") not in TYPES or e["Id"].startswith("Item_HiddenContainer_") or e.get("Disabled"):
                continue
            if e.get("Type") == "trait" and trait_kind(p) not in ("trait", "archetype_trait"):
                continue
            keys.add(p.lower())
        _collectable_keys = frozenset(keys)
    owned = owned_paths(char)
    return len(owned & _collectable_keys), len(_collectable_keys)


def build(char, worlds=()):
    """All tracked items for this character, sorted by type then name. `worlds`: the rolled worlds (campaign and
    adventure) of the character's save_N.sav; their loot marks where missing items can be found now."""
    d = db()
    owned = owned_paths(char)
    items = OrderedDict()
    for e in d.entries:
        p = e.get("ProfileId")
        if not p or e.get("Type") not in TYPES or e["Id"].startswith("Item_HiddenContainer_") or e.get("Disabled"):
            continue
        if e.get("Type") == "trait":
            from .profile import trait_kind
            if trait_kind(p) not in ("trait", "archetype_trait"):     # the four base traits are not collected
                continue
        key = p.lower()
        if key not in items:
            items[key] = CItem(e, d.item_name(e), key in owned)
    for w in worlds:
        try:
            entries = analyze(w, owned)
        except Exception:      # a world the analyzer cannot read must not break the collection
            continue
        for en in entries:
            for l in en.loot:
                it = items.get((l.path or "").lower())
                if it is not None and not l.gone:
                    it.hits.append(Hit(w.slot, w, en))
    order = {t: i for i, t in enumerate(TYPES)}
    return sorted(items.values(), key=lambda x: (order[x.type], x.name.lower()))


def summary(items, key=lambda it: it.type):
    """{group: (owned, total)} in first-seen order."""
    out = OrderedDict()
    for it in items:
        k = key(it)
        h, n = out.get(k, (0, 0))
        out[k] = (h + it.owned, n + 1)
    return out
