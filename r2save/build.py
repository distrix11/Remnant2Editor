"""Builds: what a character wears and its traits, as a short text players can post and paste.

A build code looks like  R2BUILD1:<data>.<checksum>  and holds only item ids of the database, levels and an optional
name; nothing about the player or the save. It comes from strangers, so parse() trusts nothing: sizes are limited,
every value is checked, and ids that are not in the database are only ever shown, never written to a save."""
import base64
import binascii
import json
import re
import zlib

from .itemdb import db

PREFIX = "R2BUILD"
VERSION = 1
MAX_CODE, MAX_JSON, MAX_NAME = 6000, 40000, 60
# "+" and "-" as the last two base64 characters: "/" and "_" get eaten by links and Discord formatting
_CODE = re.compile(r"R2BUILD(\d{1,3}):\s*([A-Za-z0-9+\-\s]{8,%d})\.\s*([0-9a-f]{8})" % (MAX_CODE * 2))
_ID = re.compile(r"^[A-Za-z0-9_\-]{1,80}$")

# EquipmentSlotIndex -> key of the slot, in the order a build is shown. Left out: flashlight (4), quick use item (16).
SLOTS = ((21, "arch1"), (22, "arch2"), (17, "skill1"), (18, "skill2"), (0, "long"), (1, "hand"), (3, "melee"),
         (5, "head"), (7, "body"), (8, "gloves"), (9, "legs"), (6, "amulet"), (12, "ring1"), (13, "ring2"),
         (14, "ring3"), (15, "ring4"), (10, "relic"))
SLOT_KEYS = dict(SLOTS)
SLOT_TYPES = {21: "engram", 22: "engram", 17: "skill", 18: "skill", 0: "weapon", 1: "weapon", 3: "weapon",
              5: "armor", 7: "armor", 8: "armor", 9: "armor", 6: "amulet", 12: "ring", 13: "ring", 14: "ring",
              15: "ring", 10: "relic"}
PART_TYPES = {"weapon": ("mod", "mutator", "specialmod"), "relic": ("fragment", "prism")}


