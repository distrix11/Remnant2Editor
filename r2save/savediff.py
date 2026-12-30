"""What would change if a backup took the place of the current save. Only reads."""
from collections import namedtuple

from . import prism
from .build import SLOTS, worn_prism
from .itemdb import db
from .profile import Profile
from .world import WorldSave

LOST, BACK, CHANGED = "lost", "back", "changed"
# kind: one of the above. slot: the character, None for a world. group: the type of an item, or what else it is.
# now / then: Stack for items, otherwise a number, a path or a text; None when it is not there.
Row = namedtuple("Row", "kind slot group key now then")
Stack = namedtuple("Stack", "count level quantity")


def _items(char):
    """{path in lower case: (path, type, Stack)}; several of the same item are counted, the best level is kept."""
    out, d = {}, db().by_path
    for it in char.items():
        if not it.path:
            continue
        e, key = d.get(it.path.lower()), it.path.lower()
        level = (it.level or 0) if it.levelable and not prism.is_prism(it) else None
        qty = it.quantity if it.has_quantity_field else None
        if key in out:
            was = out[key][2]
            best = level if was.level is None else was.level if level is None else max(level, was.level)
            out[key] = (it.path, out[key][1], Stack(was.count + 1, best, was.quantity))
        else:
            out[key] = (it.path, e["Type"] if e else "", Stack(1, level, qty))
    return out


def _kind(now, then):
    return BACK if now is None else LOST if then is None else CHANGED


def _pairs(slot, group, now, then):
    """Rows for two {key: value} with different values."""
    return [Row(_kind(now.get(k), then.get(k)), slot, group, k, now.get(k), then.get(k))
            for k in list(now) + [k for k in then if k not in now] if now.get(k) != then.get(k)]


def compare_characters(now, then):
    """[Row] between two Characters of the same slot."""
    slot, out = now.slot, []

    def value(group, a, b):
        if a != b:
            out.append(Row(CHANGED, slot, group, None, a, b))
    value("power", now.power_level, then.power_level)
    value("points", now.trait_points, then.trait_points)
    out += _pairs(slot, "arch", {a.name: a.level for a in now.archetypes() if a.level},
                  {a.name: a.level for a in then.archetypes() if a.level})
    a, b = _items(now), _items(then)
    for key in list(a) + [k for k in b if k not in a]:
        x, y = a.get(key), b.get(key)
        if (x and x[2]) != (y and y[2]):
            out.append(Row(_kind(x, y), slot, (x or y)[1], (x or y)[0], x and x[2], y and y[2]))

    def traits(c):
        return {t.path: t.level or 0 for t in c.traits() if t.path and t.kind in ("core", "trait", "archetype_trait")}
    out += _pairs(slot, "trait", traits(now), traits(then))

    def rolls(c):
        p = worn_prism(c)
        return dict(p.bonuses) if p is not None else {}
    out += _pairs(slot, "rolls", rolls(now), rolls(then))

    def worn(c):
        at = {i.entry["EquipmentSlotIndex"].value: i.path for i in c.items()}
        return {key: at[n] for n, key in SLOTS if n in at}
    out += [r._replace(kind=CHANGED) for r in _pairs(slot, "worn", worn(now), worn(then))]
    return out


def compare_profiles(now_sf, then_sf):
    a = {c.slot: c for c in Profile(now_sf).characters()}
    b = {c.slot: c for c in Profile(then_sf).characters()}
    out = []
    for slot in sorted(set(a) | set(b)):
        x, y = a.get(slot), b.get(slot)
        if x is not None and y is not None:
            out += compare_characters(x, y)
        else:
            c = x or y
            out.append(Row(_kind(x, y), slot, "char", (c.archetype, c.secondary), x and c.power_level, y and c.power_level))
    return out


def _played(sf):
    p = sf.data.objects[0].props.get("TimePlayed") if sf.data.objects[0].props is not None else None
    return p.value / 3600.0 if p is not None else None


def compare_worlds(now_sf, then_sf, describe=lambda world, *where: world.describe(*where)):
    """[Row] between two save_N.sav; `describe` names the place where a world loads."""
    out = []
    a, b = ({w.is_campaign: w for w in WorldSave(sf).worlds()} for sf in (now_sf, then_sf))
    x, y = _played(now_sf), _played(then_sf)
    if x is not None and y is not None and abs(x - y) > 0.02:
        out.append(Row(CHANGED, None, "played", None, x, y))
    for camp in (True, False):
        x, y = a.get(camp), b.get(camp)
        if x is None or y is None:
            if x is not None or y is not None:
                out.append(Row(_kind(x, y), None, "world", x or y, x, y))
            continue
        zx, zy = ({z.id: z.label for z in w.zones()} for w in (x, y))
        if x.name != y.name or zx != zy:
            out.append(Row(CHANGED, None, "roll", x, x, y))
        else:
            n, m = (sum(z.visited for z in w.zones()) for w in (x, y))
            if n != m:
                out.append(Row(CHANGED, None, "zones", x, n, m))
        p, q = describe(x, *x.respawn), describe(y, *y.respawn)
        if p != q:
            out.append(Row(CHANGED, None, "place", x, p, q))

        def quest(w):
            n = {}
            for i in w.quest_items():
                n[i.name] = n.get(i.name, 0) + 1
            return n
        out += _pairs(None, "quest_item", quest(x), quest(y))
    return out


def compare(now_sf, then_sf, **kw):
    if now_sf.is_profile != then_sf.is_profile:
        raise ValueError("a profile and a world cannot be compared")
    return compare_profiles(now_sf, then_sf) if now_sf.is_profile else compare_worlds(now_sf, then_sf, **kw)


def counts(rows):
    """(lost, back, changed)"""
    return tuple(sum(r.kind == k for r in rows) for k in (LOST, BACK, CHANGED))
