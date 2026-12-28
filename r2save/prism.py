"""Prisms: their bonuses, level and experience.

A prism holds up to five bonuses of level 1-10 and, once all five are +10, a legendary one. The game shows the sum of
the bonus levels ("+27"); the save's own Level counts every roll taken, and a fused bonus swallowed two bonuses of +5,
so it stands for ten rolls more. The roll chances (CurrentFeedData) and the seed of the next roll are left alone."""
import json
import os

from .core import ArrayStructProp, Property, PropertyBag, SaveFormatError

PRISM_CLASS = "/Script/Remnant.PrismStoneInstanceData"
MAX_BONUSES, MAX_LEVEL, FULL = 5, 10, 51
MAX_XP = 1000000
_table = None


class PrismError(ValueError):
    """reason: many, level, twice, parts, unknown, legendary or xp."""

    def __init__(self, reason):
        super().__init__("prism: " + reason)
        self.reason = reason


def table():
    global _table
    if _table is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "prisms.json"),
                  encoding="utf-8") as f:
            _table = json.load(f)
        _table["by_id"] = {r["id"]: r for r in _table["rows"]}
    return _table


def kind_of(row_id):
    """single, fusion, legendary; None for a bonus this editor does not know."""
    return table()["by_id"].get(row_id, {}).get("kind")


def parts_of(row_id):
    return tuple(table()["by_id"].get(row_id, {}).get("parts", ()))


def _text(group, row_id):
    from .i18n import get_lang
    d = table()[group]
    return d.get(get_lang(), {}).get(row_id) or d["en"].get(row_id)


def bonus_name(row_id):
    return _text("names", row_id) or row_id


def english_name(row_id):
    return table()["names"]["en"].get(row_id, row_id)


def describe(row_id):
    """What a legendary bonus does, or what a fused one is made of."""
    parts = parts_of(row_id)
    return " + ".join(bonus_name(p) for p in parts) if parts else _text("notes", row_id) or ""


def is_prism(item):
    o = item.instance if item is not None else None
    return o is not None and o.path == PRISM_CLASS


def shown_level(bonuses):
    return sum(level for _id, level in bonuses)


def raw_level(bonuses):
    """What the save calls Level, one byte. The game copes with other values, too: it only counts the rolls."""
    return min(255, sum(level + (10 if kind_of(i) == "fusion" else 0) for i, level in bonuses))


def xp_needed(level):
    """Experience for the next level of a prism shown as +level; None when there is no next one."""
    return None if level >= FULL else 50000 if level == FULL - 1 else 5000 + 300 * level


def _problems(bonuses):
    """What the game itself would never make: {(reason, detail)}."""
    ids, out = [i for i, _level in bonuses], set()
    legendary = [i for i in ids if kind_of(i) == "legendary"]
    usual = [(i, level) for i, level in bonuses if i not in legendary]
    out |= {("unknown", i) for i in ids if kind_of(i) is None}
    out |= {("twice", i) for i in ids if ids.count(i) > 1}
    out |= {("many", n) for n in range(MAX_BONUSES + 1, len(usual) + 1)}
    out |= {("many legendary", n) for n in range(2, len(legendary) + 1)}
    out |= {("level", i) for i, level in bonuses if not 1 <= level <= (1 if i in legendary else MAX_LEVEL)}
    out |= {("parts", (i, p)) for i in ids for p in parts_of(i) if p in ids}
    if legendary and (len(usual) < MAX_BONUSES or any(level < MAX_LEVEL for _i, level in usual)):
        out.add(("legendary", None))
    return out


def check(bonuses, now=()):
    """Raise PrismError unless the game itself could have made this prism. What is odd already in `now` may stay: other
    tools write levels above 10 and more than six bonuses, and mods add bonuses of their own. It must not grow, though."""
    had = {}
    for i, level in now:
        had[i] = max(level, had.get(i, 0))
    new = _problems(bonuses) - _problems(now)
    new |= {("level", i) for i, level in bonuses if level > max(had.get(i, 0), MAX_LEVEL) or level < 0}
    if new:
        raise PrismError(sorted(new, key=str)[0][0].split()[0])


class Prism:
    """The prism in an inventory item."""

    def __init__(self, item):
        if not is_prism(item):
            raise SaveFormatError("not a prism")
        self.item, self.char = item, item.char

    def _prop(self, key):
        props = self.item.instance.props
        return props.get(key) if props is not None else None

    @property
    def bonuses(self):
        p = self._prop("CurrentSegments")
        return [(b["RowName"].value.name, b["Level"].value) for b in p.value.items] if p is not None else []

    @property
    def level(self):
        """As the game shows it."""
        return shown_level(self.bonuses)

    @property
    def xp(self):
        p = self._prop("PendingExperience")
        return int(p.value) if p is not None else 0

    def _set(self, prop):
        """Put a property in place of the one with the same name, or add it."""
        o = self.item.instance
        if o.props is None:
            o.props = PropertyBag(terminator=self.char.sd.fname("None"))
            if not o.extra:
                o.extra = b"\0\0\0\0"
        for n, p in enumerate(o.props.props):
            if p.key == prop.key:
                o.props.props[n] = prop
                return
        o.props.props.append(prop)

    def set_xp(self, value):
        value = int(value)
        if not 0 <= value <= MAX_XP:
            raise PrismError("xp")
        p, sd = self._prop("PendingExperience"), self.char.sd
        if p is not None:
            p.value = float(value)
        elif value:
            self._set(Property(sd.fname("PendingExperience"), sd.fname("FloatProperty"), float(value), size=4,
                               index=0, pg=b"\0"))
        self._sync()

    def set_bonuses(self, bonuses):
        """bonuses: [(id, level)] in the order the game lists them."""
        bonuses = [(str(i), int(level)) for i, level in bonuses]
        now = self.bonuses
        check(bonuses, now)
        if bonuses == now:
            return self._sync()
        p = self._prop("CurrentSegments")
        if p is None:
            p = self._new_array()
            self._set(p)
        old = {}
        for b in p.value.items:
            old.setdefault(b["RowName"].value.name, []).append(b)
        p.value.items = [self._row(old[i].pop(0) if old.get(i) else None, i, level) for i, level in bonuses]
        lvl = self._prop("Level")
        if lvl is not None:
            lvl.value.value = raw_level(bonuses)
        else:
            self._set(self.char.make_byte("Level", raw_level(bonuses)))
        self._sync()

    def _sync(self):
        """The relic the prism sits in keeps a copy of its level, as it does for the fragments."""
        lvl = self._prop("Level")
        if lvl is not None:
            self.item._sync_host_mod_level(lvl.value.value)

    def _row(self, bag, row_id, level):
        if bag is not None:                              # keep whatever else the game wrote there
            bag["Level"].value = level
            return bag
        sd = self.char.sd
        return PropertyBag([
            Property(sd.fname("RowName"), sd.fname("NameProperty"), sd.fname(row_id), size=2, index=0, pg=b"\0"),
            self.char.make_int("Level", level)], terminator=sd.fname("None"))

    def _new_array(self):
        sd, a = self.char.sd, ArrayStructProp()
        a.outer_type, a.pg = sd.fname("StructProperty"), b"\0"
        a.name_index, a.type_index = sd.fname("CurrentSegments").index, sd.fname("StructProperty").index
        a.size = a.index = 0
        a.struct_type, a.guid, a.inner_pg, a.items = sd.fname("PrismSegment"), b"\0" * 16, b"\0", []
        return Property(sd.fname("CurrentSegments"), sd.fname("ArrayProperty"), a, size=0, index=0, pg=None)