class BuildError(ValueError):
    """The text holds no usable build. `reason`: none, broken, newer."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class Part:
    """One item: its database id, its upgrade level (None when it has none) and what is attached to it."""
    __slots__ = ("id", "level", "parts")

    def __init__(self, id_, level=None, parts=()):
        self.id, self.level, self.parts = id_, level, list(parts)

    @property
    def entry(self):
        return db().by_id_ci(self.id)


class Build:
    def __init__(self, items=None, traits=None, name=""):
        self.items = dict(items or {})      # slot number -> Part
        self.traits = list(traits or [])    # Part, highest level first
        self.name = clean_name(name)

    def __eq__(self, other):
        return isinstance(other, Build) and self._data() == other._data()

    __hash__ = None

    def _data(self):
        def pack(p):
            return [p.id, -1 if p.level is None else p.level] + ([[pack(x) for x in p.parts]] if p.parts else [])
        return {"n": self.name, "i": [[s] + pack(self.items[s]) for s, _ in SLOTS if s in self.items],
                "t": [[p.id, p.level or 0] for p in self.traits]}

    def code(self):
        raw = json.dumps(self._data(), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        body = base64.b64encode(zlib.compress(raw, 9), b"+-").decode("ascii").rstrip("=")
        return "%s%d:%s.%08x" % (PREFIX, VERSION, body, zlib.crc32(raw) & 0xffffffff)


def clean_name(name):
    """A build name safe to show: one line, no control or direction-changing characters."""
    out = "".join(c if c.isprintable() else " " for c in str(name or ""))
    return " ".join(out.split())[:MAX_NAME]


def _type(id_):
    return (db().by_id_ci(id_) or {}).get("Type")


def capture(char, name=""):
    """The build the character has on now."""
    d = db()
    its = char.items()

    def part(it):
        e = d.by_path.get((it.path or "").lower())
        if e is None or not _ID.match(e["Id"]):
            return None
        return Part(e["Id"], it.level if it.levelable or e["Type"] == "prism" else None)
    attached = {}
    for it in its:
        host = it._iprop("EquippedModItemID")
        if host is not None:
            slot = it._iprop("EquippedModSlotID")
            n = getattr(slot.value, "value", slot.value) if slot is not None else 0
            attached.setdefault(host.value, []).append((n if isinstance(n, int) else 0, it))
    items = {}
    for it in its:
        slot = it.entry["EquipmentSlotIndex"].value
        if slot not in SLOT_KEYS:
            continue
        p = part(it)
        if p is None:
            continue
        for _n, sub in sorted(attached.get(it.id, ()), key=lambda x: x[0]):
            q = part(sub)
            if q is not None:
                p.parts.append(q)
        items[slot] = p
    traits = []
    for tr in char.traits():
        e = d.by_path.get((tr.path or "").lower())
        if tr.level and tr.kind in char.SPENDABLE_KINDS and e is not None and e["Type"] == "trait":
            traits.append(Part(e["Id"], tr.level))
    traits.sort(key=lambda p: (-p.level, p.id))
    return Build(items, traits, name)


def parse(text):
    """The build in a text (a bare code, or a whole comment with one in it). Raises BuildError."""
    m = _CODE.search(str(text or "")[:200000])
    if m is None:
        raise BuildError("broken" if PREFIX in str(text or "") else "none")
    if int(m.group(1)) > VERSION:
        raise BuildError("newer")
    body = re.sub(r"\s+", "", m.group(2))
    try:
        if len(body) > MAX_CODE:
            raise ValueError
        z = zlib.decompressobj()
        raw = z.decompress(base64.b64decode(body + "=" * (-len(body) % 4), b"+-", validate=True), MAX_JSON)
        if z.unconsumed_tail or not z.eof or zlib.crc32(raw) & 0xffffffff != int(m.group(3), 16):
            raise ValueError
        return _unpack(json.loads(raw.decode("utf-8")))
    except (ValueError, TypeError, KeyError, IndexError, zlib.error, binascii.Error, RecursionError):
        raise BuildError("broken")


def _unpack(data):
    def number(v, lo, hi):
        if type(v) is not int or not lo <= v <= hi:
            raise ValueError
        return v

    def part(v, types, inner=True):
        if type(v) is not list or not 2 <= len(v) <= 3 or type(v[0]) is not str or not _ID.match(v[0]):
            raise ValueError
        known = _type(v[0])
        if known is not None and known not in types:         # a ring in the relic slot and the like
            raise ValueError
        lvl = number(v[1], -1, 255)
        p = Part(v[0], None if lvl < 0 else lvl)
        if len(v) == 3:
            allowed = [x for ty in types for x in PART_TYPES.get(ty, ())]
            if not inner or not allowed or type(v[2]) is not list or len(v[2]) > 6:
                raise ValueError
            p.parts = [part(x, allowed, False) for x in v[2]]
        return p
    if type(data) is not dict or type(data["i"]) is not list or type(data["t"]) is not list:
        raise ValueError
    if len(data["i"]) > len(SLOTS) or len(data["t"]) > 80 or type(data.get("n", "")) is not str:
        raise ValueError
    items = {}
    for v in data["i"]:
        slot = number(v[0], 0, 99)
        if slot not in SLOT_KEYS or slot in items:
            raise ValueError
        items[slot] = part(v[1:], (SLOT_TYPES[slot],))
    traits = []
    for v in data["t"]:
        p = part(v, ("trait",), False)
        traits.append(Part(p.id, number(p.level, 1, 10)))
    if len({p.id for p in traits}) != len(traits) or not (items or traits):
        raise ValueError
    return Build(items, traits, data.get("n", ""))


OK, LOWER, MISSING, UNKNOWN = "ok", "lower", "missing", "unknown"


class Row:
    """One line of a comparison: the wanted item and what the character has of it."""
    __slots__ = ("slot", "sub", "part", "entry", "have", "state")

    def __init__(self, slot, sub, part, have, state):
        self.slot, self.sub, self.part = slot, sub, part      # slot: key from SLOTS or "trait"; sub: attached to it
        self.entry, self.have, self.state = part.entry, have, state


def compare(build, char):
    """[Row] of everything in the build, in display order. char=None only lists it."""
    levels = {}
    if char is not None:
        for it in char.items():
            key = (it.path or "").lower()
            levels[key] = max(levels.get(key, 0), it.level or 0)
        for tr in char.traits():
            levels[(tr.path or "").lower()] = tr.level or 0

    def row(slot, sub, p):
        e = p.entry
        if e is None or not e.get("ProfileId"):
            return Row(slot, sub, p, None, UNKNOWN)
        have = levels.get(e["ProfileId"].lower())
        if char is None:
            state = OK
        elif have is None:
            state = MISSING
        else:           # a prism grows in its own way: its level says nothing about which bonuses it has
            state = LOWER if p.level and e["Type"] != "prism" and have < p.level else OK
        return Row(slot, sub, p, have, state)
    out = []
    for slot, key in SLOTS:
        p = build.items.get(slot)
        if p is not None:
            out.append(row(key, False, p))
            out += [row(key, True, x) for x in p.parts]
    return out + [row("trait", False, p) for p in build.traits]


def describe(build):
    """Readable English text for a comment, with the code at the end."""
    d = db()

    def english(p):
        e = p.entry
        if e is None:
            return p.id
        if e.get("Name"):
            return d.english_name(e)
        from .profile import pretty_name            # a few entries of the database have no name
        return pretty_name(e.get("ProfileId") or e["Id"], use_db=False)

    def label(p):
        e, name = p.entry, english(p)
        if not p.level:
            return name
        if e and e["Type"] == "fragment":
            from .itemdb import fragment_rank
            return "%s (%s)" % (name, fragment_rank(p.level))
        return "%s +%d" % (name, p.level) if not e or e["Type"] != "prism" else name
    groups = (("Archetypes", (21, 22)), ("Skills", (17, 18)), ("Weapons", (0, 1, 3)), ("Armor", (5, 7, 8, 9)),
              ("Amulet", (6,)), ("Rings", (12, 13, 14, 15)), ("Relic", (10,)))
    lines = ["Remnant 2 build" + (": " + build.name if build.name else "")]
    for title, slots in groups:
        got = []
        for p in (build.items[s] for s in slots if s in build.items):
            text = label(p).replace("Engram: ", "")
            got.append(text + (" [%s]" % ", ".join(label(x) for x in p.parts) if p.parts else ""))
        if got:
            lines.append("%s: %s" % (title, "; ".join(got)))
    if build.traits:
        lines.append("Traits: " + ", ".join("%s %d" % (english(p), p.level) for p in build.traits))
    return "\n".join(lines + ["", "Open it in Remnant 2 Save Editor (Character > Open a build):", build.code()])
