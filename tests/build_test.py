"""Build codes: they survive a round trip and a comment, and nothing odd in a pasted text gets through."""
import base64
import json
import os
import sys
import time
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import build  # noqa: E402
from r2save.build import Build, BuildError, Part, compare, parse  # noqa: E402
from r2save.itemdb import db  # noqa: E402

P = Part
b = Build({0: P("Weapon_AssaultRifle", 20, [P("Mod_Firestorm"), P("MetaGem_PressurePoint", 10)]),
           12: P("Ring_StoneOfExpanse"), 10: P("Relic_Consumable_ResonatingHeart", None,
                                              [P("RelicFragment_CriticalDamage", 31)])},
          [P("Trait_Vigor", 10)], "Крит \u202e\n build")
assert b.name == "Крит build", repr(b.name)
code = b.code()
assert parse(code) == b and parse(code).code() == code
assert len(code) < 400, len(code)
comment = "nice one!\r\n" + code + "\r\nthanks."
assert parse(comment) == b and build.find_code(comment) == code and build.find_code("hello") is None
assert parse(code[:40] + "\r\n  " + code[40:90] + " \n" + code[90:]) == b, "a code wrapped by a website"


def forge(data, prefix="R2BUILD1:"):
    raw = data if isinstance(data, bytes) else json.dumps(data).encode()
    return "%s%s.%08x" % (prefix, base64.b64encode(zlib.compress(raw), b"+-").decode().rstrip("="),
                          zlib.crc32(raw) & 0xffffffff)


def refused(text, reason="broken"):
    try:
        parse(text)
    except BuildError as e:
        assert e.reason == reason, (e.reason, reason, text[:80])
        return
    raise AssertionError("accepted: " + text[:120])


refused("", "none")
refused(None, "none")
refused("just a comment", "none")
refused(code.replace("R2BUILD1", "R2BUILD2"), "newer")
refused(code[:-20])
refused(code[:30] + ("A" if code[30] != "A" else "B") + code[31:])
good = {"n": "", "i": [[12, "Ring_StoneOfExpanse", -1]], "t": []}
assert parse(forge(good)).items[12].id == "Ring_StoneOfExpanse"
for bad in ([], {}, {"i": [], "t": []}, {"i": 5, "t": []}, "x", None,
            dict(good, i=[[99, "Ring_StoneOfExpanse", -1]]), dict(good, i=good["i"] * 2),
            dict(good, i=[[12, "Weapon_AssaultRifle", 20]]), dict(good, i=[[12, "../../x", 0]]),
            dict(good, i=[[12, "Ring_StoneOfExpanse", 999]]), dict(good, i=[[12, "Ring_StoneOfExpanse", True]]),
            dict(good, i=[[12, "Ring_StoneOfExpanse", -1, [["Mod_Bore", -1]]]]), dict(good, n=["x"]),
            dict(good, i=[[0, "Weapon_AssaultRifle", 1, [["Mod_Bore", -1, [["Mod_Bore", -1]]]]]]),
            dict(good, t=[["Trait_Vigor", 11]]), dict(good, t=[["Trait_Vigor", 5]] * 2),
            dict(good, t=[["Ring_StoneOfExpanse", 5]])):
    refused(forge(bad))
refused(forge(b"[" * 30000))
refused(forge(b"0" * 5000000))                      # a small text that unpacks into megabytes
t0 = time.time()
refused("R2BUILD1:AAAAAAAA" + " " * 190000)
refused("R2BUILD1:AAAAAAAA " * 10000)
assert time.time() - t0 < 1, "a hostile text must not hang the editor"

unknown = parse(forge(dict(good, i=[[12, "Ring_FromTheFuture", -1]])))      # a newer database: shown, not usable
rows = compare(unknown, None)
assert rows[0].entry is None and rows[0].state == build.UNKNOWN


class It:
    def __init__(self, id_, level=None):
        self.path, self.level = db().by_id_ci(id_)["ProfileId"], level


class Ch:
    items = staticmethod(lambda: [It("Weapon_AssaultRifle", 5), It("Mod_Firestorm")])
    traits = staticmethod(lambda: [It("Trait_Vigor", 10)])


got = {r.part.id: r.state for r in compare(b, Ch)}
assert got == {"Weapon_AssaultRifle": "lower", "Mod_Firestorm": "ok", "MetaGem_PressurePoint": "missing",
               "Ring_StoneOfExpanse": "missing", "Relic_Consumable_ResonatingHeart": "missing",
               "RelicFragment_CriticalDamage": "missing", "Trait_Vigor": "ok"}, got

# the prism travels in a key of its own, which editors before 1.14 skip
FIVE = [("ArmorFlat", 10), ("MovementSpeedEvadeSpeed", 10), ("HealthPercent", 10), ("CastSpeed", 10), ("ModDamage", 10)]
withp = Build(b.items, b.traits, b.name, FIVE + [("Outlaw", 1)])
again = parse(withp.code())
assert again == withp and again.rolls[-1] == ("Outlaw", 1) and again != b and "p" not in b._data() and parse(code).rolls == []
assert len(withp.code()) < 560, len(withp.code())
for bad in (5, {}, [["ArmorFlat"]], [["ArmorFlat", -1]], [["ArmorFlat", 1.5]], [["ArmorFlat", True]], [["../x", 1]],
            [[5, 1]], [["ArmorFlat", 10 ** 9]], [["ArmorFlat", 1]] * 41):
    refused(forge(dict(good, p=bad)))
rolls = [r for r in compare(parse(forge(dict(good, i=[[10, "Relic_Consumable_ResonatingHeart", -1]],
                                              p=[["ArmorFlat", 5], ["FromAMod", 3]]))), None) if r.roll]
assert [(r.part.id, r.state, r.entry) for r in rolls] == [("ArmorFlat", "ok", None), ("FromAMod", "unknown", None)]
print("build OK")
